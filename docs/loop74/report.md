# Can one learned relationship guide the next acquisition?

Astra experiment on Quark Concept at e691c1fc742cff9b462445c98c5ae6e46842dc1b (Cycle 74). Research harness only.

**A three-transition loop works with external coordination. The contribution unique to semantic proof is zero on this test.** Removing a useful certificate while retaining the learned expression breaks the guided policy under a small budget. Simple substitution on that same expression recovers every gain without a certificate. This leaves autonomous semantic improvement unestablished.

## Why replace the original three transitions?

[Gate 3](../../concept/benchmarks/autoresearch_cycle74.py#L294) reuses a fixed starting library. Its three targets also have exactly the same extension. If a right ideal has an edge, its source reaches every node. Symmetry supplies every source, so the relation is universal. The dual argument handles left ideals. Left and right closure together also fill every pair from one edge. All three accept the empty relation. The script checks all 512 three-node graphs, finding the same two positives each time.

## Minimal test

Use five edge labels and one reference relation X. Write H(ce) for X ⊆ c ∘ e ∘ X. Every X edge must have a witness path with that sequence of labels. The learner sees labeled graphs. The grammar contains ten initial pairs of different single-letter obligations. Later tasks allow **every** word of length two through four paired with **every** single letter (3,875 candidates). A pair of obligations shares a left side, so it fits in one existing SUBSET expression with an INTER on the right.

The first recovered sequence illustrates the mechanism.

| Learned from labels | New consequence used next | Next learned pair |
|---|---|---|
| H(c) and H(e) | H(ce) | H(ce) and H(b) |
| H(ce) and H(b) | H(ceb) | H(ceb) and H(a) |
| H(ceb) and H(a) | H(ceba) | H(ceba) and H(d) |

Each consequence follows by expanding the final X in one obligation using the other. For example, X ⊆ c ∘ X ⊆ c ∘ e ∘ X. Every transition has concrete graphs on which each individual parent holds and the consequence fails. Other graphs satisfy the consequence while failing the pair. The new letter supplies an independent constraint, so proof alone cannot supply the next answer. All four learned predicates within each curriculum differ in both directions on observed graphs.

The teacher samples eight alphabet permutations and covers all eight combinations of prefix and suffix choices. This is **one constructed family**, with repeated structure and shared graphs. It deliberately favors transfer. The learner gets no target word, length, orientation or next letter. For each task it receives 512 training labels on four-node graphs. An independent reachability evaluator generates labels. Concept evaluates candidates. An offline exhaustive check requires a unique fit. A separate online replay starts each arm empty, takes the first training match and checks it on 256 disjoint six-node graphs. Test labels never rank candidates. Every accepted expression passes all 256 checks. The finite observations identify expressions within this grammar only.

## Where the loop lives

* The harness performs induction, registers the learned AST as an in-memory cognitive token, proposes all in-bounds ordered substitutions including self-substitutions, and moves candidates with a certified first clause to the front in stable order. It never restricts the available candidate set. Earlier certificates stay in memory. Only the newest premise guides each step.
* Concept supplies expression evaluation, canonicalization, substitution, native proof search, the independent checker, ledger and authorized implication extraction. If native search fails, the harness constructs a proof by projecting both clauses and lifting inclusion through composition. Every proof must pass the same checker and ledger. Truncating each proof must fail.
* In the native-search arm, the harness still proposes goals and ranks results. The stock prover establishes the needed implication in the first transition only. Its composition search [skips right sides larger than six AST nodes](../../concept/tokens/relations.py#L225). A three-letter path ending in X already has seven. This is a search limit. The checker accepts longer derivations.
* Stock [guided synthesis](../../concept/tokens/relations.py#L1640) filters for unary tokens, prunes redundant conjunctions and returns printed clauses. It does not run this feedback policy. The experiment uses six relation bindings. All eight round trips through [restore](../../concept/tokens/constructive_reasoner.py#L622) fail at single-role unpacking. The harness uses local token IDs and makes no claim about persistent identities. No production code changed.

## Causal controls

Each local intervention starts from the same successfully learned premise. It removes certificates from the live ledger for retrieval, leaves the authorized token in place, then restores the exact list. Given a unique match, its rank is exactly the number of candidate examinations until acquisition. The key and decoy deletions use hindsight only for diagnosis. The cutoff of 20 is the maximum four proposed words times five possible extra letters. It was chosen for this mechanism and is favorable to it. Uncapped counts avoid reliance on that cutoff.

| Ranking policy | T1 within 20 | T2 | T3 | Median rank | Total exams across 24 transitions |
|---|---:|---:|---:|---:|---:|
| Verified including fallback | 8/8 | 8/8 | 8/8 | 11 | 258 |
| Native search only | 8/8 | 0/8 | 0/8 | 468 | 23,153 |
| Same substitutions without proof | 8/8 | 8/8 | 8/8 | 11 | 258 |
| Delete all current proofs | 0/8 | 0/8 | 0/8 | 468 | 23,673 |
| Delete only useful proof | 0/8 | 0/8 | 0/8 | 475.5 | 23,803 |
| Delete one other proof | 8/8 | 8/8 | 8/8 | 6 | 153 |

The decoy result also shows the cost of valid but irrelevant guidance. For a second control we change the next word, introducing the extra letter at T1 or reversing the word later. Each has an observed counterexample to entailment by the current premise. Prioritizing verified consequences worsens rank in 20/24 cases, ties four, improves none and adds 235 examinations. These are local transfer probes, without cascading failures.

## Fresh online replay

Each arm actually acquires its own next premise. Failure stops that curriculum. The 20-exam cap resets per task. In the uncapped run all arms recover identical expressions across all eight curricula. Counts here include seed acquisition.

| Arm | Completed under cap | Uncapped total exams | Uncapped median CPU ms per curriculum |
|---|---:|---:|---:|
| Verified including fallback | 8/8 | 309 | 741 |
| Native search only | 0/8 | 23,204 | 1,145 |
| Substitution | 8/8 | 309 | 158 |
| Cross-substitution only | 8/8 | 189 | 149 |
| Plain length then lexical order | 0/8 | 23,724 | 595 |

CPU includes initialization, candidate ordering, evaluation with a fresh per-arm graph/word result cache, registration, audit checks, applicable proof attempts, ledger writes and retrieval. It excludes dataset creation, external diagnostics and offline uniqueness checks. Immutable AST construction is shared and warmed. The verified arm includes a truncated-proof sanity check per certificate. These are single sequential runs per curriculum, fixed arm order, Python 3.12.14. Timings are descriptive. Equal candidate caps do not imply equal CPU. No speedup is established. The cross-only heuristic exploits the teacher's preference for using both clauses. The simpler all-substitutions control already matches verified ranking exactly because all proposed in-bounds substitutions are provable.

## Interpretation

There are three distinct **expression** transitions and a real causal effect within a supplied selection policy. The chain carries forward the newly induced expression. It does not require an earlier proof as a premise of a later proof, learn the substitution rule, or decide whether to transfer. The teacher encodes continuity and the harness exploits it. Proof validity establishes a consequence of the previous concept. It says nothing by itself about relevance to the next labels.

The current algebra and proof language suffice for this restricted example. There is a concrete integration gap in multi-role acquisition, durable identity and goal selection. This experiment gives no reason to posit a missing fundamental representation. It also gives no evidence that the unmodified architecture autonomously closes the loop.

**Next discriminating test.** Keep the same budget and candidate interface. Mix equally shaped substitutions with different validity conditions and include unrelated successors. Require the learner to use observations to choose whether to transfer. Credit semantic guidance only if it beats a proof-free structural selector at equal accuracy and total cost.

## Reproduction

From the repository root with Concept's dependencies installed, run without Python optimization so assertions execute.

```sh
PYTHONPATH=. python docs/loop74/loop.py > docs/loop74/data.json
python docs/loop74/summarize.py
```

[Experiment](loop.py) · [Raw cases, witness indices and replay traces](data.json) · [Summary checks](summarize.py). Timings vary. Witness indices refer to the ordered training graphs from `examples()`.
