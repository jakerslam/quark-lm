"""Separate audit reconstructing the teacher and checking structural redundancy."""
import random,json
from collections import Counter
counts=Counter()
for line in open('raw.jsonl'):
    n,k,mode,seed,(_,_,rows)=json.loads(line)
    gen=random.Random(seed)
    for _ in range(4):
        gen.shuffle(list(range(k)))
    law=[[gen.randrange(k) for _ in range(4)] for _ in range(3)]
    for t,row in enumerate(rows):
        value=gen.randrange(10000)
        assert value==row[-1]
        expected=[]
        for stage,layer in enumerate(law):
            r=(layer[value&3]+int(t>=64))%k
            expected.append(r)
            value=(value<<1)+stage+r
        assert row[-2]==expected[:len(row[-2])]
        assert row[2]==(expected==row[-2])
        counts[mode]+=row[2]
print(counts)
