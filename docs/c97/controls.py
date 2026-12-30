from auxiliary import *
import gzip, json, statistics as st, sys

seeds = [7, 11] if sys.argv[1] == "dev" else json.load(open("seeds.json"))
goals()
with gzip.open(sys.argv[1] + "-credit.gz", "xt") as f:
    for a in "uniform local td trace intervene exclude sample sparse".split():
        rows = []
        for s in seeds:
            out = credit(s, a)
            rows.append(out[:-1])
            print(json.dumps([s, a, out]), file=f)
        print(a, *map(st.mean, zip(*rows)))
