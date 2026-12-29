"""Production-only Cycle 76 stream. Run from repo root, PYTHONHASHSEED=0 PYTHONPATH=."""
import itertools as it
import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

from concept.benchmarks import autoresearch_cycle76 as b
from concept.tokens import relations as r

E = r.E
R = E("REL", ("R",))
words = dict(sym="-", dense="++", rc_r="-+", r_rc="+-", r3="+++",
             x="--", y="-++", z="++-", u="--+", v="+--", w="---")


SEED = int(os.getenv("STREAM", "760"))
FRESH = SEED >= 770
if FRESH:
    words.update(zip("xyzuvw", ("--", "-++-", "+--+", "---+", "+---", "----")))


def base():
    l = b._make_base_learner()
    for name in "xyzuvw":
        term = None
        for sign in reversed(words[name]):
            a = R if sign == "+" else E("CONV", (R,))
            term = a if term is None else E("COMP", (a, term))
        r._promote_rel_token(l, E("SUBSET", (R, term)), "R", 2)
    return l


def graphs(n, count, seed):
    rng = random.Random(seed)
    edges = list(it.product(range(n), repeat=2))
    seen = set()
    while len(seen) < count:
        p = rng.uniform(.1, .9)
        es = frozenset(e for e in edges if rng.random() < p)
        if es not in seen:
            seen.add(es)
            yield set(range(n)), set(es)


def holds(name, es):
    if name == "hard":
        return len(es) % 2 == 0 and holds("sym", es) and holds("dense", es)
    if name == "union":
        return holds("sym", es) or holds("dense", es)
    for x, y in es:
        reach = {x}
        for sign in words[name]:
            if sign == "+":
                reach = {v for u, v in es if u in reach}
            else:
                reach = {u for u, v in es if v in reach}
        if y not in reach:
            return False
    return True


def label(target, es):
    return all(holds(name, es) for name in target)


def training():
    return b._all_3node_graphs() + list(graphs(4, 128, SEED if FRESH else 76))


def schedule(seed):
    train = training()
    masks = {a: sum(1 << i for i, (_, es) in enumerate(train) if holds(a, es))
             for a in words}
    seen = set(masks.values())
    rng = random.Random(seed)
    classes = {}
    for k in (2, 3):
        classes[k] = []
        for t in it.combinations(words, k):
            m = masks[t[0]] & masks[t[1]] & masks[t[-1]]
            if m not in seen:
                classes[k].append(t)
                seen.add(m)
        rng.shuffle(classes[k])
    print('distinct pairs/triples', [len(v) for v in classes.values()], file=sys.stderr)
    out = []
    for i in range(4):
        fresh = [classes[k].pop() for k in (2, 2, 2, 3)]
        out += [('new', t) for t in fresh]
        out += [('repeat', fresh[0]), ('base', ('dense',)),
                ('repeat', out[0][1]), ('miss', ('union',))]
        if FRESH:
            out.append(("hard", ("hard",)))
    return out


def ms():
    return time.process_time_ns()/1e6


