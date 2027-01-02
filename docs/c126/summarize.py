"""Seed-paired economics, coverage and learning checkpoints for Cycle 126."""

from collections import defaultdict
import gzip
import json
from pathlib import Path
from random import Random
from statistics import mean,median
import sys

def quantile(values, fraction):
    ordered=sorted(values)
    return ordered[int((len(ordered)-1)*fraction)]


def interval(values):
    rng=Random(126)
    boot=[median(rng.choices(values,k=len(values))) for _ in range(2000)]
    return [round(x,3) for x in (median(values),quantile(boot,.025),quantile(boot,.975))]


def cost(row):
    return row["work_ns"][0]+row["screening_ns"][0]


def break_even(run,reference):
    phases=("init","export","restore")
    balance=sum(reference[p][0]-run[p][0] for p in phases)
    path=[]
    for r,b in zip(run["rows"],reference["rows"]):
        balance+=cost(b)-cost(r)
        path.append(balance)
    if path[-1]<=0 or sum(r["status"]=="verified" for r in run["rows"]) < sum(
            r["status"]=="verified" for r in reference["rows"]):
        return None
    return next(i+1 for i in range(len(path)) if min(path[i:])>0)


def read(path):
    with gzip.open(path,"rt") as stream:
        return list(map(json.loads,stream))


def run(path):
    records=read(path)
    cohorts=defaultdict(dict)
    for row in records[1:]:
        key=(row["kind"],row["mode"])
        cohorts[row["regime"]][row["seed"],key]=row
    print("paired records",len(records)-1,"requests",sum(len(r["rows"]) for r in records[1:]),
          "canonical load CPU/wall ns",records[0]["canonical_load"])
    for regime,by_seed in sorted(cohorts.items()):
        seeds=sorted({s for s,_ in by_seed})
        assert len(seeds)==24 and len(by_seed)==240
        print("\n",regime)
        print("policy mode coverage lifecycle_ms phase_medians_ms bound/work request_p95_us"
              " loops calls exclusions exploration newcomer_seen first_seen adopted_by_end"
              " promotion_break_even_vs_last payload_bytes")
        for key in sorted({k for _,k in by_seed}):
            runs=[by_seed[s,key] for s in seeds]
            flat=[r for run in runs for r in run["rows"]]
            verified=sum(r["status"]=="verified" for r in flat)
            new=[next((i+1 for i,r in enumerate(run["rows"]) if r["witness_edge"]=="road1.0"),None)
                 for run in runs]
            lag=[x-48 for x in new if x is not None]
            desired="arm0" if regime=="rotated" else "arm1"
            adopted=sum(run["rows"][-1]["incumbent"]==desired for run in runs)
            breaks=[break_even(run,by_seed[run["seed"],("last","relaxed")]) for run in runs]
            reached=[v for v in breaks if v is not None]
            phases=[round(median(sum(r[p][0] for r in run["rows"]) for run in runs)/1e6,3)
                    for p in ("screening_ns","work_ns")]
            print(*key,round(verified/len(flat),4),
                  round(median(r["lifecycle_ns"][0] for r in runs)/1e6,3),phases,
                  round(quantile([cost(r) for r in flat],.95)/1000,3),
                  round(mean(r["stats"].get("attempts",0) for r in flat),3),
                  round(mean(r["stats"].get("calls",0) for r in flat),3),
                  round(mean(r["rejected"] for r in flat),3),
                  sum(r["explore"] for r in flat),len(lag),median(lag) if lag else None,adopted,
                  (len(reached),median(reached) if reached else None),
                  median(r["preference_bytes"] for r in runs))
            for run in runs:
                if "memory" in run:
                    print("memory traced retained/peak for first seed",*key,*run["memory"])
        for key in (("eps05","relaxed"),("eps20","relaxed"),("novel","relaxed"),("uniform","relaxed")):
            gains=[100*(1-by_seed[s,key]["lifecycle_ns"][0]/
                        by_seed[s,("last","relaxed")]["lifecycle_ns"][0]) for s in seeds]
            print("paired lifecycle saving vs last [% median,95% bounds]",*key,interval(gains))


if __name__=="__main__":
    run(Path(sys.argv[1]))
