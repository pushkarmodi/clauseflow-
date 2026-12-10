import argparse
import json
import logging
import sys
from pathlib import Path

from . import llm, pipeline
from .config import load_config, resolve
from .registry import load_registry
from .report import write_reports


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="clauseflow")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sc = sub.add_parser("scan", help="check code and IaC against contract obligations")
    sc.add_argument("app")
    sc.add_argument("--contracts", required=True)
    sc.add_argument("--config-only", action="store_true", help="inspect only Terraform/IaC (config-only baseline)")
    sc.add_argument("--obligations", help="use a pre-extracted obligations JSON instead of calling the LLM")
    sc.add_argument("--out", default=None)
    sc.add_argument("--config", default=None)
    sc.add_argument("--fail-on-findings", action="store_true", help="exit 1 if any violation is found (CI mode)")
    ex = sub.add_parser("extract", help="extract obligations from contracts with Claude")
    ex.add_argument("contracts")
    ex.add_argument("--out", default="out/obligations.json")
    ex.add_argument("--config", default=None)
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    cfg = load_config(args.config)
    vendor_ids = [v["id"] for v in load_registry(str(resolve(cfg["paths"]["registry"])))]

    client = model = None
    needs_llm = args.cmd == "extract" or not args.obligations
    if needs_llm:
        try:
            client = llm.make_client()
            model = llm.resolve_model(client, cfg["llm"]["model"])
        except llm.MissingKey as e:
            print(f"error: {e} Pass --obligations <file> with --config-only to run without the LLM.", file=sys.stderr)
            return 2

    if args.cmd == "extract":
        kept, dropped = pipeline.get_obligations(None, Path(args.contracts), cfg, client, model, vendor_ids)
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps({"obligations": kept, "dropped": dropped}, indent=2))
        print(f"{len(kept)} obligations kept, {len(dropped)} dropped (quote not verbatim) -> {args.out}")
        return 0

    app = Path(args.app)
    out_dir = Path(args.out or resolve(cfg["paths"]["out_dir"]))
    obligations, dropped = pipeline.get_obligations(args.obligations, Path(args.contracts), cfg, client, model, vendor_ids)
    if args.config_only:
        findings = pipeline.run_config_only(app, obligations, cfg)
    else:
        findings, _ = pipeline.run_full(app, obligations, cfg, client, model)
    meta = {"mode": "config-only" if args.config_only else "full", "model": model, "app": str(app),
            "dropped_obligations": len(dropped)}
    write_reports(findings, out_dir, meta)
    print(f"{len(findings)} findings -> {out_dir}/report.md, {out_dir}/findings.json")
    return 1 if (args.fail_on_findings and findings) else 0


if __name__ == "__main__":
    sys.exit(main())