def step(raw, arm, req, target, audit, initial):
    tic = ms()
    l = b.ConsolidatingLearner.restore(raw)
    restore = ms()-tic
    ledger = l.dep_ledger
    old = list(ledger.proof_certs)
    if arm == 'base_only':
        ledger.proof_certs = [c for c in old if c['premise_id'] in initial]
    opts = dict(req, promote=arm != 'static')
    if arm in ('full', 'no_prune'):
        opts['discover_after_promote'] = True
    if arm == "unfiltered":
        opts["pos_prefilter"] = False
    if arm == 'no_prune':
        opts['use_implication_pruning'] = False
    discovery = r.discover_semantic_prerequisites
    disc = 0

    def timed(*a, **kw):
        nonlocal disc
        start = ms()
        result = discovery(*a, **kw)
        disc += ms()-start
        return result

    with patch.object(r, 'discover_semantic_prerequisites', timed):
        start = ms()
        res = l.resolve(opts)
        elapsed = ms()-start
    start = ms()
    state = l.serialize()
    save = ms()-start
    d = res.get('discovery', {})
    tid = res['promoted_token_id']
    expr = res['combined_expr']
    errors = None
    if expr:
        if tid:
            ex = l.graph.lib.tokens[tid].template
            assert l.graph.lib.authorized(tid)
        else:
            by_name = {r.canon_rel_expr(t.template).pretty(): t.template
                       for t in l.graph.lib.tokens.values()}
            clauses = [by_name[k] for k in res['conjunction']]
            ex = None
        errors = sum((r.eval_rel_expr(ex, {'R': es}, ns) if ex else
                      all(r.eval_rel_expr(a, {'R': es}, ns) for a in clauses)) != label(target, es)
                     for ns, es in audit)
    used = []
    for p, g in res['used_implications']:
        ids = [c['premise_id'] for c in old if r.decode(c['goal']).pretty() == g and
               r.canon_rel_expr(l.graph.lib.tokens[c['premise_id']].template).pretty() == p]
        assert ids
        used.append([ids, g])
    new = [[c['premise_id'], r.decode(c['goal']).pretty()] for c in ledger.proof_certs[len(old):]]
    return state, dict(skips=d.get("skipped_known_failed",0), failed=len(getattr(ledger,"failed_proofs",[])),
                       atoms=res.get("atoms_available"), eliminated=res.get("atoms_eliminated_by_pos"),
                       cpu=elapsed+restore+save, resolve=elapsed, restore=restore, save=save,
                       discovery=disc, bytes=len(state.encode()), created=new, used=used,
                       calls=d.get('internal_prover_calls', 0), proofs=len(ledger.proof_certs),
                       tokens=len(l.graph.lib.tokens), exams=res['candidate_exams'],
                       pruned=res['pruned_by_implication'], errors=errors, expr=expr,
                       promotion=res['promotion_status'], tid=tid, clauses=res['conjunction'])


def worker():
    states, target, index = json.load(sys.stdin)
    initial = set(base().graph.lib.tokens)
    train = training()
    req = dict(synthesize_conjunction=True, max_proof_attempts=16, max_internal_prover_calls=16,
               pos_graphs=[], neg_graphs=[])
    for ns, es in train:
        req['pos_graphs' if label(target, es) else 'neg_graphs'].append((ns, es))
    audit = list(graphs(5, 512, SEED+10000 if FRESH else 7601))
    rows = {}
    arms = list(states)
    random.Random(index).shuffle(arms)
    prior = states['full']
    for arm in arms:
        states[arm], rows[arm] = step(states[arm], arm, req, target, audit, initial)
    _, ablation = step(prior, 'base_only', req, target, audit, initial)
    full = rows['full']
    for row in [ablation, rows.get('no_prune',full), rows['default'], rows.get('unfiltered',full)]:
        assert row['expr'] == full['expr']
    assert rows.get('no_prune', full)['proofs'] == full['proofs']
    assert rows['default']['exams'] == full['exams']+full['pruned']
    full['learned_savings'] = ablation['exams'] - full['exams']
    print(json.dumps([states, rows]))


def stream(seed):
    l = base()
    os.environ['STREAM'] = str(seed)
    arms = ['default','full'] if os.getenv('OLD') else ['default','static','full','no_prune','unfiltered']
    states = dict.fromkeys(arms, l.serialize())
    history = []
    for i, (kind, target) in enumerate(schedule(seed)):
        result = subprocess.check_output([sys.executable, __file__, 'step'],
                                         input=json.dumps([states, target, i]), text=True)
        states, rows = json.loads(result)
        history.append(dict(kind=kind, target=target, **rows))
        print(seed, i, kind, rows['full']['proofs'], rows['full']['errors'],
              round(rows['full']['cpu']), flush=True)
        Path(('old' if os.getenv('OLD') else 'stream')+f'{seed}.json').write_text(json.dumps(history, indent=1)+'\n')
    for raw in states.values():
        b.ConsolidatingLearner.restore(raw)


if __name__ == '__main__':
    if sys.argv[1] == 'step':
        worker()
    else:
        assert SEED == int(sys.argv[1])
        stream(SEED)
