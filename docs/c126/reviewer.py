"""Independent held-out equations, graph enumeration and exploration controls."""
from pathlib import Path
from fractions import Fraction as Q
from copy import deepcopy
from collections import Counter
from hashlib import sha256
from itertools import chain
import json
import sys

def frozen(filename, digest):
    raw = Path(__file__).with_name(filename).read_bytes()
    assert sha256(raw).hexdigest() == digest
    return json.loads(raw)

seeds = frozen('reviewer-seeds.json', '75a9b2961d885bba3f855eb71e01fa7bb0f21e2ede5caa9f9b4b0e084017a211')
cases = frozen('reviewer-challenges.json', 'a5c6bda5710435c90c49b1ef30c255dc4e58d364ee47bbbe68c29b34ce96a6b2')

def query(role, values):
    family = role.split('.')[0]
    schema = dict(mixed=[('voltage','V'),('r1','ohm'),('r2','ohm'),('r3','ohm'),
                         ('duration','s'),('budget','J'),('steady','bool')],
                  kinematics=[('initial_velocity','m/s'),('acceleration','m/s2'),
                              ('duration','s'),('constant','bool')])[family]
    assert len(schema) == len(values) + 1
    facts = [dict(id=f'obs{i}',role=f'{family}.{name}',type=unit,value=value)
             for i, ((name,unit),value) in enumerate(zip(schema,[*values,True]))]
    return dict(objective=role,facts=facts)

def equations():
    for row in cases['dc']:
        v,r,s,u,t,b = row['inputs']
        # Independent check from summed branch conductances.
        p = v*v*(Q(1,r+s)+Q(1,u))
        assert p == Q(row['watts']) and p*t == Q(row['joules']) and (p*t <= b) is row['fits']
        for name,ans in [('mixed.power',p),('mixed.energy',p*t),('mixed.within_budget',p*t <= b)]:
            yield query(name,row['inputs']),ans
    for row in cases['motion']:
        v,a,t = row['inputs']
        dx = v*t + Q(a*t*t,2)
        assert dx == Q(row['metres'])
        yield query('kinematics.displacement',row['inputs']),dx
        yield query('kinematics.final_velocity',row['inputs']),v+a*t

def routes(groups, deadline, budget, width, context='orchard'):
    problem = dict(edges=list(chain.from_iterable(groups)),source='s',target='g',
                   deadline=deadline,budget=budget,width=width)
    arms = [dict(key='arm'+str(i),enabled=True,ids=[r[0] for r in rows])
            for i,rows in enumerate(groups)]
    return dict(family='route',context=context,problem=problem,arms=arms)

def oracle(p):
    # Dropping a cycle cannot worsen either nonnegative cost.
    def visit(node,t,e,seen):
        if node == p['target']:
            yield [t,e]
            return
        for key,u,v,dt,de,w in p['edges']:
            if u != node or v in seen or w < p['width']:
                continue
            if t+dt <= p['deadline'] and e+de <= p['budget']:
                yield from visit(v,t+dt,e+de,seen|{v})
    return min(visit(p['source'],0,0,{p['source']}),default=None)

def problems():
    for spec in cases['bounds']:
        for deadline,budget,width,answer in spec['spec']:
            q = routes([spec['edges']],deadline,budget,width)
            assert oracle(q['problem']) == answer
            yield q,answer

def replay(p,witness):
    _,elapsed,used,path = witness
    node,t,e = p['source'],0,0
    lookup = {row[0]:row[1:] for row in p['edges']}
    for name in path:
        u,v,dt,de,w = lookup[name]
        assert u == node and w >= p['width']
        t,e,node = t+dt,e+de,v
    assert t == elapsed <= p['deadline'] and e == used <= p['budget'] and node == p['target']
    return [t,e]

def baseline():
    from formulation import load,solve
    model = load()
    statuses = Counter((q['objective'],solve(model,q)['status']) for q,want in equations())
    print('F125',dict(statuses),'frozen graph optima',len(list(problems())))
    assert all(status=='unsupported' for name,status in statuses)

