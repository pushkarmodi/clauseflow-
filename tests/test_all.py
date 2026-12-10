import json
from pathlib import Path
from types import SimpleNamespace

from bench.scoring import score
from clauseflow import checker, extractor, pipeline, scanner, tfscan
from clauseflow.config import ROOT, load_config
from clauseflow.registry import load_registry, lookup_host

APP = ROOT / "fixtures/acme-app"
CONTRACTS = ROOT / "fixtures/contracts"
CFG = load_config()
TRUTH = json.loads((ROOT / "fixtures/truth.json").read_text())
REF = extractor.load_obligations(ROOT / "fixtures/contracts/obligations.reference.json")


def test_truth_shape_and_lines_exist():
    assert len(TRUTH["violations"]) == 14 and len(TRUTH["decoys"]) == 6
    assert sum(v["level"] == "config" for v in TRUTH["violations"]) == 5
    for item in TRUTH["violations"] + TRUTH["decoys"]:
        assert checker.citation_exists(APP, item["file"], item["line"])


def test_registry_size_and_lookup():
    assert len(load_registry()) >= 30
    assert lookup_host("o1.ingest.us.sentry.io")[1] == "us"
    assert lookup_host("o1.ingest.de.sentry.io")[1] == "eu"
    assert lookup_host("s3.eu-west-1.amazonaws.com")[1] == "eu-west-1"


def test_scanner_finds_all_code_sites():
    sites = scanner.scan_code(APP)
    files = {s["file"] for s in sites}
    for item in TRUTH["violations"]:
        if item["level"] == "code":
            assert item["file"] in files, item
    for d in TRUTH["decoys"]:
        assert d["file"] in files
    assert not any(s["file"].endswith(".tf") for s in sites)


def test_reference_quotes_verbatim():
    assert extractor.verify_all(REF, CONTRACTS) == []


def test_altered_quote_is_rejected():
    text = (CONTRACTS / "northwind-logistics-dpa.md").read_text()
    good = "Customer Personal Data shall be processed only within the EEA"
    bad = "Customer Personal Data shall be processed only within the EU"
    kept, dropped = extractor.filter_obligations(
        [{"type": "region", "clause": "4.2", "quote": good, "params": {}},
         {"type": "region", "clause": "4.2", "quote": bad, "params": {}}], "x", text)
    assert len(kept) == 1 and len(dropped) == 1 and dropped[0]["quote"] == bad


def test_config_only_catches_exactly_config_violations():
    findings = pipeline.run_config_only(APP, REF, CFG)
    s = score(findings, TRUTH, CFG["bench"]["match_line_tolerance"])
    assert s["caught_config"] == 5 and s["caught_code"] == 0
    assert s["false_positives_total"] == 0
    assert all(checker.citation_exists(APP, f["file"], f["line"]) for f in findings)


def test_terraform_regions():
    res = {r["name"]: r for r in tfscan.scan_terraform(APP)}
    assert res["backups"]["region"] == "us-east-1" and res["attachments"]["region"] == "eu-west-1"


class FakeClient:
    """Mocked Anthropic client: answers from the seeded truth, to test plumbing only."""
    def __init__(self):
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kw):
        user = kw["user"] if "user" in kw else kw["messages"][0]["content"]
        name = kw["tool_choice"]["name"]
        if name == "record_obligations":
            text = (CONTRACTS / "northwind-logistics-dpa.md").read_text()
            inp = {"obligations": [{"type": "region", "clause": "4.2", "quote": "processed only within the EEA", "params": {}},
                                   {"type": "region", "clause": "4.2", "quote": "NOT IN CONTRACT", "params": {}}]}
        else:
            file = user.split("\n")[0].split()[1]
            viol = {v["file"] for v in TRUTH["violations"] if v["level"] == "code"}
            personal = file in viol
            inp = {"categories": ["email"] if personal else ["hashed_or_anonymous_id"],
                   "retains_without_deletion": file == "worker/export_job.py", "rationale": "mock"}
        return SimpleNamespace(content=[SimpleNamespace(type="tool_use", input=inp)])


def test_full_pipeline_with_mock_llm():
    findings, flows = pipeline.run_full(APP, REF, CFG, FakeClient(), "mock-model")
    s = score(findings, TRUTH, CFG["bench"]["match_line_tolerance"])
    assert s["caught_config"] == 5
    assert s["false_positives_on_decoys"] == 0
    assert s["caught_code"] >= 7  # mock marks every code-violation file personal; checker rules decide the rest
    assert all(f["clause"]["quote"] for f in findings)


def test_mock_extraction_drops_bad_quote():
    kept, dropped = extractor.extract_all(FakeClient(), "m", CONTRACTS, ["aws"])
    assert len(dropped) == 3 and len(kept) == 3


def test_missing_key_cli_exit(monkeypatch, capsys):
    from clauseflow.cli import main
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert main(["scan", str(APP), "--contracts", str(CONTRACTS)]) == 2
