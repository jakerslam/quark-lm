import json
import sys
from pathlib import Path

def load(p):
    def clean(d):
        return {k:v for k,v in d.items() if not k.endswith("_ns") and "peak" not in k}
    lines=p.read_text().splitlines() if p.suffix==".jsonl" else [p.read_text()]
    return [json.loads(x,object_hook=clean) for x in lines]

for name in ("genesis.json","circuits.json","controls.json","loops.jsonl","tape.jsonl"):
    data=load(Path(name))
    assert data==load(Path(sys.argv[1])/name),name
    print(name,len(data),"matched")
