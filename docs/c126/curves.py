"""Export replayable learning checkpoints in a compact CSV."""

import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

from summarize import cost,read

HERE=Path(__file__).resolve().parent


def main():
    groups=defaultdict(list)
    for batch in read(HERE/"confirmatory.jsonl.gz")[1:]:
        groups[batch["regime"],batch["kind"],batch["mode"]].append(batch)
    with (HERE/"learning.csv").open("w",newline="") as stream:
        writer=csv.writer(stream,lineterminator="\n")
        writer.writerow(("regime","policy","bounds","request","verified",
                         "new_path","exploration","mean_calls","cpu_us"))
        for (regime,kind,mode),batches in sorted(groups.items()):
            for i,rows in enumerate(zip(*(batch["rows"] for batch in batches)),1):
                writer.writerow((regime,kind,mode,i,
                    mean(row["status"]=="verified" for row in rows),
                    mean(row["witness_edge"]=="road1.0" for row in rows),
                    mean(row["explore"] for row in rows),
                    mean(row["stats"].get("calls",0) for row in rows),
                    round(mean(cost(row) for row in rows)/1000,3)))
if __name__=="__main__":
    main()
