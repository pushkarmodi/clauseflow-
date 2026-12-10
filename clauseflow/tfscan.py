"""Deterministic Terraform scanner and config-only checker (our re-implementation of config-only scope)."""
import re
from pathlib import Path

import hcl2

from .registry import is_eea_region


def _s(v):
    return v.strip('"') if isinstance(v, str) else v


def _clean(v):
    if isinstance(v, str):
        return v.strip('"')
    if isinstance(v, list):
        return [_clean(x) for x in v]
    if isinstance(v, dict):
        return {k.strip('"'): _clean(x) for k, x in v.items()}
    return v


def parse_resources(tf_file: Path) -> list[dict]:
    text = tf_file.read_text()
    with open(tf_file) as f:
        doc = hcl2.load(f)
    regions: dict[str, str] = {}
    for prov in doc.get("provider", []):
        for name, body in prov.items():
            body = _clean(body)
            alias = body.get("alias", "default")
            regions[f"aws.{alias}" if alias != "default" else "aws"] = body.get("region", "unknown")
    resources = []
    for block in doc.get("resource", []):
        for rtype, named in block.items():
            rtype = _s(rtype)
            for rname, body in named.items():
                rname = _s(rname)
                body = _clean(body)
                body.pop("__is_block__", None)
                m = re.search(rf'^resource\s+"{re.escape(rtype)}"\s+"{re.escape(rname)}"', text, re.M)
                line = text[: m.start()].count("\n") + 1 if m else 0
                prov = body.get("provider", "aws")
                if isinstance(prov, str):
                    prov = prov.replace("${", "").replace("}", "")
                resources.append({
                    "type": rtype, "name": rname, "file": str(tf_file), "line": line, "body": body,
                    "region": regions.get(prov, regions.get("aws", "unknown")),
                })
    return resources


def scan_terraform(root: str | Path) -> list[dict]:
    root = Path(root)
    out = []
    for p in sorted(root.rglob("*.tf")):
        for r in parse_resources(p):
            r["file"] = str(p.relative_to(root))
            out.append(r)
    return out


def _find_ob(obligations: list[dict], typ: str, strictest: str | None = None) -> dict | None:
    cands = [o for o in obligations if o["type"] == typ]
    if not cands:
        return None
    if strictest:
        return min(cands, key=lambda o: o["params"].get(strictest, 10**9))
    return cands[0]


def check_terraform(resources: list[dict], obligations: list[dict], allowed_prefixes: list[str]) -> list[dict]:
    findings = []
    region_ob = _find_ob(obligations, "region")
    enc_ob = _find_ob(obligations, "encryption")
    log_ob = _find_ob(obligations, "retention_logs", "max_days")
    sse_targets = set()
    for r in resources:
        if r["type"] == "aws_s3_bucket_server_side_encryption_configuration":
            sse_targets.add(str(r["body"].get("bucket", "")).replace("${aws_s3_bucket.", "").split(".")[0])

    def add(r, rule, ob, detail):
        if ob:
            findings.append({"kind": "config", "rule": rule, "file": r["file"], "line": r["line"],
                             "resource": f'{r["type"]}.{r["name"]}', "detail": detail, "obligation": ob})

    for r in resources:
        b, t = r["body"], r["type"]
        if region_ob and not is_eea_region(r["region"], allowed_prefixes) and t != "aws_s3_bucket_server_side_encryption_configuration":
            add(r, "region", region_ob, f'resource in region {r["region"]}')
        if t == "aws_db_instance" and not b.get("storage_encrypted") and not b.get("replicate_source_db"):
            add(r, "encryption", enc_ob, "storage_encrypted is not true")
        if t == "aws_sqs_queue" and not (b.get("sqs_managed_sse_enabled") or b.get("kms_master_key_id")):
            add(r, "encryption", enc_ob, "queue has no server-side encryption")
        if t == "aws_s3_bucket" and r["name"] not in sse_targets:
            add(r, "encryption", enc_ob, "bucket has no server-side encryption configuration")
        if t == "aws_cloudwatch_log_group" and log_ob:
            days = b.get("retention_in_days", 0)
            if days == 0 or days > log_ob["params"]["max_days"]:
                add(r, "retention", log_ob, f'retention_in_days={days or "never expires"}, limit {log_ob["params"]["max_days"]}')
    return findings
