from pathlib import Path

from .llm import call_tool

CATEGORIES = ["email", "name", "ip_address", "free_text_customer_content", "payment_data", "hashed_or_anonymous_id", "none"]

SCHEMA = {
    "type": "object",
    "properties": {
        "categories": {"type": "array", "items": {"type": "string", "enum": CATEGORIES},
                       "description": "Data categories that actually flow to the destination at this call site"},
        "retains_without_deletion": {"type": "boolean",
                                     "description": "True if this code writes customer personal data to storage with no expiry or deletion"},
        "rationale": {"type": "string", "description": "One or two sentences citing the code"},
    },
    "required": ["categories", "retains_without_deletion", "rationale"],
}

SYSTEM = (
    "You analyse one outbound integration in a SaaS codebase. Decide which categories of customer data are sent to "
    "the destination. Hashed or anonymous identifiers are NOT personal data. Do not guess beyond the shown code; "
    "if only non-personal data flows, answer ['hashed_or_anonymous_id'] or ['none']."
)


def context_window(root: Path, site: dict, n: int = 40) -> tuple[str, int, int]:
    lines = (Path(root) / site["file"]).read_text().splitlines()
    half = n // 2
    start = max(1, site["line"] - half)
    end = min(len(lines), start + n - 1)
    start = max(1, end - n + 1)
    body = "\n".join(f"{i}: {lines[i - 1]}" for i in range(start, end + 1))
    return body, start, end


def classify_site(client, model: str, root: Path, site: dict, context_lines: int = 40, max_tokens: int = 1024) -> dict:
    body, start, end = context_window(root, site, context_lines)
    user = (f"File: {site['file']} (lines {start}-{end})\nDestination: {site['vendor_name']} "
            f"host={site['host'] or 'n/a'} region={site['region']}\n\n{body}")
    out = call_tool(client, model, SYSTEM, user, "record_flow", SCHEMA, max_tokens)
    cats = [c for c in out.get("categories", []) if c in CATEGORIES]
    return {"site_id": site["id"], "categories": cats,
            "retains_without_deletion": bool(out.get("retains_without_deletion")),
            "rationale": out.get("rationale", "")}


def classify_all(client, model: str, root: Path, sites: list[dict], context_lines: int = 40, max_tokens: int = 1024) -> list[dict]:
    return [classify_site(client, model, root, s, context_lines, max_tokens) for s in sites]
