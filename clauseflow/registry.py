import re
from functools import lru_cache
from pathlib import Path

import yaml

from .config import ROOT

EEA_HINTS = ("eu", "europe")


@lru_cache(maxsize=4)
def load_registry(path: str | None = None) -> list[dict]:
    p = Path(path) if path else ROOT / "registry" / "vendors.yaml"
    with open(p) as f:
        vendors = yaml.safe_load(f)["vendors"]
    for v in vendors:
        for h in v["hosts"]:
            h["_re"] = re.compile(h["pattern"])
    return vendors


def region_from_aws_host(host: str) -> str:
    m = re.search(r"\b([a-z]{2}-[a-z]+-\d)\b", host)
    return m.group(1) if m else "unknown"


def lookup_host(host: str, registry: list[dict] | None = None) -> tuple[dict | None, str]:
    registry = registry or load_registry()
    host = host.lower()
    for v in registry:
        for h in v["hosts"]:
            if h["_re"].search(host):
                region = h["region"]
                if region == "from_host":
                    region = region_from_aws_host(host)
                return v, region
    return None, "unknown"


def lookup_sdk(name: str, registry: list[dict] | None = None) -> dict | None:
    registry = registry or load_registry()
    for v in registry:
        if name in v["sdks"]:
            return v
    return None


def default_region(vendor: dict) -> str:
    """Region of the vendor's catch-all (last) host entry."""
    return vendor["hosts"][-1]["region"] if vendor["hosts"] else "unknown"


def is_eea_region(region: str, prefixes: list[str]) -> bool:
    r = region.lower()
    return r == "eu" or any(r.startswith(p) for p in prefixes if p.endswith("-")) or r in prefixes
