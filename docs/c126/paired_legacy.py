"""Same-process paired replay with the exact same runtime code."""

import argparse
import json
from pathlib import Path
from statistics import median
import sys
from time import process_time_ns

from capabilities import Model, load

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"c119"))
from legacy import corpus


def main(baseline):
    packs=json.loads((baseline/"manifest.json").read_text())["packs"]
    old=Model(r for pack in packs for r in json.loads((baseline/pack).read_text()))
    current=load()
    tasks=list(corpus())
    assert len(tasks)==344
    model={"c123":old,"c126":current}
    results={name:[] for name in model}
    reference=[old.solve(task) for task,_ in tasks]
    for index in range(20):
        for version in model if index%2 else reversed(model):
            start=process_time_ns()
            answers=[model[version].solve(task) for task,_ in tasks]
            results[version].append(process_time_ns()-start)
            assert answers==reference
    print(json.dumps(dict(cpu_ns=results,medians_ns={v:median(t) for v,t in results.items()})))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("baseline",type=Path)
    main(parser.parse_args().baseline)
