import json
from pathlib import Path


def write_reports(findings: list[dict], out_dir: Path, meta: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "findings.json").write_text(json.dumps({"meta": meta, "findings": findings}, indent=2))
    code = [f for f in findings if f["kind"] == "code"]
    cfg = [f for f in findings if f["kind"] == "config"]
    md = [f"# ClauseFlow report", "", f"Mode: **{meta['mode']}**  |  Findings: **{len(findings)}** ({len(code)} code-level, {len(cfg)} configuration-level)", ""]
    if not findings:
        md.append("Compliant: no violations found in the scanned scope.")
    for f in findings:
        c = f["clause"]
        md += [f"## {f['id']} [{f['severity'].upper()}] {f['rule']} violation ({f['kind']})", "",
               f"- **Evidence:** `{f['file']}:{f['line']}`  `{f['evidence']['snippet']}`",
               f"- **Contract:** {c['contract']} section {c['clause']}",
               f"- **Clause quote:** \"{c['quote']}\""]
        if f["kind"] == "code":
            md += [f"- **Destination:** {f['vendor']} ({f['host'] or 'sdk'}, region {f['region']})",
                   f"- **Data categories:** {', '.join(f['data_categories']) or 'n/a'}"]
        md += [f"- **Why:** {f.get('rationale') or f.get('detail', '')}", ""]
    (out_dir / "report.md").write_text("\n".join(md))
