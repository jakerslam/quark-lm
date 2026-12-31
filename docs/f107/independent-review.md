# Independent methods review

A separate reviewer in the same workspace checked the Foundations 107 prototype against the Cycle 106 baseline `63b009e`. The follow-up controls below are exploratory. They were designed after seeing the implementation and are separate from the registered arms. External replication remains open.

## Findings

I obtained **200/200 status and optimum matches** on seeds 11700–11739 using a separate reduction over raw objects, tracks and weights. In these graphs no edge returns to the start, and any required balance must precede departure. Turning before selection or release can be moved after those actions at the same cost. I therefore enumerated eligible objects and tested counterbalance feasibility outside a small room–orientation shortest-path search, explicitly scanning feasible departure minutes. This uses extra knowledge of the fixture topology and serves as a correctness check only.

The existing `oracle.py` bypasses action construction and the expression library. Its waiting rule agrees with earliest departure under static geometry and unrestricted idle time. The conventional time-layer control consumes the generated action table and cannot detect errors in its construction. These references share the supplied physical assumptions. Reconnect appeared in development, so the main panel holds out instances rather than the topology itself. Cases sharing a seed across families reuse object and weight draws.

- **Relationship content.** Rotating only traction arguments between object identities preserved the graph, row counts and per-track traction-value multisets. Twelve solves disappeared, ten appeared and one optimum changed. Of the resulting 60 witnesses, 23 failed original-world replay. The identity association matters even when the same computational predicates remain available.
- **Representation.** The tournament's flat flag skips a type check that already succeeds for all ordinary rows. I replaced the expression hierarchy with a finite per-instance truth table evaluated by independent scalar formulas. All 200 results, including the witnesses, were identical. This supports the contribution of supplied constraints. It leaves an advantage for hierarchical representation unestablished. I did not measure table preparation or claim efficiency parity.
- **Uncertainty.** A reachable unresolved release guard suffices for abstention. Of 26 unknowns, eight became solvable with the sensor explicitly true. The other 18 remained impossible even with permission. All 40 known-false controls matched the independent answer. Unknown is a conservative investigative status.
- **Earlier exploratory run.** On seeds 10700–10739 the same checks matched all 200 baseline and flat results. The permutation lost 14 solves, gained ten and changed two optimum times. Of 59 witnesses, 19 failed replay. Twelve of 22 unknowns were rescued. The later panel uses a separate seed range.

## Scope and corrections

The initial version delegated comparison of products up to 64 to records accepting inputs only through 32. Exhaustive calls raised exceptions for 1,495 of 4,096 equilibrium tuples and 104 of 512 traction tuples. The corrected pack uses the shared comparison kernels. I verified all 64 moments, 4,096 equalities and 512 traction comparisons. This does not establish totality of the inherited temporal record on arbitrary inputs. Its internal sum must fit the comparator's range. The generator respects that restriction.

Physical validity assumes opposing vertical forces on a rigid massless lever, with perpendicular arms in dm, loads in N and moment in N·dm. Equality releases an ideal interlock. A level slide requires a controllable force capacity at least equal to kinetic resistance. Equality suffices for steady sliding. Static breakaway, acceleration, swept turning clearance and power consumption are outside this model. Dimensions are checked only in the chosen orientation at each aperture. Rotation is permitted at every node.

Deleting balance actions removes the sole producer of release. Resetting destinations destroys reachability. Both are strong necessity checks. Removing `temporal.window` leaves the planner's latest-finish constraint intact. Removing that prefilter alone cannot establish a lack of temporal reasoning. Grounding still enumerates supplied configurations and calls named predicates. The evidence supports construction of plans through shared search, with no autonomous acquisition or semantic retrieval claim.

## Reproduce the independent controls

Run this Python block in `docs/f107` with assertions enabled. Replace the range with 10700–10739 inclusive for the earlier panel.

```python
from collections import Counter
from dataclasses import replace
from heapq import heappop, heappush
from worlds import fixture, configuration
from run import evaluate
from mechanics import model
from oracle import solve

def direct(w, family):
    # With no inbound edges to the release station, all mandatory
    # balancing precedes departure. Waiting at a gate is free.
    assert all(v != 0 for u,v,*_ in w.tracks)
    uncertain = False
    best = w.deadline + 1
    for a,b,n,mu,kind in w.objects:
        if kind != 1 or n > 6: continue
        start = 1
        if family == 'balance' or w.interlock:
            if not any(x*y == n+n for x,y in w.weights): continue
            start += 2
            if w.inspection is None:
                uncertain |= start <= w.deadline
            if not w.inspection: continue
        if family == 'balance':
            best = min(best,start)
            continue
        queue,seen = [(start,0,0)], set()
        while queue:
            t,u,axis = heappop(queue)
            if t >= best or (u,axis) in seen: continue
            seen.add((u,axis))
            if u == w.end:
                best = t
                break
            heappush(queue,(t+1,u,1-axis))
            for src,v,x,y,force,dt,opened,closed in w.tracks:
                if src != u or n*(mu/4) > force/4: continue
                if a > (y if axis else x) or b > (x if axis else y): continue
                # Enumerate admissible starting minutes.
                for j in range(t,closed-dt+1):
                    if j >= opened:
                        heappush(queue,(j+dt,v,axis))
                        break
    if best <= w.deadline: return 'solved',best
    return ('unknown' if uncertain else 'impossible'),None

class Flat:
    def __init__(self, rows):
        self.table={}
        for row in rows:
            for name,args in row.guards:
                self.table[name,args] = {
                    'mechanics.equilibrium':lambda f,l,w,d:f*l==w*d,
                    'objects.admissible':lambda c,k,n,b:c==k and n<=b,
                    'mechanics.traction':lambda w,p,q:w*p<=q,
                    'spatial.rectangle':lambda a,b,r,x,y:(a<=y and b<=x) if r else (a<=x and b<=y),
                    'temporal.window':lambda t,d,z:t+d<=z}[name](*args)
    def call(self, name, *args):return self.table[name,args]

lib = model()
counts = Counter()
for seed in range(11700,11740):
    for f in ('balance','route','coupled','reconnect','unknown'):
        w=fixture(seed,f)
        config=configuration(w,f)
        actual=evaluate(config,lib,'full')[0]
        assert actual[:2] == direct(w,f)
        assert actual == evaluate(config,Flat(config[0]),'full')[0]
        counts[f,actual[0]] += 1
        if f=='unknown':
            failed=replace(w,inspection=False)
            assert evaluate(configuration(failed,f),lib,'full')[0][:2] == direct(failed,f)
        if actual[0]=='unknown':
            counts['unknown rescued by release'] += direct(replace(w,inspection=True),f)[0]=='solved'
        # Rotate ONLY traction arguments among different object IDs at
        # each track. Preserve force, all rows, and the guard-value multiset.
        rows=[]
        for r in config[0]:
            if r.kind=='slide':
                i=int(r.identity.split('/')[2])
                n,mu=w.objects[(i+1)%len(w.objects)][2:4]
                guards=tuple((k,(n,mu,args[2])) if k=='mechanics.traction' else (k,args)
                             for k,args in r.guards)
                r=replace(r,guards=guards)
            rows.append(r)
        changed=evaluate((rows,*config[1:]),lib,'full')[0]
        if changed[0]=='solved':
            counts['scrambled plans'] += 1
            try:assert solve(w,f,changed[2]) == changed[1]
            except (AssertionError, KeyError):counts['physically invalid'] += 1
        if changed[:2] != actual[:2]:counts['changed',actual[0],changed[0]] += 1
print(counts)
```
