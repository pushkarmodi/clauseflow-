import logging
from pathlib import Path

from . import checker, classifier, extractor, llm, scanner, tfscan
from .config import load_config, resolve
from .registry import load_registry


def run_config_only(app: Path, obligations: list[dict], cfg: dict) -> list[dict]:
    res = tfscan.scan_terraform(app)
    raw = tfscan.check_terraform(res, obligations, cfg["policy"]["allowed_regions_prefix"])
    return checker.finalize(raw, app)


def run_full(app: Path, obligations: list[dict], cfg: dict, client, model: str) -> tuple[list[dict], list[dict]]:
    registry = load_registry(str(resolve(cfg["paths"]["registry"])))
    sites = scanner.scan_code(app, registry)
    flows = classifier.classify_all(client, model, app, sites, cfg["llm"]["context_lines"])
    code = checker.check_flows(sites, flows, obligations, cfg)
    res = tfscan.scan_terraform(app)
    conf = tfscan.check_terraform(res, obligations, cfg["policy"]["allowed_regions_prefix"])
    return checker.finalize(code + conf, app), flows


def get_obligations(args_obligations, contracts: Path, cfg: dict, client=None, model=None, vendor_ids=None):
    if args_obligations:
        return extractor.load_obligations(args_obligations), []
    kept, dropped = extractor.extract_all(client, model, contracts, vendor_ids, cfg["llm"]["max_tokens"])
    return kept, dropped
