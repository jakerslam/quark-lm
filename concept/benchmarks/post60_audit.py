"""Black-box checks on Cycle 60. No changes to the original acceptance benchmark."""
import json
from fractions import Fraction as F
from random import Random
from unittest.mock import patch

from concept.benchmarks import autoresearch_cycle60 as c
from concept.quantitative.engine import eval_math_expr
from concept.tokens.anti_unify import ExprNode as E
from concept.tokens.constructive_reasoner import ConsolidatingLearner as Learner, Constructor
from concept.tokens.procedures import extract_procedure_from_verified
from concept.tokens.relations import (DependencyLedger as Ledger, RelationalPropertyStore as Store,
                                      eval_rel_expr, subst_rel)
from concept.tokens.unified_scheduler import UnifiedScheduler

B = E('REL', ('B',))
SHARED = E('COMP', (B, E('CONV', (B,))))
X = E('VAR', ('x',))


def lifecycle():
    baseline = c.run_end_to_end_lifecycle()
    calls = []
    select = Store.select_for_derived

    def observe(store, expr, pos, neg, **kwargs):
        before = store.to_dict()
        result = select(store, expr, pos, neg, **kwargs)
        direct = select(store, B, pos, neg, **kwargs)
        calls.append(dict(roles=expr.pretty(), pool=len(store.properties),
                          unique=[len({frozenset(es) for _,es in group}) for group in (pos,neg)],
                          unchanged=before==store.to_dict(), raw_matches=len(direct[0]),
                          matches=len(result[0]), exams=result[1]))
        return result

    with patch.object(Learner,'solve',side_effect=AssertionError) as a, \
         patch.object(Constructor,'solve',side_effect=AssertionError) as b, \
         patch.object(UnifiedScheduler,'solve',side_effect=AssertionError) as d, \
         patch.object(Store,'select_for_derived',observe):
        disabled = c.run_end_to_end_lifecycle()
    # Replace the purported derived transfer with an untransformed relation.
    with patch.object(Store,'select_for_derived',
                      lambda st,expr,*args,**kw: select(st,B,*args,**kw)):
        raw = c.run_end_to_end_lifecycle()
    # Deliberately broken selector ignores every graph. Does acceptance catch it?
    with patch.object(Store,'select_for_derived',
                      lambda st,*args,**kw: (list(st.properties.values()),0)):
        bypass = c.run_end_to_end_lifecycle()
    for report in (baseline,disabled):
        report.pop('stage_c_v32_bytes')  # Includes non-deterministic timing metadata.
    return dict(disabled_pass=disabled['all_stages_passed'],baseline=baseline['all_stages_passed'],same_report=disabled==baseline,
                calls=[a.call_count,b.call_count,d.call_count], selections=calls,
                raw_only_pass=raw['all_stages_passed'],
                bypass_pass=bypass['all_stages_passed'],
                bypass_exams=[bypass['stage_b_exams'],bypass['stage_e_exams']])


def ordinary():
    l = Learner(incremental=True)
    l.rel_store, l.dep_ledger = Store(), Ledger()
    train = [({'x':F(i)},F(i*i)) for i in range(2,6)]
    square = l.solve(train,('x',))[0]
    tid = l.promote('square',square,('x',),[({'x':F(7)},F(49))])
    logic = l.solve([({'b':v},not v) for v in (True,False)],('b',),'logic')[0]
    bid = l.promote('flip',logic,('b',),[({'b':False},True)],'logic')
    assert tid and bid
    replay = Learner.restore(l.serialize())
    result = dict(ordinary=[square.pretty(),logic.pretty()],ledger=len(replay.dep_ledger.items),
                  stored=len(replay.rel_store.properties))
    replay.dep_ledger.revise_on_contradiction(tid)
    restored = Learner.restore(replay.serialize())
    result.update(status=restored.dep_ledger.items[tid],
                  executable=str(eval_math_expr(E('CALL',(tid,F(8))),{},restored.graph.lib)))
    proc = extract_procedure_from_verified(square,proc_id='inverse')
    for name,x in [('arithmetic',square),('logic',logic),('procedure',proc.transform_expr),
                   ('abstraction',E('CALL',(tid,F(8))))]:
        try:
            eval_rel_expr(x,{},set())
        except ValueError as e:
            result[name] = str(e)
        else:
            result[name] = 'accepted'
    return result


