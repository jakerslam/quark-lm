"""On symmetric graphs every directed walk reduces to a power of R."""
import json
from experiment import C, atom, holds, pair, panel, path
from experiment import _all_3node_graphs

graphs=_all_3node_graphs()+list(panel(80,6,1200))
masks={}
for length in range(2,16):
    a=pair(atom(C),atom(path('+'*length)))
    masks[length]=sum(1<<i for i,g in enumerate(graphs) if holds(a,g))
out={}
for n in [100,1000,10000]:
    lengths={1+i.bit_length() for i in range(1,n+1)}
    out[n]=dict(distinct=len({masks[k] for k in lengths}),
                accepted={k:masks[k].bit_count() for k in sorted(lengths)})
print(json.dumps(out,indent=1))
