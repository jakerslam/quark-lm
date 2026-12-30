from experiment import run,HERE
import json,tracemalloc
seed=json.loads((HERE/'seeds.json').read_text())[0]
tracemalloc.start()
for row in run(seed,10000,False):
    print(json.dumps(dict(layout=row['layout'],peak_so_far=tracemalloc.get_traced_memory()[1],
                          retained_bytes=row['bytes'])))
