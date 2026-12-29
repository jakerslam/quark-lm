"""Cross-check semantic output sets and costs by equal budgets."""
from statistics import median
from .compounding72 import ROOT,json
from .compounding72_summary import summarize


def keys(row):
    return {tuple(a["key"]) for w in row["waves"] for a in w["awards"]}


def read(name):
    with (ROOT/name).open() as f:
        return list(map(json.loads,f))


def report():
    result = {}
    for file in ("trials","wide","intervention"):
        rows = read(file+".jsonl")
        by_name = {}
        for name in sorted({d["name"] for d in rows}):
            matches = [row for row in rows if row["name"]==name]
            ref = next(row for row in matches if row["arm"]=="primitive")
            entries = {}
            for arm in sorted({row["arm"] for row in matches}):
                sub = [row for row in matches if row["arm"]==arm]
                assert all(keys(row)==keys(sub[0]) for row in sub)
                assert all([w["new"] for w in row["waves"]]==[w["new"] for w in ref["waves"]]
                           for row in sub)
                costs = [row["waves"][-1]["cumulative_ms"] for row in sub]
                entries[arm] = dict(median_ms=median(costs),costs=costs,
                    additional=sorted(keys(sub[0])-keys(ref)),lost=sorted(keys(ref)-keys(sub[0])),
                    completed=summarize([sub[0]],float("inf")),
                    at_two_seconds=[summarize([row],2000)["implications"] for row in sub])
            if "shallow" in entries:
                entries["depth_only_gain"] = sorted(
                    keys(next(row for row in matches if row["arm"]=="recent")) -
                    keys(next(row for row in matches if row["arm"]=="shallow")))
            by_name[name] = entries
        result[file] = by_name
    return result


if __name__=="__main__":
    (ROOT/"diagnostics.json").write_text(json.dumps(report(),indent=2))
