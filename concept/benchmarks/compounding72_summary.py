"""No credit for unfinished waves or helpers used only within a wave."""
import json
from statistics import median
from .compounding72 import ROOT


def summarize(rows,budget):
    waves = [w for row in rows for w in row["waves"] if w["cumulative_ms"]<=budget]
    awards = [a for w in waves for a in w["awards"]]
    chains = [a["ancestry"] for a in awards]
    return dict(waves=len(waves), acquired=sum(t.get("audit",False) for w in waves for t in w["new"]),
                implications=len(awards),
                cross=sum(len(h)>1 and h[-1][0]>h[-2][0] for h in chains),
                deep=sum(len(set(i for i,_ in h))>=3 for h in chains))


def report(records):
    result = {}
    for part in ("disjoint","nested"):
        arms = {}
        for arm in ("primitive","recursive"):
            runs = [[row for row in records if (row["name"]=="nested")==(part=="nested")
                     and row["arm"]==arm and row["rep"]==rep] for rep in range(3)]
            assert all(len(run)==(1 if part=="nested" else 6) for run in runs)
            for run in runs[1:]:
                for row,ref in zip(run,runs[0]):
                    for w,v in zip(row["waves"],ref["waves"]):
                        assert (w["new"],w["awards"]) == (v["new"],v["awards"])
            costs = [sum(r["waves"][-1]["cumulative_ms"] for r in run) for run in runs]
            stages = [median(sum(w["stages_ms"][i] for row in run for w in row["waves"])
                             for run in runs) for i in range(3)]
            arms[arm] = dict(cost_ms=costs,median_ms=median(costs),stages=stages,
                proof_searches=sum(r["waves"][-1]["proof_searches"] for r in runs[0]),
                final_multi=sum(r["waves"][-1]["multi"] for r in runs[0]),
                budgets={ms:[summarize(run,ms) for run in runs] for ms in (500,1000,2000,4000)})
        result[part] = arms
    return result


if __name__=="__main__":
    with (ROOT/"trials.jsonl").open() as f:
        data = report(list(map(json.loads,f)))
    (ROOT/"summary.json").write_text(json.dumps(data,indent=2))
