"""Summarize paired coverage, including all conflict queries in resource totals."""
import json
from pathlib import Path
from statistics import median

ROOT = Path("docs/relevance64")


def summarize(groups):
    rows = [row for group in groups for row in group["rows"]]
    queries = [r["arms"] for r in rows if r["task"] != "conflict"]
    result = {"problems": len(queries), "controls": len(rows) - len(queries)}
    for arm in sorted(queries[0]):
        trials = [r["arms"][arm] for r in rows]
        assert all(not r["arms"][arm]["accepted"] for r in rows if r["task"] == "conflict")
        assert all(t["ops"] <= 2048 and t.get("count", 0) <= 128 for t in trials)
        times = [round(sum(values) / 1e6, 2) for values in zip(
            *[[t["ns"], *t.get("repeat", [])] for t in trials], strict=True
        )]
        result[arm] = dict(
            solved=sum(t["correct"] for t in trials),
            wins=sum(q[arm]["correct"] and not q["roles"]["correct"] for q in queries),
            losses=sum(q["roles"]["correct"] and not q[arm]["correct"] for q in queries),
            audit_errors=sum(t["accepted"] and not t["correct"] and not t.get("limit")
                             for t in trials),
            limits=sum(bool(t.get("limit")) for t in trials),
            incomplete_audits=sum(t["accepted"] and bool(t.get("limit")) for t in trials),
            operations=sum(t["ops"] for t in trials),
            ms=median(times),
            passes_ms=times,
            per_group=[sum(x["arms"][arm]["correct"] for x in g["rows"]) for g in groups],
        )
        if "early" in trials[0]:
            result[arm]["promoted_queries"] = sum(q[arm].get("early", 0) > 0 for q in queries)
            result[arm]["early_solves"] = sum(
                t["correct"] and t["count"] <= t["early"] for t in trials
            )
    return result


def main():
    output = {}
    for name in ("trials", "conditional"):
        with (ROOT / (name + ".jsonl")).open() as f:
            header = json.loads(next(f))
            groups = list(map(json.loads, f))
        report = output[name] = {"training": header.get("cost", header.get("costs"))}
        for kind in sorted({g["kind"] for g in groups}):
            subset = [g for g in groups if g["kind"] == kind]
            report[kind] = summarize(subset)
            report[kind]["bank_setup_ns"] = sum(g["setup"] for g in subset)
    with (ROOT / "online.jsonl").open() as f:
        output["online"] = {b["regime"]: summarize(b["trials"]) for b in map(json.loads, f)}
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
