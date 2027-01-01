# Independent adversarial review of Cycle 123

**Result.** The six new objectives handled the tested inverse degeneracies, including the distinction that Cycle 122 lost between zero force at zero acceleration and nonzero force at zero acceleration. The withheld composition worked with two external role contracts and no new executable law. A conventional direct implementation remained substantially cheaper for fixed objectives.

This is a separate AI review in a shared workspace. The developer supplied planned objectives and role vocabulary. I wrote the [34 inverse and net-flow cases](reviewer-inverses.jsonl), [16 applicability and sequence cases](reviewer-scope.jsonl) and [six withheld cases](reviewer-unseen.jsonl) before inspecting the new implementation. The files were archived in `6bd4d36`, after the first implementation commit. Their hashes are pinned in [reviewer.py](reviewer.py). This is an engineering challenge with disclosed inputs, without independent custody or external replication.

## Scope and results

Only the query enters the model. The adapter explicitly attests constant flow, constant power, uniform velocity or steady draw in each operating interval where stated by the problem. These flags are supplied evidence. Neither constancy nor concurrency is inferred from the numerical measurements. I preserved false, absent and conflicting reports as adversarial controls.

| Requests | Answered values or solution sets | Correct refusal or unresolved status |
|---|---:|---:|
| 34 inverse and net-flow cases | 22 | 12 |
| 16 applicability and sequence cases | 2 | 14 |
| 6 withheld cases, after adding two connections | 4 | 2 |

All 56 objective requests were [unsupported at e9d9d72](reviewer-before.txt). That is a test of the objective interface. Some arithmetic operations already existed. The [final results](reviewer-after.txt) match the expected answers and classifications. An empty solution set counts as a definite answer. An invalid observation outside the model's scope must block evaluation. Absent support for an applicability assumption remains unknown and multiple conflicting reports yield ambiguity.

I separately changed the constant-flow flag to false or missing for equal rates and for zero elapsed time. Both scenarios blocked on false and returned unknown when unobserved. The zero-duration change could be determined under a broader integral law, but these observations do not authorize the constant-rate law under the stated contract. I also removed or denied each interval's steady-draw flag independently and got the same conservative behavior.

### Verification of solution sets

For a nonzero coefficient, multiplication is injective. I checked each reported singleton by exact forward substitution and tested domain membership. A nonzero coefficient with a forbidden sign or a zero root in the strictly positive domain leaves no solution. For zero coefficient the product is identically zero. A zero target therefore admits every value of the specified domain, and a nonzero target is impossible. This proof covers the scoped rational equations. It does not claim arbitrary interval or discrete-set solving.

After lock I generated 1,024 additional probes with seed 1344936225286051. The four objectives shared 256 magnitude pairs including rational, zero and large operands. Force and velocity cases additionally varied signs. The checker found 630 singletons, 358 empty sets and 36 whole-domain outcomes, with no disagreement. These are probes, not 1,024 distinct objective structures.

### Withheld process

An initially empty buffer accumulates net volume. Its retained volume is then discharged at a separate constant positive rate to a receiving vessel. A lossless lifting device runs exactly throughout this second stage. Find all constant useful power settings delivering the specified work. The stipulated lossless conversion equates device energy to lifting work. The transfer rate is the positive inflow to the receiving vessel. These two semantic identifications come from the problem author.

The ordinary catalog returned unsupported for this objective. My private registry added exactly two edges, listed in `CONNECTORS` in [reviewer.py](reviewer.py).

1. Bind the net volume and the second-stage flow to the existing fill-duration law.
2. Bind the lift work, transfer duration and constant-power attestation to the new power inverse.

In the nondegenerate case, the retained volume is 35 cubic metres and the stage lasts 35/6 seconds. Delivering 26 joules therefore requires exactly 156/35 watts. Other cases yielded zero watts, an empty set, the full nonnegative domain, blocked zero transfer rate, and unknown missing rate. The final closure contains nine definitions and five role contracts including the two additions. Three prior role contracts and all executable relationships were reused. No implementation of this process was added to the deployed model. The two bindings express real semantics and were supplied explicitly.

## Reliability, portability and subtraction

I replayed all 288 archived Cycle 122 generated requests, counting each demand request once and checking the restored library too. The older independent challenge produced identical outputs except for the inventory line. All 51 individual definition exports reloaded. For every new challenge I checked both whole-model restoration and the relevant subset restored with its associated role rules. Reversing the rules and observations and replacing the observation IDs preserved outcomes.

At `d0e4496` the mass solution payload validator accepted singleton zero and the nonnegative domain, even though computed mass answers correctly excluded zero. The hardened validator in `6649ef4` rejected both as well as malformed and Boolean payloads. Removing the extra accumulation wrapper preserved all reviewer results. The final roster is 51 definitions and 33 role contracts versus 42 and 23 at baseline.

## Conventional control

[reviewer-direct.py](reviewer-direct.py) accepts the same 178 tournament queries and 50 direct reviewer queries. Both arms use the canonical semantic observation validator and identical roles, quantity types and applicability attestations. The direct arm binds known input roles and evaluates ordinary exact equations, bypassing the recipe interpreter. All 228 answers and statuses matched their references in both arms. Transfer cases are excluded from this comparison.

| Warm batch of 228 | Median CPU | Peak traced Python allocation |
|---|---:|---:|
| Conventional direct equations | 2.440 ms | 14,246 bytes |
| Operational resolver and evaluator | 22.386 ms | 129,347 bytes |

[Raw samples](reviewer-direct.json) record 11 shuffled batches per arm. Each record contains CPU, wall and separate comparison CPU in nanoseconds. The timing covers warm binding, applicability, solving and answer extraction. Common model loading and role indexing, fixture preparation and reference generation are excluded. Peak allocation was measured separately. The direct arm returns the answer or status only. The operational path also constructs a recipe and execution trace. These are costs for the two delivered pipelines on six known objectives, without a claim about acquisition or compiler performance. The main tournament's inlined arm remains an interpreted model, so it addresses a separate question.

The acquisition probe places an exact prewritten macro first in both retained and conventional lists and supplies the correct target coefficients. It measures the advantage of a favorable starting candidate within a restricted grammar. The probe offers no evidence of independently identifying a semantic correspondence or of cheaper validation against an equally informed conventional macro.

## Reproduction

Run from `docs/c123` with Python assertions enabled. Set `C122` to a checkout at `e9d9d72`.

```sh
PYTHONPATH="$C122/docs/synthetic/cumulative" python -B -c 'import reviewer; reviewer.baseline()' | diff -u reviewer-before.txt -
python -B reviewer.py | diff -u reviewer-after.txt -
python -B reviewer-direct.py
```