def evidence():
    rng = Random(60)
    pos = [c._random_transitive_graph(rng,6) for _ in range(8)]
    neg = [c._random_non_transitive_graph(rng,6) for _ in range(8)]
    st = Store()
    p, = st.synthesize_and_add(pos,neg,episode_id='a')[0]
    result = dict(empty_positive=len(Store().synthesize_and_add([],neg)[0]),
                  empty_selection=len(st.select_for_derived(B,[],neg)[0]))
    st.synthesize_and_add(pos,neg,episode_id='a')
    result['same_id_support'] = p.support_graphs
    st.synthesize_and_add(pos,neg,episode_id='b')
    result['renamed_support'] = p.support_graphs
    result['same_id_refutation'] = st.record_counterexample(p.prop_id,episode_id='a')
    l = Ledger()
    l.register(p.prop_id)
    st.record_counterexample(p.prop_id,episode_id='new')
    result.update(store=p.status,ledger=l.items[p.prop_id])
    rng = Random(1188)
    # Measure whether the supplied negative generator actually violates the derived property.
    derived = subst_rel(p.expr,'R',SHARED)
    result['derived_holds_on_200_raw_negatives'] = sum(
        eval_rel_expr(derived,{'B':es},ns)
        for ns,es in (c._random_non_transitive_graph(rng,7) for _ in range(200)))
    return result


def separating_control():
    """Test the selector with both classes nontransitive on raw B."""
    rng = Random(60)
    st = Store()
    st.synthesize_and_add([c._random_transitive_graph(rng,6) for _ in range(8)],
                          [c._random_non_transitive_graph(rng,6) for _ in range(8)])
    # Every loop-free directed graph on four vertices, no duplicate graphs.
    nodes = set('0123')
    pairs = sorted((i,j) for i in nodes for j in nodes if i!=j)
    def trans(es):
        return all((i,k) in es for i,j in es for h,k in es if j==h)
    pos, neg = [], []
    for mask in range(1<<len(pairs)):
        edges = {edge for i,edge in enumerate(pairs) if mask & (1<<i)}
        if trans(edges):
            continue
        overlap = {(i,j) for i,k in edges for j,h in edges if k==h}
        (pos if trans(overlap) else neg).append((nodes,edges))
    return dict(positive=len(pos), negative=len(neg),
                raw=len(st.select_for_derived(B,pos,neg)[0]),
                supplied=len(st.select_for_derived(SHARED,pos,neg)[0]))


def revision():
    chain = Ledger()
    for i in range(100,0,-1):
        chain.record_logical_support([str(i)],str(i-1))
    deep = Ledger.from_dict(chain.to_dict()).revise_on_contradiction('100')
    r = Ledger()
    for parents,child in [(['root'],'z'),(['root'],'a'),(['z'],'a'),(['root'],'b'),
                          (['c'],'b'),(['b'],'c'),(['root'],'d'),(['other','ok'],'d'),
                          (['root'],'e'),(['root'],'f'),(['z'],'g')]:
        r.record_logical_support(parents,child)
    r.record_discovery('root','g')
    r.add_independent_evidence('e','test')
    r.record_logical_support([], 'f')
    first = r.revise_on_contradiction('root')
    before = dict(r.items)
    r.revise_on_contradiction('other')
    after = r.items['d']
    r.add_independent_evidence('d','fresh')
    return dict(deep=len(deep['invalidated']),first=first,states=before,
                after_alt_loss=after,after_new_support=r.items['d'])


if __name__=='__main__':
    print(json.dumps({f.__name__:f() for f in (lifecycle,ordinary,evidence,separating_control,revision)},indent=2))
