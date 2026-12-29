# Gate 1 · Replay on 0d55c72

[Locally repeated evidence](base). All primary, follow-up and balance trial winner IDs, candidate exams and independent answers match the pinned JSON. Selection outcomes, expression bytes and operator checks match. Full snapshot byte counts varied with timing metadata. 30/30 controlled, 16,220/19,215 repeated compositions. Summed five seed medians in ms.

| Mode | Audit | Local |
|---|---:|---:|
| Stock | 388.24 | 387.87 |
| Exact | 272.82 | 272.82 |
| Local sharing | 295.03 | 293.56 |
| Exact plus shared verification | 113.36 | 113.93 |
| Balanced forward prefix reuse plus shared verification | 95.25 | 95.91 |

Separate [instrumented stock replay](base/parts.json), three repetitions after warmup. Component medians need not add to total.

| Stage | ms |
|---|---:|
| Search, retrieval and remaining bookkeeping | 10.90 |
| Training expression execution | 129.28 |
| Validation and held-out execution | 208.59 |
| Serialization, initialization and restores | 40.94 |
| Promotion | 1.49 |
| Revision | 0.30 |
| Total | 389.92 |
