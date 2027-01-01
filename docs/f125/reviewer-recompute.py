"""Independent audit of the archive. No imports from the benchmark or solver."""
from pathlib import Path
from collections import Counter,defaultdict
from random import Random
from statistics import median
from math import sqrt,log
from copy import deepcopy
import sys,gzip,json

def replay(seed,family,policy,regime,n,width=4,depth=3,prior=None,condition=None):
    r=Random(seed)
    history=defaultdict(Counter)
    if prior is not None:r,history=deepcopy(prior)
    data=Random(seed+(201 if condition else 0))
    table=[]
    route=family=="route"
    for j in range(n):
        favored=1
        context="base"
        if regime=="gradual":favored=width-2 if data.random()<j/127 else 1
        if regime in ("abrupt","unseen") and j>=64:
            favored=width-2
            if regime=="unseen":context="new"
        if regime=="alternating":
            context=str(j%2)
            if not j%2:favored=width-2
        if regime=="return" and 42<=j<84:favored,context=width-2,"new"
        if regime=="every":favored=data.randrange(width)
        if policy=="global":context="global"
        extra=int(data.randrange(200)%2==0)
        length=[depth+(i%3 if regime!="equal" else 0) for i in range(width)]
        times={i:length[i]+route+(extra if i==favored else 0) for i in range(width)
               if regime=="equal" or i in (favored,(favored+1)%width)}
        if policy=="direct":
            table.append(("verified",min(times.values()),0,1,sum(length)+2*route))
            continue
        offset=2 if condition=="reversed" else 0
        options=[(i+offset)%width for i in range(width)]
        h=history[context]
        calls=sent=0
        elapsed=None
        for tries in range(1,9):
            if policy=="fixed":key=options[0]
            elif policy in ("uniform","uniform_cold","restart"):key=r.choice(options)
            elif policy=="last":key=h["best"] if "best" in h and h["best"] in options else options[0]
            elif policy!="ucb" and r.random()<0.12:key=r.choice(options)
            else:
                def score(x):
                    trials=h[x,"tries"]
                    mean=(h[x,"ok"]+1)/(trials+2)
                    if policy=="ucb":
                        return mean+sqrt(2*log(2+sum(h[k,"tries"] for k in options))/(trials+1))
                    if policy=="cost":return mean/((8+h[x,"work"])/(1+trials))
                    return mean
                key=max(r.sample(options,len(options)),key=score)
            i=(key-offset)%width
            prefix=route and (tries==1 or policy=="uniform_cold")
            sent+=length[i]+2*prefix
            calls+=1+prefix
            ok=i in times
            h[key,"tries"]+=1
            h[key,"ok"]+=int(ok)
            h[key,"work"]+=length[i]+1+3*prefix+ok*(length[i]+route)
            if ok:
                h["best"]=key
                elapsed=times[i]
                break
            if policy!="restart":options.remove(key)
        table.append(("verified" if elapsed else "exhausted",elapsed,tries,calls,sent))
    return table,(r,history)

def check(row,reference):
    for sample,expected in zip(row["rows"],reference,strict=True):
        status,ns,c,t=sample
        got=(status,t,c.get("attempts",0),c["calls"],c["input_rows"])
        assert got==expected,(got,expected)
    for k in range(2):
        total=sum(t[1][k] for t in row["rows"])+sum(row[s][k] for s in ("setup","export","restore"))
        assert row["lifecycle_ns"][k]==total
    return len(reference)

def run(path):
    counts=Counter()
    sections=Counter()
    costs=defaultdict(dict)
    totals=Counter()
    seeds=json.loads(Path(__file__).with_name("reviewer-seeds.json").read_text())
    with gzip.open(path,"rt") as src:
        for row in map(json.loads,src):
            section=row["section"]
            sections[section]+=1
            if section=="transfer":
                seed=row["seed"]
                _,trained=replay(seed,"route","cost","stable",100)
                for key in ("warm","cold"):
                    rows,_=replay(seed,"plan","cost","stable",32,
                                  prior=trained if key=="warm" else None,condition=row["condition"])
                    counts[section]+=check(row[key],rows)
            elif section in ("stream","scale"):
                seed,arm,fam=row["seed"],row["arm"],row["family"]
                assert seed in seeds
                reg=row.get("regime","stable")
                rows,_=replay(seed,fam,arm,reg,128 if section=="stream" else 32,
                              width=row.get("width",4),depth=row.get("depth",3))
                counts[section]+=check(row,rows)
                if section=="stream":
                    costs[fam,reg,seed][arm]=row['lifecycle_ns'][0]
                    totals[fam,arm]+=sum(x[0]=="verified" for x in rows)
    print('record groups',dict(sections))
    print('verified row records',dict(counts))
    for fam in ("route","plan"):
        for reg in sorted({g for f,g,s in costs if f==fam}):
            paired=[costs[fam,reg,s] for s in seeds]
            gains=[100*(1-p["cost"]/p["last"]) for p in paired]
            print(fam,reg,"cost vs last paired median percent saving",round(median(gains),3))
        print(fam,'verified out of',len(seeds)*128*8,
              {arm:n for (f,arm),n in totals.items() if f==fam})

if __name__=="__main__":run(sys.argv[1])
