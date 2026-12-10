from pathlib import Path

from .registry import is_eea_region
from .tfscan import _find_ob

SEVERITY = {"region": "high", "subprocessor": "high", "retention": "medium", "encryption": "medium"}


def citation_exists(root: Path, file: str, line: int) -> bool:
    p = Path(root) / file
    if not p.is_file():
        return False
    lines = p.read_text().splitlines()
    return 1 <= line <= len(lines) and bool(lines[line - 1].strip())


def _ob_ref(ob: dict) -> dict:
    return {"contract": ob["contract"], "clause": ob["clause"], "quote": ob["quote"]}


def _snippet(root: Path, file: str, line: int) -> str:
    return (Path(root) / file).read_text().splitlines()[line - 1].strip()


def check_flows(sites: list[dict], flows: list[dict], obligations: list[dict], cfg: dict) -> list[dict]:
    personal = set(cfg["policy"]["personal_categories"])
    prefixes = cfg["policy"]["allowed_regions_prefix"]
    sub_ob = _find_ob(obligations, "subprocessor")
    region_ob = _find_ob(obligations, "region")
    export_ob = _find_ob(obligations, "retention_export", "max_days")
    allowed = set(sub_ob["params"]["allowed"]) if sub_ob else None
    by_site = {s["id"]: s for s in sites}
    findings = []
    for fl in flows:
        s = by_site[fl["site_id"]]
        cats = sorted(set(fl["categories"]) & personal)
        base = {"kind": "code", "file": s["file"], "line": s["line"], "vendor": s["vendor_name"], "host": s["host"],
                "region": s["region"], "data_categories": cats, "rationale": fl["rationale"]}
        if cats:
            if allowed is not None and s["vendor"] not in allowed and sub_ob:
                findings.append({**base, "rule": "subprocessor", "obligation": sub_ob})
            elif region_ob and s["region"] != "unknown" and not is_eea_region(s["region"], prefixes):
                findings.append({**base, "rule": "region", "obligation": region_ob})
        if fl.get("retains_without_deletion") and export_ob:
            findings.append({**base, "rule": "retention", "obligation": export_ob})
    return findings


def finalize(findings: list[dict], app_root: Path, contracts_dir: Path | None = None) -> list[dict]:
    """Attach severity and snippet; drop any finding whose cited line does not exist."""
    out = []
    for f in findings:
        if not citation_exists(app_root, f["file"], f["line"]):
            continue
        ob = f.pop("obligation")
        f["clause"] = _ob_ref(ob)
        f["severity"] = SEVERITY.get(f["rule"], "medium")
        f["evidence"] = {"file": f["file"], "line": f["line"], "snippet": _snippet(app_root, f["file"], f["line"])}
        out.append(f)
    out.sort(key=lambda f: (f["kind"] != "code", f["file"], f["line"]))
    for n, f in enumerate(out, 1):
        f["id"] = f"F{n:03d}"
    return out
