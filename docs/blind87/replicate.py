import json
from concept.benchmarks import autoresearch_cycle87 as b

print(json.dumps(dict(frontier=b.run_frontier_tournament(),
                      transfer=b.run_transfer_and_economics(),
                      ablation=b.run_causal_ablation()),indent=2))
