"""Audit portability, atomic rejection and bounded operation behavior."""
import copy
import json
from pathlib import Path
from time import process_time_ns
from library import Library, load_model, read, ROOT

def main():
    start=process_time_ns()
    math=load_model('mathematics')
    spatial=load_model('spatial')
    integrated=load_model('integrated')
    geometry=spatial.export(['spatial.fit'])
    assert {r['id'] for r in geometry}=={'spatial.fit','spatial.width','math.eq','math.le'}
    # Move the exact portable export to a model originally containing math alone.
    payload=json.dumps(geometry)
    math.import_records(json.loads(payload))
    before=math.export(math.records)
    math.import_records(json.loads(payload))
    assert math.export(math.records)==before
    checked=0
    for w in range(1,9):
        for d in range(1,9):
            for axis in (0,1):
                for opening in range(1,9):
                    result=math.call('spatial.fit',w,d,axis,opening)
                    assert result==integrated.call('spatial.fit',w,d,axis,opening)==((w,d)[axis]<=opening)
                    checked+=1
    invalid=[]
    altered=copy.deepcopy(geometry)
    altered[-1]["scope"]="incompatible revision"
    invalid.append(('conflict',math,altered))
    invalid.append(('missing dependency',Library(),[r for r in geometry if r['id']!='math.le']))
    altered=copy.deepcopy(geometry)
    altered[-1]['evidence'][0][1]=99
    invalid.append(('fixture mismatch',Library(),altered))
    altered=copy.deepcopy(geometry)
    r=next(r for r in altered if r['id']=='spatial.width')
    r['body']=['call','spatial.width',['arg',0],['arg',1],['arg',2]]
    r['dependencies']=['spatial.width']
    invalid.append(('cycle',Library(),altered))
    rejected=[]
    for name,dest,records in invalid:
        old=dest.export(dest.records)
        try:
            dest.import_records(records)
        except ValueError:
            rejected.append(name)
        else:
            raise AssertionError(name)
        assert dest.export(dest.records)==old
    try:
        math.call('spatial.fit',9,2,0,3)
    except ValueError:
        rejected.append('outside scope')
    else:
        raise AssertionError('out-of-scope call accepted')
    print(json.dumps(dict(cross_model_checks=checked,rejected=rejected,portable_bytes=len(payload),
                          import_and_verify_ns=process_time_ns()-start),indent=2))

if __name__=='__main__':main()
