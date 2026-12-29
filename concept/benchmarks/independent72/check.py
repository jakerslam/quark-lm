"""Check output equality and summarize independent native construction runs."""
from .ladder import ROOT,json
from statistics import median


def check():
    result = {}
    for name in ("small","construction"):
        data = list(map(json.loads,(ROOT/(name+".jsonl")).read_text().splitlines()))
        assert len(data)==72
        def row(family,rep,arm):
            x, = [t for t in data if (t["family"],t["rep"],t["arm"])==(family,rep,arm)]
            return x["waves"]
        unequal = []
        for family in sorted({x["family"] for x in data}):
            for rep in range(3):
                native,rebuilt = (row(family,rep,a) for a in ("native","rebuild"))
                assert all(x["passed"] for x in native+rebuilt)
                assert all(w["uses_previous"] for w in native[1:])
                for i in range(1,4):
                    cut = row(family,rep,"remove"+str(i))
                    assert all(w["passed"] for w in cut[:i]) and not cut[i]["passed"]
                for i,(x,y) in enumerate(zip(native,rebuilt)):
                    if x["expr"]!=y["expr"]:
                        unequal.append([family,rep,i+1])
        if name=="construction":
            assert not unequal
        result[name] = dict(different=unequal)
        for arm in ("native","cold","rebuild"):
            batches = [[x for x in data if x["arm"]==arm and x["rep"]==i] for i in range(3)]
            totals = [sum(x["waves"][-1]["ms"] for x in batch) for batch in batches]
            result[name][arm] = dict(ms=totals,median_ms=median(totals),
                exams=sum(w["exams"] for x in batches[0] for w in x["waves"]),
                credit={cap:[sum(w["ms"]<=cap and w["passed"] for x in batch for w in x["waves"])
                             for batch in batches] for cap in (250,500,1000,2000)})
    parents = list(map(json.loads,(ROOT/"parent.jsonl").read_text().splitlines()))
    assert len(parents)==12
    for t in parents:
        ref = row(t["family"],t["rep"],"native")
        assert all(a["expr"]==b["expr"] and a["passed"] for a,b in zip(t["waves"],ref))
    result["parent_only_runs"] = len(parents)
    return result


if __name__=="__main__":
    (ROOT/"construction_summary.json").write_text(json.dumps(check(),indent=2))
