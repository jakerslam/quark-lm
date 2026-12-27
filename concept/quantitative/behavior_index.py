"""Exact, unary linear descriptors for bounded capability retrieval."""

from collections import defaultdict
from fractions import Fraction
import json
import time

from concept.tokens.abstraction import Linear, linear_form
from concept.tokens.cognitive_token_lib import CognitiveTokenLibrary


class BehaviorIndex:
    def __init__(self, lib: CognitiveTokenLibrary):
        start = time.perf_counter()
        self.exact = defaultdict(list)
        self.slope = defaultdict(list)
        self.offset = defaultdict(list)
        self.other = defaultdict(list)
        self.by_arity = defaultdict(list)
        self.descriptors = {}
        for tid, tok in lib.tokens.items():
            arity = len(tok.param_names)
            self.by_arity[arity].append(tid)
            if arity == 1:
                try:
                    form = linear_form(tok.template, {tok.param_names[0]: Linear(Fraction(0), (Fraction(1),))}, 1, lib)
                    slope, offset = form.coefficients[0], form.constant
                    self.exact[slope, offset].append(tid)
                    self.slope[slope].append(tid)
                    self.offset[offset].append(tid)
                    self.descriptors[tid] = (str(slope), str(offset))
                    continue
                except (KeyError, ValueError, TypeError, ZeroDivisionError):
                    pass
            self.other[arity].append(tid)
            self.descriptors[tid] = None
        self.build_seconds = time.perf_counter() - start

    def retrieve(self, demos, arity: int, limit: int = 12, *, diversify: bool = False):
        """Rank exact matches, then related slopes, offsets & other families. Return work counts."""
        start = time.perf_counter()
        result = []
        buckets = []
        if arity == 1:
            name = next(iter(demos[0][0])) if demos else None
            if name is not None:
                x0, y0 = demos[0][0][name], demos[0][1]
                pair = next(((e[name], y) for e, y in demos[1:] if e[name] != x0), None)
                if pair:
                    x1, y1 = pair
                    slope = Fraction(y1 - y0) / Fraction(x1 - x0)
                    offset = Fraction(y0) - slope * x0
                    buckets.extend((self.exact.get((slope, offset), ()), self.slope.get(slope, ()),
                                    self.offset.get(offset, ())))
        buckets.append(self.other.get(arity, ()))
        buckets.append(self.by_arity.get(arity, ()))
        visited = 0
        if diversify:
            # Round-robin across non-empty buckets so no single family crowds out others!
            non_empty = [b for b in buckets if b]
            round_i = 0
            while non_empty and len(result) < limit:
                progressed = False
                for b in non_empty:
                    if round_i < len(b):
                        progressed = True
                        visited += 1
                        tid = b[round_i]
                        if tid not in result:
                            result.append(tid)
                            if len(result) >= limit:
                                break
                if not progressed:
                    break
                round_i += 1
            return result, {"visited": visited, "seconds": time.perf_counter() - start}
        for bucket in buckets:
            for tid in bucket:
                visited += 1
                if tid not in result:
                    result.append(tid)
                if len(result) >= limit:
                    return result, {"visited": visited, "seconds": time.perf_counter() - start}
        return result, {"visited": visited, "seconds": time.perf_counter() - start}

    def size_bytes(self):
        return len(json.dumps(self.descriptors, sort_keys=True).encode())
