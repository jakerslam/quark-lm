"""Independent integer-inequality control, avoiding Fraction dispatch."""


def earliest(problem, state, time, optional):
    rates = problem["idle"]
    deadline = problem["deadline"]

    def bounds(seq, lo, hi):
        for a, b, op, c in seq:
            # For each assertion normalize to b*k <= c-a.
            terms = (
                ((b, c - a),)
                if op == "le"
                else ((-b, a - c),)
                if op == "ge"
                else ((b, c - a), (-b, a - c))
            )
            for slope, rhs in terms:
                if slope > 0:
                    hi = min(hi, rhs // slope)
                elif slope < 0:
                    lo = max(lo, -((-rhs) // slope))
                elif rhs < 0:
                    return None
                if hi < lo:
                    return None
        return lo

    base = [
        (state[k], rates.get(k, 0), op, value)
        for k, (low, high) in problem["bounds"].items()
        for op, value in (("ge", low), ("le", high))
    ]

    def predicates(rows):
        return [(state[k], rates.get(k, 0), op, v) for k, op, v in rows]

    observed = bounds(base + predicates(problem["goal"]), 0, deadline - time)
    if observed == 0:
        return 0
    for action in problem["actions"]:
        e = action.get("enabled", True)
        if e is False or e is None and not optional:
            continue
        dt = action["duration"]
        lo = max(0, action.get("earliest", 0) - time)
        hi = (
            min(
                deadline - dt,
                action.get("latest_start", deadline),
                action.get("latest_finish", deadline) - dt,
            )
            - time
        )
        after = []
        for k, op, v in action["effects"]:
            a, b = (v, 0) if op == "set" else (state[k] + v, rates.get(k, 0))
            lower, upper = problem["bounds"][k]
            after.extend(((a, b, "ge", lower), (a, b, "le", upper)))
        hit = bounds(base + predicates(action["guards"]) + after, lo, hi)
        if hit is not None and (observed is None or hit < observed):
            observed = hit
        if observed == 0:
            return 0
    return observed