def field_checks(lib):
    from formulation import solve
    counts = Counter()
    def check(q,want,label):
        out = solve(lib,q)
        goal = q['objective']
        if out['status'] == 'verified':
            got = out['values'][goal]
        else:
            assert out['status'] == 'formulated' and out['answer']['status'] == 'evaluated',out
            got = out['answer']['values']['derived:'+goal]
        if type(got) is dict:
            got = Q(*got['fraction'])
        if type(want) is bool:
            assert got is want
        else:
            assert type(got) in (Q,int) and got == want,(got,want)
        counts[label,out['status']] += 1

    for q,want in equations():
        check(q,want,'frozen')
        q = deepcopy(q)
        if q['objective'].startswith('mixed'):
            q['facts'][0]['value'] *= -1
            q['facts'][1]['value'],q['facts'][2]['value'] = q['facts'][2]['value'],q['facts'][1]['value']
            q['facts'].reverse()
            check(q,want,'sign and series symmetry')
        else:
            for i in [0,1]: q['facts'][i]['value'] *= -1
            q['facts'].reverse()
            check(q,-want,'reverse axis')
    failures = Counter()
    for role,values,edits in [
        ('mixed.within_budget',[13,4,5,6,1,9999],[(i,n) for i in (1,2,3) for n in (0,-1)]+
            [(4,-1),(3,'remove'),(0,'conflict'),(-1,False),(-1,None),(-1,'remove')]),
        ('kinematics.displacement',[-5,3,5],[(2,-1),(1,'remove'),(0,'conflict'),(-1,False),(-1,None),(-1,'remove')])]:
        for i,new in edits:
            q = query(role,values)
            if new == 'remove':
                del q['facts'][i]
            elif new == 'conflict':
                q['facts'].append(dict(q['facts'][i],id='extra',value=0))
            else:
                q['facts'][i]['value'] = new
            out = solve(lib,q)
            assert out['status'] in ('unknown','blocked','inconsistent','ambiguous'),(q,out)
            assert not out.get('values') and not out.get('answer',{}).get('values')
            failures[role,out['status']] += 1
    print('equations',dict(counts),'negative cases',dict(failures))

def cases_with_unknown():
    for q,_ in problems():
        problem = q['problem']
        for i in range(len(problem['edges'])):
            for j in (3,4,5):
                modified = deepcopy(q)
                modified['problem']['edges'][i][j] = None
                yield modified
        yield q

def uncertainty(p):
    optimistic,known = [],[]
    for k,u,v,t,e,w in p['edges']:
        optimistic.append([k,u,v,t or 0,e or 0,p['width'] if w is None else w])
        if t is not None and e is not None and (w is not None or p['width']==0):
            known.append([k,u,v,t,e,w or 0])
    lower = oracle(dict(p,edges=optimistic))
    cert = oracle(dict(p,edges=known))
    status = ('infeasible' if lower is None else 'unknown' if cert is None
              else 'feasible' if lower != cert else 'optimal')
    return status,cert

def repeated_cases():
    f = cases['success']
    base = [f['incumbent']]
    def pack(groups):
        return routes(groups, f['deadline'], f['budget'], f['width'], f['context'])
    for key,alternative in [('shortcut',f['substitute']),('masked',f['substitute']+f['masked']),('control',f['control'])]:
        before,after = pack(base),pack(base+[alternative])
        assert oracle(before['problem']) == [9,9]
        assert oracle(after['problem']) == ([9,9] if key == 'control' else [3,7])
        yield key,before,after,f['warm'],f['later']


def stale(lib):
    f = cases['success']
    q = routes([f['substitute'], f['incumbent']],16,13,2)
    for kind in ('last','eps05','eps20','novel'):
        policy = make_policy(kind,seeds[0])
        investigate(lib,routes([f['substitute']],16,13,2),policy,'relaxed')
        unavailable = deepcopy(q)
        unavailable['arms'][0]['enabled'] = False
        out = investigate(lib,unavailable,policy,'relaxed',trace=True)
        assert replay(unavailable['problem'],out['witness']) == [9,9]
        print('disabled cheaper incumbent',kind,'actual',out['trace'][0][0],'winner',out['winner'])
        stale_costly = deepcopy(q)
        stale_costly['problem']['edges'][1][4] = 11
        out = investigate(lib,stale_costly,policy,'relaxed',trace=True)
        print('relaxation excludes incumbent',kind,'actual',out['trace'][0][0],'winner',out['winner'])
        assert replay(stale_costly['problem'],out['witness']) == [9,9]


