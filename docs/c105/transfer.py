"""Post-lock storage-to-planner import diagnostic. No modifications to the planner."""
import tempfile
from time import process_time_ns
from run import *
from library import Library, load_model, read

def main():
    start=process_time_ns()
    math=load_model('mathematics')
    spatial=load_model('spatial')
    acquire=process_time_ns()-start
    start=process_time_ns()
    bundle=spatial.export(['spatial.fit'])
    with tempfile.TemporaryDirectory() as path:
        f=Path(path)/'port.json'
        f.write_text(json.dumps(bundle,sort_keys=True))
        size=f.stat().st_size
        export=process_time_ns()-start
        start=process_time_ns()
        math.import_records(read(f))
        imported=process_time_ns()-start
    full=library_for('resource')
    seeds=json.loads((HERE/'seeds.json').read_text())['interaction']
    rows=[]
    for seed in seeds:
        c=interaction(seed)
        start=process_time_ns()
        p=compile_case(c,math)
        ground=process_time_ns()-start
        assert p==compile_case(c,full)
        got=run_search(p,'shared-indexed')
        assert (got['status'],got['finish'])==oracle(c)
        rows.append(dict(seed=seed,ground_ns=ground,result=got))
    print(json.dumps(dict(stage='post-lock diagnostic',bundle_bytes=size,load_ns=acquire,
                          export_ns=export,import_ns=imported,records=rows),indent=2))
if __name__=='__main__':main()
