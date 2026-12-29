"""Research-only inverse paths mined from verified answers."""
from collections import Counter
from fractions import Fraction as F
from itertools import product
import json
from random import Random
from time import perf_counter_ns as clock

from concept.benchmarks.post53_credit import S, A, VERIFY, HELD, LEAVES
from concept.benchmarks.post53_generator_control import generate
from concept.benchmarks.post53_transitions import RULES, E, NAMES, env
from concept.quantitative.engine import eval_math_expr
from concept.tokens.constructive_reasoner import ConsolidatingLearner, Work, inverse

TRAIN = [(2,-2),(3,1),(8,2),(4,3),(10,-1)]
PTS = [(2,3),(-3,4),(5,-2),(1,6),(-4,-3),(7,1),(3,5),(-1,2)]
STEPS = [(op,i,side) for op,side in [('ADD',1),('SUB',1),('SUB',0),('MUL',1)] for i in range(2)]
PATHS = list(product(STEPS,repeat=2))


def build(path,x):
    for op,i,side in reversed(path):
        v = (S,A)[i]
        x = E(op,(x,v) if side else (v,x))
    return x


def vector(x,pts,lib,w,depth=64):
    return tuple(eval_math_expr(x,env(*p),lib,_on_op=w.operation,_max_depth=depth) for p in pts)


def extract(x):
    if x.op not in ('ADD','SUB','MUL'):
        return
    for i,v in enumerate(x.args):
        if v in (S,A):
            step = (x.op,int(v==A),i if x.op=='SUB' else 1)
            yield step,x.args[1-i]


def sources():
    start = clock()
    logs, counts, bank = {},Counter(),list(LEAVES)
    w = Work(1000,100000)
    for name,fn in RULES.items():
        root,_,log = generate('ordinary',TRAIN,(400,100000),[fn(*p) for p in TRAIN])
        logs[name] = log
        if not root:
            continue
        log['verified'] = vector(root,VERIFY,None,w)==tuple(fn(*p) for p in VERIFY)
        if not log['verified']:
            continue
        paths = set()
        for step,child in extract(root):
            for step2,hole in extract(child):
                for flip in (0,1):
                    paths.add(tuple((op,i^flip,side) for op,i,side in (step,step2)))
        counts.update(paths)
        log['paths'] = sorted(paths)
    # Acquire the three starting functions through ordinary synthesis.
    for i,j in ((0,0),(0,1),(1,1)):
        def y(p):
            return p[i]*p[j]
        root,_,log = generate('ordinary',PTS+[(0,0)],(400,100000),[y(p) for p in PTS+[(0,0)]])
        logs[f'base{i}{j}'] = log
        assert root and vector(root,VERIFY,None,w)==tuple(map(y,VERIFY))
        bank.append(root)
    return bank, sorted(counts,key=lambda p:(-counts[p],p)), dict(
        sources=logs,validation=w.spent(),ns=clock()-start)


def index(bank,lib):
    start = clock()
    w = Work(1000,1000000)
    table = {}
    for x in bank:
        table.setdefault(vector(x,PTS,lib,w),x)
    return table,dict(work=w.spent(),calls=w.calls,ns=clock()-start)


def search(table,lib,goal,order,limit=12,enumerate_all=False,switch=False,feedback=None,cap=48):
    start = clock()
    w = Work(cap,10000)
    remaining = list(order)
    history, cache = [],{}
    solution = None
    redirects = 0
    while remaining and len(history)<limit and w.evaluated<cap:
        path = remaining.pop(0)
        history.append(path)
        if enumerate_all:
            choices = table.values()
        else:
            req = goal
            for n,(op,i,side) in enumerate(path,1):
                key = path[:n]
                if key not in cache:
                    anchor = tuple(F(p[i]) for p in PTS)
                    w.inverse(len(PTS))
                    cache[key] = inverse(op,req,anchor,side,'number')[0]
                req = cache[key]
            if req not in table:
                if switch and len(history)>=2 and history[-2][0]==path[0]:
                    if feedback is None:
                        remaining.sort(key=lambda p:p[0]==path[0])
                    else:
                        remaining.sort(key=lambda p:(feedback[p],p[0]==path[0]))
                    redirects += 1
                continue
            choices = [table[req]]
        for x in choices:
            if w.evaluated==cap:
                break
            w.charge()
            candidate = build(path,x)
            if vector(candidate,PTS,lib,w)==goal:
                solution = candidate
                break
        if solution:
            break
    log = dict(ns=clock()-start,work=w.spent(),calls=w.calls,candidates=w.evaluated,
               branches=len(history),redirects=redirects,program=solution.pretty() if solution else None)
    if solution and not enumerate_all:
        log['path'] = path
        log['requirements'] = [list(map(str,cache[path[:n]])) for n in range(1,len(path)+1)]
        log['binding'] = x.pretty()
    return solution,log,history