def check_bounds(lib):
    table,cut,responses = Counter(),Counter(),Counter()
    for q in cases_with_unknown():
        p = q['problem']
        status,want = uncertainty(p)
        table[status] += 1
        exact = solve(lib,q,make_policy('fixed',0),contract='exact')
        assert exact['status'] == status,(q,exact,status)
        if want is not None:
            assert replay(p,exact['witness']) == want
        for mode in ('none','local','relaxed'):
            filtered,excluded = qualification(q,mode)
            if excluded:
                assert status == 'infeasible'
                cut[mode] += 1
            out = investigate(lib,q,make_policy('last',0),mode)
            responses[mode,out['status']] += 1
            assert out['status'] == ('verified' if want else status)
            if want is not None:
                assert replay(p,out['witness']) == want
            else:
                assert out['witness'] is None
    print('exact pessimistic/optimistic statuses',dict(table),'exclusions',dict(cut))
    print('witness contract',dict(responses))

    # Fragments don't meet independently but the union has a path. Both
    # procedures may be screened, without ruling out global feasibility.
    q = routes([[['a','s','v',1,1,2]],[['b','v','g',1,1,2]]],2,2,2)
    for mode in ('none','local','relaxed'):
        out = investigate(lib,q,make_policy('novel',0),mode)
        assert out['status'] == 'verified' and replay(q['problem'],out['witness']) == [2,2]
        cap = investigate(lib,q,make_policy('novel',0),mode,Limits(calls=0))
        assert cap['status'] == 'exhausted'
        print('cross-arm solution',mode,len(out['excluded']),'excluded',out['status'],'zero calls',cap['status'])

    # Checkpoint trap. Earliest prefix cannot afford the suffix but slower
    # prefix can. Exact fallback must recover the discarded prefix.
    q,_ = next(problems())
    q['problem']['budget'] = 8
    q['arms'][0].update(checkpoint='h',prefix_ids=['a','b'],ids=['c'])
    for calls in (2,3):
        out = investigate(lib,q,make_policy('last',0),'relaxed',Limits(calls=calls))
        assert not out['excluded'] and out['status']==('verified' if calls==3 else 'exhausted')
        if calls==3:
            assert replay(q['problem'],out['witness']) == [7,5]
        print('checkpoint tradeoff',calls,out['status'])

def streams(lib):
    for variant,before,after,warm,later in repeated_cases():
        for kind in ['last','eps05','eps20','novel','uniform','smallest','timebound']:
            totals = Counter()
            for seed in seeds:
                policy = make_policy(kind if kind not in ('smallest','timebound') else 'fixed',seed)
                visits = []
                for i in range(warm+later):
                    q = before if i<warm else after
                    if kind=='smallest':
                        q = dict(q,arms=sorted(q['arms'],key=lambda a:len(a['ids'])))
                    if kind=='timebound':
                        # Structural control using the same optimistic time score as screening.
                        from pathways import lower_bound
                        p = q['problem']
                        def score(a):
                            rows = [r for r in p['edges'] if r[0] in a['ids']]
                            return lower_bound(rows,p['source'],p['target'],p['width'],'time')
                        q = dict(q,arms=sorted(q['arms'],key=score))
                    saved = type(policy).restore(policy.portable()) if i in (warm,warm+later-1) else None
                    out = investigate(lib,q,policy,'relaxed',trace=True)
                    if saved:
                        assert investigate(lib,q,saved,'relaxed',trace=True)==out
                        assert saved.portable()==policy.portable()
                    assert out['status']=='verified'
                    w = replay(q['problem'],out['witness'])
                    if i<warm:
                        assert w == [9,9]
                        continue
                    alt = out['trace'][0][0]=='arm1'
                    assert w == (([12,12] if variant=='control' else [3,7]) if alt else [9,9])
                    visits.append(int(alt))
                    stats = out['stats']
                    totals['proxy'] += sum(stats[k] for k in ('calls','witness_steps','input_rows'))
                    totals['explore'] += out['explorations']
                totals['visited'] += int(any(visits))
                totals['choices'] += sum(visits)
                totals['last16'] += sum(visits[-16:])
                totals['retained'] += int(out['winner']=='arm1')
            print('streams',variant,kind,dict(totals))

if __name__ == '__main__':
    if '--baseline' in sys.argv:
        baseline()
        sys.exit(0)
    from pathways import investigate,qualification,load,make_policy,Preference,Policy,Limits,solve
    lib = load()
    stale(lib)
    field_checks(lib)
    check_bounds(lib)
    streams(lib)
