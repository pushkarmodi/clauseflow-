def score(findings: list[dict], truth: dict, tol_code: int, tol_config: int = 2) -> dict:
    """Greedy nearest-line matching of findings to seeded violations; remaining findings are FP (decoy hit or other)."""
    viol = truth["violations"]
    matched: dict[str, dict] = {}
    pairs = []
    for fi, f in enumerate(findings):
        for v in viol:
            tol = tol_config if v["level"] == "config" else tol_code
            if f["file"] == v["file"] and abs(f["line"] - v["line"]) <= tol:
                pairs.append((abs(f["line"] - v["line"]), fi, v["id"]))
    used_f: set[int] = set()
    for _, fi, vid in sorted(pairs):
        if vid not in matched and fi not in used_f:
            matched[vid] = findings[fi]
            used_f.add(fi)
    decoy_hits, other_fp, dups = [], [], 0
    for fi, f in enumerate(findings):
        if fi in used_f:
            continue
        if any(f["file"] == v["file"] and abs(f["line"] - v["line"]) <= (tol_config if v["level"] == "config" else tol_code) for v in viol):
            dups += 1
            continue
        hit = next((d for d in truth["decoys"] if f["file"] == d["file"] and abs(f["line"] - d["line"]) <= tol_code), None)
        (decoy_hits if hit else other_fp).append({"file": f["file"], "line": f["line"], "decoy": hit["id"] if hit else None})
    n = len(viol)
    tp = len(matched)
    fp = len(decoy_hits) + len(other_fp)
    by_level = {lvl: sum(1 for v in viol if v["level"] == lvl and v["id"] in matched) for lvl in ("config", "code")}
    return {
        "violations_total": n, "caught": tp, "caught_ids": sorted(matched), "missed_ids": sorted(v["id"] for v in viol if v["id"] not in matched),
        "caught_config": by_level["config"], "caught_code": by_level["code"],
        "recall": tp / n, "precision": tp / (tp + fp) if tp + fp else None,
        "false_positives_total": fp, "false_positives_on_decoys": len(decoy_hits), "decoys_total": len(truth["decoys"]),
        "other_false_positives": len(other_fp), "duplicate_findings": dups,
    }
