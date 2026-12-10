"""Head-to-head benchmark: config-only baseline vs full ClauseFlow, scored against fixtures/truth.json."""
import json
import statistics
import sys
from pathlib import Path

from clauseflow import llm, pipeline
from clauseflow.config import load_config, resolve
from clauseflow.extractor import load_obligations
from clauseflow.registry import load_registry

from .scoring import score


def spread(vals):
    return {"min": min(vals), "max": max(vals), "mean": statistics.mean(vals)}


def main() -> int:
    cfg = load_config()
    b = cfg["bench"]
    app, contracts = resolve(b["app"]), resolve(b["contracts"])
    truth = json.loads(resolve(b["truth"]).read_text())
    tol = b["match_line_tolerance"]
    ref = load_obligations(resolve(cfg["paths"]["reference_obligations"]))

    config_only = score(pipeline.run_config_only(app, ref, cfg), truth, tol)
    result = {
        "fixture": "synthetic (fixtures/acme-app); config-only is our re-implementation of that scope, not the ClauseOps product",
        "config_only": {"obligations": "hand-written reference (no LLM)", **config_only},
        "full": None, "full_status": None,
    }

    if not llm.have_key():
        result["full_status"] = "NOT RUN: ANTHROPIC_API_KEY is not set"
    else:
        client = llm.make_client()
        model = llm.resolve_model(client, cfg["llm"]["model"])
        vendor_ids = [v["id"] for v in load_registry(str(resolve(cfg["paths"]["registry"])))]
        runs = []
        for i in range(b["runs"]):
            obligations, dropped = pipeline.get_obligations(None, contracts, cfg, client, model, vendor_ids)
            findings, _ = pipeline.run_full(app, obligations, cfg, client, model)
            s = score(findings, truth, tol)
            s.update({"run": i + 1, "obligations_extracted": len(obligations), "obligations_dropped": len(dropped)})
            runs.append(s)
        result["full_status"] = "ok"
        result["full"] = {"model": model, "runs": runs,
                          "spread": {k: spread([r[k] for r in runs]) for k in
                                     ("caught", "caught_code", "false_positives_on_decoys", "false_positives_total", "recall", "precision")}}

    out = resolve(b["results"])
    out.write_text(json.dumps(result, indent=2))
    c = config_only
    print(f"{'system':<22}{'caught/14':>10}{'code':>6}{'config':>8}{'recall':>8}{'precision':>10}{'decoy FPs':>10}")
    print(f"{'config-only':<22}{c['caught']:>10}{c['caught_code']:>6}{c['caught_config']:>8}{c['recall']:>8.2f}{(c['precision'] or 0):>10.2f}{c['false_positives_on_decoys']:>10}")
    if result["full"]:
        for r in result["full"]["runs"]:
            print(f"{'ClauseFlow run %d' % r['run']:<22}{r['caught']:>10}{r['caught_code']:>6}{r['caught_config']:>8}{r['recall']:>8.2f}{(r['precision'] or 0):>10.2f}{r['false_positives_on_decoys']:>10}")
    else:
        print(f"{'ClauseFlow (full)':<22}  {result['full_status']}")
    print(f"-> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
