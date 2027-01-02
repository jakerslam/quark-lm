"""Exploratory conventional ordering and a stale-incumbent minimization."""

import json
from random import Random
from statistics import median
from time import process_time_ns

from experiments import HERE, instance, play
from pathways import Preference, investigate, load


class EligibleIncumbent(Preference):
    """Post-lock repair: losing eligibility is sufficient to replace the incumbent."""
    def select(self, context, keys):
        if not self.attempted:
            old=self.history.get(context,{}).get("winner")
            if old is not None and old not in keys:
                self.attempted.add(old)
        return super().select(context,keys)


def stale_probe(model):
    low=["quick","s","g",1,1,3]
    slow=[["long.0","s","n",2,1,3],["long.1","n","g",3,1,3]]
    arms=[dict(key="quick",ids=["quick"]),dict(key="long",ids=[row[0] for row in slow])]
    base=dict(family="route",context="same",arms=arms,problem=dict(
        source="s",target="g",budget=10,deadline=10,width=2,edges=[low,*slow]))
    changed=base | {"problem":base["problem"] | {"edges":[[*low[:5],1],*slow]}}
    for kind in (Preference, EligibleIncumbent):
        policy=kind("last",11)
        before=investigate(model,base,policy,"relaxed")
        after=investigate(model,changed,policy,"relaxed")
        assert before["winner"]=="quick"
        assert after["witness"][3]==["long.0","long.1"]
        assert after["winner"]==("quick" if kind is Preference else "long")
        print(kind.__name__,"witness",after["witness"][3],"stored",after["winner"])


def main():
    model=load()
    stale_probe(model)
    seeds=json.loads((HERE/"reviewer-seeds.json").read_text())
    for regime in ("improve","equal","switch","crowded"):
        medians={arm:[] for arm in ("first","shortest","last","novel")}
        arrivals={arm:[] for arm in medians}
        for seed in seeds:
            rng=Random(seed)
            data=[instance(rng,i,regime) for i in range(128)]
            for arm in medians:
                if arm=="shortest":
                    start=process_time_ns()
                    tasks=[dict(t,arms=sorted(t["arms"],key=lambda a:len(a["ids"]))) for t in data]
                    prep=process_time_ns()-start
                else:
                    tasks,prep=data,0
                result=play(model,{"first":"fixed","shortest":"fixed"}.get(arm,arm),
                            "relaxed",seed,tasks)
                medians[arm].append((result["lifecycle_ns"][0]+prep)/1e6)
                arrivals[arm].append(next((i for i,row in enumerate(result["rows"])
                                            if row["witness_edge"]=="road1.0"),None))
        print(regime,json.dumps({arm:dict(median_cpu_ms=round(median(values),3),
                  new_seen=sum(v is not None for v in arrivals[arm])) for arm,values in medians.items()}))


if __name__=="__main__":
    main()