def tournament(bank,learned):
    table,cost = index(bank,None)
    leaves,_ = index(LEAVES,None)
    misses = Counter()
    training = []
    # Disjoint calibration goals use a constant hole and outer multiplication.
    for path in PATHS:
        if path[0][0]!='MUL':
            continue
        goal = vector(build(path,LEAVES[-1]),PTS,None,Work(100,10000))
        answer,log,hist = search(table,None,goal,PATHS,64)
        misses.update(hist[:-1] if answer else hist)
        training.append(log)
    biased = sorted(PATHS,key=lambda p:misses[p])
    orders = dict(flat96=PATHS,adaptive=PATHS,flat=PATHS,index=PATHS,switch=PATHS,memory=biased,
                  mined=learned+[p for p in PATHS if p not in learned],full=PATHS,leaves=PATHS)
    rows = []
    for path,base in product(PATHS,bank[-3:]):
        target = build(path,base)
        goal,truth = [vector(target,pts,None,Work(100,10000)) for pts in (PTS,HELD)]
        row = dict(target=target.pretty(),matched=path[0][0]=='MUL',arms={})
        for name,order in orders.items():
            answer,log,_ = search(leaves if name=='leaves' else table,None,goal,order,
                64 if name in ('full','leaves') else 12,name.startswith('flat'),name in ('switch','adaptive'),
                misses if name=='adaptive' else None,96 if name=='flat96' else 48)
            log['correct'] = bool(answer and vector(answer,HELD,None,Work(100,10000))==truth)
            row['arms'][name] = log
        rows.append(row)
    return dict(index=cost,calibration=training,rows=rows)


def chain(seed,mode,learned,depth=64,programs=()):
    rng = Random(seed)
    learner = ConsolidatingLearner(incremental=True)
    bank = list(LEAVES)
    pts = PTS+VERIFY+HELD
    ys = [F(s*a) for s,a in pts]
    rows = []
    for gen in range(1,13):
        if gen>1:
            i = rng.randrange(2)
            ys = [y*p[i]+p[1-i] for y,p in zip(ys,pts)]
        start = clock()
        lib = learner.graph.lib
        table,cost = index(bank,lib)
        if gen==1 or mode=='one':
            order = [(s,) for s in STEPS]
        elif mode=='mined':
            order = learned+[p for p in PATHS if p not in learned]
        else:
            order = PATHS
        if mode=='induced' and gen>1:
            expr,log = execute(programs,table,lib,ys[:len(PTS)])
        else:
            expr,log,_ = search(table,lib,tuple(ys[:len(PTS)]),order,64 if mode=='full' else 12)
        rows.append(dict(gen=gen,index=cost,search=log,expression=expr.pretty() if expr else None))
        if not expr:
            break
        if gen>1 and bank[-1] not in expr.args and not any(bank[-1] in x.args for x in expr.args):
            rows[-1]['bypass'] = True
            break
        held = [(env(*p),y) for p,y in zip(VERIFY,ys[len(PTS):])]
        before_promote = clock()
        tid = learner.promote(f'g{gen}',expr,NAMES,held)
        if not tid:
            rows[-1]['rejected'] = True
            break
        bank.append(E('CALL',(tid,S,A)))
        before_save = clock()
        blob = learner.serialize()
        before_restore = clock()
        learner = ConsolidatingLearner.restore(blob,incremental=True)
        before_check = clock()
        w = Work(1000,100000)
        outputs = vector(bank[-1],HELD,learner.graph.lib,w,depth)
        correct = outputs==tuple(ys[-len(HELD):])
        if not correct:
            rows[-1]['error'] = str(outputs[0])
        rows[-1].update(token=tid,correct=correct,bytes=len(blob.encode()),calls=w.calls,
                        primitives=w.spent(),ns=clock()-start)
        rows[-1].update(promote_ns=before_save-before_promote, save_ns=before_restore-before_save,
                        restore_ns=before_check-before_restore, check_ns=start+rows[-1]['ns']-before_check)
        if not correct:
            break
    return rows


