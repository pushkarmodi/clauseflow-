"""Deterministic integration scanner. No LLM involved."""
import re
from pathlib import Path

from .registry import default_region, load_registry, lookup_host, lookup_sdk

CODE_EXT = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".py"}
SKIP_DIRS = {"node_modules", ".git", "venv", ".venv", "__pycache__", "dist", "build"}
URL_RE = re.compile(r"https?://(?:[^/\s\"'`@]+@)?([A-Za-z0-9][A-Za-z0-9.-]*\.[A-Za-z]{2,})")
HOST_KEY_RE = re.compile(r"""\bhost\s*[:=]\s*["']([A-Za-z0-9][A-Za-z0-9.-]*\.[A-Za-z]{2,})["']""")
REGION_RE = re.compile(r"""\bregion(?:_name)?\s*[:=]\s*["']([a-z]{2}-[a-z]+-\d)["']""")
JS_IMPORT_RE = re.compile(r"""(?:from\s+|require\(\s*)["']([^"']+)["']""")
PY_IMPORT_RE = re.compile(r"^\s*(?:import|from)\s+([A-Za-z0-9_.]+)")
IGNORED_HOST_SUFFIX = (".example", ".invalid", ".local", ".test")


def _is_comment(line: str) -> bool:
    s = line.strip()
    return s.startswith("//") or s.startswith("#") or s.startswith("*") or s.startswith('"""')


def _iter_files(root: Path):
    for p in sorted(root.rglob("*")):
        if p.is_file() and not (set(p.relative_to(root).parts) & SKIP_DIRS):
            yield p


def _scan_code_file(root: Path, p: Path, registry: list[dict]) -> list[dict]:
    rel = str(p.relative_to(root))
    lines = p.read_text().splitlines()
    sites: dict[tuple, dict] = {}

    def add(key, line_no, kind, vendor, host, region):
        if key in sites:
            if kind not in sites[key]["evidence_kinds"]:
                sites[key]["evidence_kinds"].append(kind)
            return
        sites[key] = {
            "file": rel, "line": line_no, "vendor": vendor["id"] if vendor else f"unknown:{host}",
            "vendor_name": vendor["name"] if vendor else host, "vendor_kind": vendor["kind"] if vendor else "unknown",
            "host": host, "region": region, "evidence_kinds": [kind], "snippet": lines[line_no - 1].strip(),
        }

    sdk_hits: list[tuple[int, dict]] = []
    for i, line in enumerate(lines, 1):
        for m in JS_IMPORT_RE.finditer(line) if p.suffix != ".py" else []:
            mod = m.group(1)
            parts = mod.split("/")
            name = "/".join(parts[:2]) if mod.startswith("@") else parts[0]
            v = lookup_sdk(name, registry)
            if v:
                sdk_hits.append((i, v))
        if p.suffix == ".py":
            m = PY_IMPORT_RE.match(line)
            if m:
                v = lookup_sdk(m.group(1).split(".")[0], registry)
                if v:
                    sdk_hits.append((i, v))
        if _is_comment(line):
            continue
        hosts = [m.group(1) for m in URL_RE.finditer(line)] + [m.group(1) for m in HOST_KEY_RE.finditer(line)]
        for host in hosts:
            if host.lower().endswith(IGNORED_HOST_SUFFIX) or host == "localhost":
                continue
            v, region = lookup_host(host, registry)
            add((v["id"] if v else host, host), i, "host", v, host, region)
        for m in REGION_RE.finditer(line):
            if any(sv["id"] == "aws" for _, sv in sdk_hits):
                aws = next(x for x in registry if x["id"] == "aws")
                add(("aws", m.group(1)), i, "aws_region", aws, "", m.group(1))
    covered = {k[0] for k in sites}
    for i, v in sdk_hits:
        if v["id"] in covered:
            for k, s in sites.items():
                if k[0] == v["id"] and "sdk_import" not in s["evidence_kinds"]:
                    s["evidence_kinds"].append("sdk_import")
            continue
        add((v["id"], "sdk"), i, "sdk_import", v, "", default_region(v))
        covered.add(v["id"])
    return list(sites.values())


def scan_code(root: str | Path, registry: list[dict] | None = None) -> list[dict]:
    root = Path(root)
    registry = registry or load_registry()
    out: list[dict] = []
    for p in _iter_files(root):
        if p.suffix in CODE_EXT:
            out.extend(_scan_code_file(root, p, registry))
    for n, s in enumerate(out, 1):
        s["id"] = f"S{n:03d}"
    return out
