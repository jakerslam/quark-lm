"""Independent recomputation from recorded data. Does not import the generator."""
from collections import defaultdict
from fractions import Fraction
import json
from pathlib import Path

def reference(family, query):
    v = {e["role"].split(".")[-1]: e["value"] for e in query["facts"]}
    if family == "reservoir":
        t = Fraction(v["length"]*v["width"]*v["depth"], v["rate"])
        return t + v["start"] <= v["deadline"]
    if family == "circuit":
        return (v["voltage"]**2*v["duration"]*(v["r1"]+v["r2"])
                <= v["budget"]*v["r1"]*v["r2"])
    if family == "lever":
        return Fraction(v["moment"],v["force"]) <= v["clearance"]
    if family == "work":
        return Fraction(v["budget"],v["force"]) >= v["distance"]
    raise AssertionError(family)

if __name__ == "__main__":
    groups = defaultdict(set)
    observed = defaultdict(list)
    for row in map(json.loads, Path(__file__).with_name("raw.jsonl").read_text().splitlines()):
        seed, family, arm, query, truth, count, prep, cpu, response = row
        assert reference(family, query) is truth
        assert response["values"]["derived:"+query["objective"]] is truth
        key = tuple(sorted((x["role"],x["type"],x["value"]) for x in query["facts"]))
        groups[family].add(key)
        observed[arm].append((seed,family,key,prep,cpu))
    assert all([r[:3] for r in obs] == [r[:3] for r in observed["full"]]
               for obs in observed.values())
    for family, keys in groups.items():
        print(family, "distinct",len(keys))
    for arm, obs in observed.items():
        print(arm, "correct", len(obs), "preparation and execution CPU ns",
              sum(r[3] for r in obs),sum(r[4] for r in obs))
