import json
import logging
import re
from pathlib import Path

from .llm import call_tool

log = logging.getLogger("clauseflow.extractor")

OBLIGATION_TYPES = ["region", "subprocessor", "forbidden_category", "retention_logs", "retention_export", "encryption"]

SCHEMA = {
    "type": "object",
    "properties": {"obligations": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "type": {"type": "string", "enum": OBLIGATION_TYPES},
            "clause": {"type": "string", "description": "Section number, e.g. 4.2"},
            "quote": {"type": "string", "description": "EXACT verbatim span copied from the contract, no paraphrase"},
            "params": {"type": "object", "description": (
                "region: {allowed_regions:[...]}; subprocessor: {allowed:[vendor ids from list]}; "
                "forbidden_category: {destination, categories}; retention_logs/retention_export: {max_days:int}; "
                "encryption: {at_rest:true}")},
        },
        "required": ["type", "clause", "quote", "params"],
    }}},
    "required": ["obligations"],
}

SYSTEM = (
    "You extract technical obligations from data processing agreements. Only extract obligations that the text "
    "states. For every obligation, copy an exact contiguous span from the contract into `quote`; never paraphrase. "
    "For subprocessor obligations, params.allowed must be lowercase vendor ids chosen from: {vendor_ids}."
)


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def quote_is_verbatim(quote: str, contract_text: str) -> bool:
    return bool(quote.strip()) and norm(quote) in norm(contract_text)


def filter_obligations(raw: list[dict], contract_name: str, contract_text: str) -> tuple[list[dict], list[dict]]:
    kept, dropped = [], []
    for i, o in enumerate(raw, 1):
        if quote_is_verbatim(o.get("quote", ""), contract_text):
            kept.append({**o, "id": f"{contract_name}#{i}", "contract": contract_name})
        else:
            log.warning("Dropping obligation %s/%s: quote not found verbatim: %r", contract_name, o.get("clause"), o.get("quote"))
            dropped.append({**o, "contract": contract_name})
    return kept, dropped


def extract_from_text(client, model: str, name: str, text: str, vendor_ids: list[str], max_tokens: int = 4096):
    out = call_tool(client, model, SYSTEM.format(vendor_ids=", ".join(vendor_ids)),
                    f"Contract `{name}`:\n\n{text}", "record_obligations", SCHEMA, max_tokens)
    return filter_obligations(out.get("obligations", []), name, text)


def extract_all(client, model: str, contracts_dir: str | Path, vendor_ids: list[str], max_tokens: int = 4096):
    kept_all, dropped_all = [], []
    for p in sorted(Path(contracts_dir).glob("*.md")):
        kept, dropped = extract_from_text(client, model, p.stem, p.read_text(), vendor_ids, max_tokens)
        kept_all += kept
        dropped_all += dropped
    return kept_all, dropped_all


def load_obligations(path: str | Path) -> list[dict]:
    return json.loads(Path(path).read_text())["obligations"]


def verify_all(obligations: list[dict], contracts_dir: str | Path) -> list[dict]:
    """Return obligations whose quote is not verbatim in their contract."""
    bad = []
    for o in obligations:
        text = (Path(contracts_dir) / f'{o["contract"]}.md').read_text()
        if not quote_is_verbatim(o["quote"], text):
            bad.append(o)
    return bad
