"""Fresh-process paired measurements on unchanged archived workloads."""

import argparse
import json
from pathlib import Path
from statistics import median
import subprocess
import sys

HERE=Path(__file__).resolve().parent


def main(baseline,repeats):
    runtime=HERE.parent/"synthetic"/"cumulative"
    previous=HERE.parent/"c123"
    workers=[previous/"matched.py",HERE.parent/"c122"/"matched.py"]
    rows={"c123":[],"c126":[]}
    for i in range(repeats):
        arms=[("c123",baseline),("c126",runtime)]
        for label,path in arms if i%2 else reversed(arms):
            metrics={}
            for worker in workers:
                data=subprocess.check_output([sys.executable,str(worker),"--worker",str(path)])
                metrics.update(json.loads(data))
            rows[label].append(metrics)
    (HERE/"matched.json").write_text(json.dumps(rows,indent=2)+"\n")
    for label,records in rows.items():
        print(label,json.dumps({key:median(r[key] for r in records) for key in records[0]}))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--baseline",type=Path,required=True)
    parser.add_argument("--repeats",type=int,default=8)
    args=parser.parse_args()
    main(args.baseline.resolve(),args.repeats)
