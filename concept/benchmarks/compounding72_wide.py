"""Post hoc size-seven transfer and an intentionally favorable diagnostic."""
from .compounding72 import ROOT, corpus, run, audit, json


def challenges(sets,held):
    paths = json.loads((ROOT/"bridges7.json").read_text())["paths"]
    chosen = sorted({tuple(t["sequence"]) for t in paths if len(t["sequence"])>=3})
    for i,sequence in enumerate(chosen):
        # A distinct filler enables discovery from the first stage.
        keys = [sequence[0],"3.0",*sequence[1:]]
        def take(src):
            return [src[k[0]][int(k[-1])] for k in keys]
        yield "+".join(sequence),take(sets),take(held)


if __name__=="__main__":
    graphs,sets,held = corpus()
    for name,episodes,checks in challenges(sets,held):
        for arm in ("primitive","recursive","recent"):
            waves,lr = run(graphs,episodes,arm,wide=True,challenge=True)
            audit(waves,lr,checks)
            print(json.dumps(dict(name=name,arm=arm,waves=waves)),flush=True)
    for name,episodes in sets.items():
        for arm in ("primitive","recursive"):
            waves,lr = run(graphs,episodes,arm,wide=True)
            audit(waves,lr,held[name])
            print(json.dumps(dict(name=name,arm=arm,waves=waves)),flush=True)
