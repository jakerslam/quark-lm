"""Warm explicit-recipe floor on the same determinate cases and evidence."""

from collections import Counter
from time import process_time_ns

from tournament import fixtures, value
from formulation import catalog, execute, formulate
from model import load


model = load()
registry = catalog(model)
elapsed = Counter()
for request, expected in fixtures():
    # Provide the exact plan (and all three proofs when available) up front.
    # This excludes its construction and retains agreement checking.
    start = process_time_ns()
    supplied = formulate(model, request, registry)
    prepared = process_time_ns()
    result = execute(model, supplied)
    finished = process_time_ns()
    assert value(result, request["objective"]) == expected
    elapsed["prebinding"] += prepared - start
    elapsed["supplied plan execution"] += finished - prepared
print({key: round(ns / 1e6, 3) for key, ns in elapsed.items()})
