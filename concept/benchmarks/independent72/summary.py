"""Compute strict lineage depth and equal-budget credit for restored checkpoints."""
from statistics import median
from .ladder import ROOT,json


def lineage(row):
    paths = {}
    for w in row["waves"]:
        for link in w["links"]:
            i,p,g = link["member"],link["helper"],link["goal"]
            assert int(i)>int(p)
            paths[i,g] = paths.get((p,g),[p])+[i]
    return max((len(x)-1 for x in paths.values()),default=0)


def summarize(name):
    rows = list(map(json.loads,(ROOT/name).read_text().splitlines()))
    out = {}
    for arm in sorted({d["arm"] for d in rows}):
        runs = [d for d in rows if d["arm"]==arm]
        assert len(runs)==9
        def total(fn):
            return [sum(fn(d) for d in runs if d["rep"]==rep) for rep in range(3)]
        def credit(d,cap):
            return max([len(w["pairs"]) for w in d["waves"] if w["total_ms"]<=cap]+[0])
        times = total(lambda d:d["waves"][-1]["total_ms"])
        out[arm] = dict(cpu_ms=times,median_ms=median(times),max_transitions=max(map(lineage,runs)),
            transitions_by_case=[lineage(d) for d in runs if not d["rep"]],
            charges={cap:total(lambda d:credit(d,cap)) for cap in (250,500,1000,2000)},
            stages=[median(total(lambda d:sum(w["stages_ms"][k] for w in d["waves"])))
                    for k in range(4)],
            init_ms=median(total(lambda d:d["init_ms"])),
            counts=[d["waves"][-1]["counts"] for d in runs if not d["rep"]])
    return out


if __name__=="__main__":
    (ROOT/"summary.json").write_text(json.dumps({k:summarize(k+".jsonl")
                                for k in ("ladder","traversal")},indent=2))
