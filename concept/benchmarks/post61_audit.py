"""Run the same interventions in the parent and the stage-five subprocess."""
import inspect
import json
import subprocess
from fractions import Fraction as F
from unittest.mock import patch

from concept.benchmarks import autoresearch_cycle61 as suite
from concept.tokens import relations as rel
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import ConsolidatingLearner as Learner, Constructor
from concept.tokens.unified_scheduler import UnifiedScheduler
from concept.quantitative.engine import eval_math_expr


def mutation(mode):
    # The selection loop is inline in Cycle 61. Edit an in-memory copy only.
    source = inspect.getsource(rel.resolve_requirement)
    if mode == 'raw':
        source = source.replace('req.get("target_rel_expr")','None')
    if mode == 'blind':
        start = source.index('        for tok in ordered:')
        stop = source.index('        if matched:',start)
        source = source[:start]+'        matched = list(ordered)\n'+source[stop:]
    scope = vars(rel).copy()
    exec(source,scope)
    return scope['resolve_requirement']


def sabotage(mode):
    original = subprocess.run
    def child(args,**kwargs):
        assert args[1]=='-c'
        setup = ("from concept.benchmarks.post61_audit import rel, mutation\n"
                 f"rel.resolve_requirement = mutation({mode!r})\n")
        return original([*args[:2],setup+args[2]],**kwargs)
    class Blocked(Exception):
        pass
    def stop(*args,**kwargs):
        raise Blocked
    with patch.object(rel,'resolve_requirement',mutation(mode)),patch.object(subprocess,'run',child):
        try:
            if mode=='disabled':
                with patch.object(Learner,'solve',stop),patch.object(Constructor,'solve',stop), \
                     patch.object(UnifiedScheduler,'solve',stop):
                    suite.run_autonomous_lifecycle_stages_1_to_8()
                raise AssertionError("Search unexpectedly bypassed")
            r = suite.run_autonomous_lifecycle_stages_1_to_8()
            return dict(passed=r['all_stages_passed'],stage3=r['stage3_recursive_reuse']['status'],
                        stage5=r['stage5_subprocess_restore_and_transfer']['resolve_status'],
                        exams=r['stage3_recursive_reuse']['exams'])
        except Blocked:
            return dict(passed=False,blocked='arithmetic solve')


def probes():
    l = Learner(incremental=True)
    req = dict(demos=[({'x':F(i)},F(i*i)) for i in (2,3,5)],names=('x',),
               held=[({'x':F(6)},F(36))])
    tid = l.resolve(req)['token_id']
    l.dep_ledger.revise_on_contradiction(tid)
    l = Learner.restore(l.serialize())
    val = eval_math_expr(E('CALL',(tid,F(8))),{},l.graph.lib)
    wrong = l.resolve(dict(req,held=[({'x':F(7)},F(-1))]))
    promoted = l.resolve(dict(req,identity='again'))
    out = dict(square=tid, ledger=l.dep_ledger.items[tid],token=l.graph.lib.tokens[tid].epistemic_status,
               value=str(val),failed_verification=wrong,replay=promoted,
               execution_edges=l.dep_ledger.to_dict()['execution_edges'])
    l = Learner(incremental=True)
    ns = set('abc')
    pos = (ns,{('a','b'),('b','c'),('a','c')})
    neg = (ns,{('a','b'),('b','c')})
    r = dict(pos_graphs=[pos],neg_graphs=[neg],episode_id='one')
    with patch.object(Learner,'solve',side_effect=AssertionError), \
         patch.object(Constructor,'solve',side_effect=AssertionError), \
         patch.object(UnifiedScheduler,'solve',side_effect=AssertionError):
        token = l.resolve(r)['token_id']
        out['empty'] = l.resolve(dict(r,pos_graphs=[]))['status']
        out['repeat'] = l.resolve(r)['status']
        out['support'] = l.graph.lib.tokens[token].validation_count
        out['conflicting_labels'] = l.resolve(dict(r,neg_graphs=[pos,neg]))['status']
        out['counterexample'] = l.resolve(dict(counterexample_graphs=[neg],episode_id='one'))['status']
        l = Learner.restore(l.serialize())
        out['refuted_replay'] = l.resolve(r)
        out['same_refuted_id'] = out['refuted_replay'].get('token_id')==token
        out['rel_status'] = l.graph.lib.tokens[token].epistemic_status
    from concept.benchmarks.relational_controls import transfer
    from random import Random
    learner = Learner(incremental=True)
    learner.resolve(r)
    positive, negative = transfer(Random(801),7,10)
    request = dict(pos_graphs=positive,neg_graphs=negative,input_rel_name='B')
    out['omitted_expression'] = [Learner.restore(learner.serialize()).resolve(
        dict(request,max_depth=depth))['status'] for depth in (1,2,3)]
    return out


def grounding():
    ledger = rel.DependencyLedger()
    for i in range(100,0,-1):
        ledger.record_logical_support([str(i)],str(i-1))
    ledger = rel.DependencyLedger.from_dict(ledger.to_dict())
    deep = ledger.revise_on_contradiction('100')
    recovered = ledger.revalidate('100')
    r = rel.DependencyLedger()
    for parents,child in [(['root'],'z'),(['root'],'a'),(['z'],'a'),(['root'],'b'),
                          (['c'],'b'),(['b'],'c'),(['root'],'d'),(['other','ok'],'d'),
                          (['root'],'e'),(['root'],'f'),(['z'],'g')]:
        r.record_logical_support(parents,child)
    r.record_discovery('root','g')
    r.add_independent_evidence('e','test')
    r.record_logical_support([], 'f')
    first = r.revise_on_contradiction('root')
    r.revise_on_contradiction('other')
    r.add_independent_evidence('d','fresh')
    before = r.items['d']
    r.revalidate()
    return dict(chain=len(deep['invalidated']),restored=len(recovered['revalidated']),
                first=first,before_revalidate=before,after_revalidate=r.items['d'],
                builtin=suite.run_deep_dependency_and_grounding_audit())


if __name__=='__main__':
    print(json.dumps(dict(sabotage={m:sabotage(m) for m in ('normal','disabled','raw','blind')},
                          tokens=probes(),grounding=grounding()),indent=2))
