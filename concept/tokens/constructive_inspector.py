"""Machine-readable inspection of a live constructive search."""
import argparse
import json
from pathlib import Path

from concept.tokens.constructive_reasoner import Constructor
from concept.tokens.cognitive_inspector import CognitiveInspector
from concept.tokens.recursive_library import RecursiveLibrary, encode, references


def inspect_search(graph, observations, names, *, detail="full"):
    expr, work = Constructor(graph.lib, graph.domains).solve(observations, tuple(names))
    result = {"schema":1,"kind":"recorded_search","objective":encode(observations),
              "expression":encode(expr) if expr else None,"work":encode(work.snapshot()),
              "trace_limit":24,"execution":None,"dependencies":{}}
    if expr and observations:
        inspector = CognitiveInspector(graph)
        result["execution"] = inspector.execute(expr, observations[0][0], detail)
        result["dependencies"] = {tid:inspector.decomposition(tid, 3) for tid in references(expr)}
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("graph")
    p.add_argument("observations",help="JSON file containing [environment, output] pairs")
    p.add_argument("--names",required=True,help="Comma-separated variable names")
    p.add_argument("--detail",choices=("none","summary","full"),default="full")
    args=p.parse_args()
    raw=json.loads(Path(args.graph).read_text())
    if "active" in raw and "archive" in raw:
        from concept.tokens.canonical_storage import join
        raw=join(raw["active"],raw["archive"])
    graph=RecursiveLibrary.restore(json.dumps(raw.get("graph",raw)))
    rows=json.loads(Path(args.observations).read_text())
    print(json.dumps(encode(inspect_search(graph,rows,args.names.split(","),detail=args.detail)),
                     default=str,sort_keys=True,indent=2))


if __name__ == "__main__": main()
