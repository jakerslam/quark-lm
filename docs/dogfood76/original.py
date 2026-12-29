"""Add read-only output fields to the original fresh-process benchmark."""
import json
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

from concept.benchmarks import autoresearch_cycle76 as b

run = subprocess.run


def instrument(argv, **kw):
    code = argv[-1].replace('print(json.dumps({', '''print(json.dumps({
    "clauses": res["conjunction"],
    "used": res["used_implications"],
    "before": {tid: t.template.pretty() for tid,t in rest.graph.lib.tokens.items()
               if tid != res.get("promoted_token_id")},
    "has_base_copy": any(t.template == rest.graph.lib.tokens[res["promoted_token_id"]].template
                         for tid,t in rest.graph.lib.tokens.items() if tid.startswith("tok:b:")),
''')
    assert code != argv[-1]
    return run(argv[:-1]+[code], **kw)


with tempfile.TemporaryDirectory() as d, patch.object(subprocess, "run", instrument):
    p = Path(d)/"snapshot"
    p.write_text(b._make_base_learner().serialize())
    rows = [b._run_step_in_subprocess(str(p), i, 7600+i) for i in range(3)]
    b.ConsolidatingLearner.restore(p.read_text())
    print(json.dumps(rows, indent=2))
