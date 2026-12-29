"""Ablate recursive depth only, leaving one-hop retained proof reuse intact."""
from .compounding72 import corpus,run,audit,json
from .compounding72_wide import challenges

if __name__=="__main__":
    graphs,sets,held = corpus()
    cases = list(challenges(sets,held))
    for rep in range(3):
        for i,(name,episodes,checks) in enumerate(cases):
            arms = ["recent","shallow","primitive"]
            j = (i+rep)%3
            for arm in arms[j:]+arms[:j]:
                waves,lr = run(graphs,episodes,arm,wide=True,challenge=True)
                audit(waves,lr,checks)
                print(json.dumps(dict(name=name,rep=rep,arm=arm,waves=waves)),flush=True)