def discover_operator(bank):
    """Follow-up. Induce a goal-to-hole program without calling inverse or PATHS."""
    start = clock()
    w = Work(10000,1000000)
    programs = []
    logs = []
    for name,fn in RULES.items():
        root,_,_ = generate('ordinary',TRAIN,(400,100000),[fn(*p) for p in TRAIN])
        if not root or vector(root,VERIFY,None,w)!=tuple(fn(*p) for p in VERIFY):
            continue
        for _,child in extract(root):
            for _,hole in extract(child):
                if hole in LEAVES:
                    continue
                # Learn with goal and both inputs as free operands. No path labels.
                def examples(pts):
                    return [({'g':F(fn(*p)),**env(*p)},y)
                            for p,y in zip(pts,vector(hole,pts,None,w))]
                train = examples(TRAIN)
                check = examples([p for p in VERIFY if all(p)])
                g = E('VAR',('g',))
                ops = ('ADD','SUB','MUL','DIV')
                count = 0
                found = None
                for v,u,op,op2,left,right in product((S,A),(S,A),ops,ops,(0,1),(0,1)):
                    middle = E(op,(g,v) if left else (v,g))
                    cand = E(op2,(middle,u) if right else (u,middle))
                    count += 1
                    w.charge()
                    if all(eval_math_expr(cand,e,None,_on_op=w.operation)==y for e,y in train+check):
                        found = cand
                        break
                logs.append(dict(source=name,hole=hole.pretty(),attempts=count,
                                 program=found.pretty() if found else None))
                if found:
                    programs.append((found,root,hole))
    duration = clock()-start
    table,_ = index(bank,None)
    trials = []
    for path,base in product(PATHS,bank[-3:]):
        target = build(path,base)
        goal = vector(target,PTS,None,Work(100,10000))
        result,stats = execute(programs,table,None,goal,swap=False)
        verified = result is not None and vector(result,HELD,None,Work(100,10000))==vector(
            target,HELD,None,Work(100,10000))
        trials.append(dict(target=target.pretty(),program=result.pretty() if result else None,
                           correct=verified,**stats))
    return dict(logs=logs,work=w.spent(),ns=duration,trials=trials),programs


def execute(programs,table,lib,goal,swap=True):
    def plug(node,hole,x):
        if node==hole:
            return x
        if node.op in ('VAR','CONST'):
            return node
        return E(node.op,tuple(plug(t,hole,x) for t in node.args))
    def rename(x):
        if x in (S,A):
            return A if x==S else S
        if x.op=='VAR' or x.op=='CONST':
            return x
        return E(x.op,tuple(map(rename,x.args)))
    start = clock()
    m = Work(48,10000)
    log = dict(attempts=[])
    result = None
    for program,root,hole in programs:
        for flip in range(1+int(swap)):
            cand = rename(program) if flip else program
            req = tuple(eval_math_expr(cand,dict(env(*p),g=y),None,_on_op=m.operation)
                        for p,y in zip(PTS,goal))
            log['attempts'].append(dict(rule=cand.pretty(),required=list(map(str,req))))
            if all(isinstance(v,F) for v in req) and req in table:
                m.charge()
                proposed = plug(rename(root) if flip else root,rename(hole) if flip else hole,table[req])
                if vector(proposed,PTS,lib,m)==tuple(goal):
                    result = proposed
                    break
        if result:
            break
    log.update(ns=clock()-start,work=m.spent(),candidates=m.evaluated,calls=m.calls)
    return result,log


def run():
    bank,paths,log = sources()
    synthesis,programs = discover_operator(bank)
    return dict(acquisition=log,learned=paths,tournament=tournament(bank,paths),
                default_depth={seed:chain(seed,'mined',paths,10) for seed in (71,72,73)},
                synthesis=synthesis,
                chains={f'{seed}/{mode}':chain(seed,mode,paths,programs=programs)
                        for seed in (71,72,73) for mode in ('one','generic','mined','full','induced')})


if __name__=='__main__':
    print(json.dumps(run(),indent=1))
