# Cycle 36 depth-eight autopsy

Baseline 87c67cd. Replay with `python3 -m concept.benchmarks.depth_eight_autopsy > docs/depth_eight_autopsy.json`. The paired intervention changes only the registration evaluator limit. The original 400 candidate and 100,000 operation caps per stage remain fixed. Search counts exclude promotion, whose counters are recorded separately.

| Search | Registration limit | Completed | First unsolved stages (zero based) | Search evaluations | Search operations |
|---|---:|---:|---|---:|---:|
| Ordinary | 10 or 64 | 0/3 | 4, 4, 4 | 2999 | 35272 |
| Residual | 10 | 0/3 | 6, 5, 5 | 1328 | 59712 |
| Residual | 64 | 3/3 | none | 216 | 10668 |

All three residual runs solved stage 4. Registration evaluated the additional wrapped CALL at depth limit 10 and returned recursion_depth_exceeded. The historical loop ignored the failed promotion. Two families then failed immediately and one synthesized a workaround before failing. Using the same limit of 64 as search and independent verification preserves validation and allows all 24 promotions. Each registered program was checked on three additional inputs including a fraction.

Without residual joins, the exact square of the previous learned call was valid on all six original rows and entered the primitive queue in every family. It was never popped before exhaustion. That isolates a scheduling problem in this condition. Residual joins already bypass this queue delay. A future ranking experiment should measure the position of such verified candidates under fixed limits.

These three deterministic chains share a transformation sequence. The result addresses this regression only. It does not establish general scaling or a need for neural assistance. The standalone registration default remains 10. Deep expanded execution can still hit the finite limit.

Execution traces show 20 of 21 adjacent transitions used the immediately preceding token. For 2x+3, stage 5 used older definitions instead. Only two families demonstrate uninterrupted adjacent reuse. Execution alone does not prove causal necessity.
