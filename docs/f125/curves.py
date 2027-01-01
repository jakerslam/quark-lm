"""Plot seed-averaged feasibility work and CPU over stable training."""

from collections import defaultdict
import gzip
import json
from pathlib import Path
from statistics import mean
import sys


def main(source, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors={"direct":"black","uniform":"#355d85","last":"#10816e","success":"#ae6b10","cost":"#922a5f","ucb":"#7156ad"}
    groups=defaultdict(list)
    with gzip.open(source,"rt") as stream:
        for line in stream:
            r=json.loads(line)
            if r["section"]=="stream" and r["regime"]=="stable" and r["arm"] in colors:
                groups[r["family"],r["arm"]].append(r["rows"])
    fig, axes = plt.subplots(2,2,figsize=(10,6),sharex=True,layout="constrained")
    for col,family in enumerate(("route","plan")):
        for arm,color in colors.items():
            values = groups[family,arm]
            assert len(values)==24
            elapsed = [mean(request[1][0]/1000 for request in samples) for samples in zip(*values)]
            calls = [mean(request[2].get("calls",0) for request in samples) for samples in zip(*values)]
            for ax,points in ((axes[0,col],calls),(axes[1,col],elapsed)):
                filtered = [mean(points[max(0,i-7):i+1]) for i in range(len(points))]
                ax.plot(range(1,129), filtered,color=color,label=arm,linewidth=1.5)
        axes[0,col].set_title({"route":"Resource-constrained routes","plan":"Guarded plans"}[family])
        axes[1,col].set_xlabel("Investigation")
        for ax in axes[:,col]:
            ax.grid(alpha=.2)
    axes[0,0].set_ylabel("Canonical calls per request")
    axes[1,0].set_ylabel("CPU μs per request")
    axes[0,1].legend(frameon=False,ncols=2,fontsize=8)
    fig.suptitle("Stable workloads, 24 seeds and trailing eight-request means")
    fig.savefig(output,dpi=160)


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
