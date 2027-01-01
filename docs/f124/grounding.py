"""Small conventional identity join, followed by ordinary typed formulation."""


from formulation import catalog, solve

ROLE_ROWS = [
    ["session.energy", "electrical.steady_draw", "session.power", "session.duration", "session.steady"],
    ["session.admissible", "electrical.energy_within", "session.energy", "session.budget"],
    ["session.setting", "electrical.draw_solutions", "session.required_work", "session.duration",
     "session.steady"],
    ["session.required_work", "mechanics.lift_work", "session.weight", "session.rise"],
]


def identity(value):
    if type(value) is not str or not value:
        raise ValueError("expected a nonempty string identity")
    return value


def binding(process, evidence, need_account=False):
    """A covers edge asserts coextensive operation, not merely containment."""
    identity(process)
    backward = {}
    for table, values in (("covers", "durations"), ("charges", "budgets")):
        if table == "charges" and not need_account:
            continue
        relevant = set()
        for subject, target in evidence.get(table, ()):
            identity(subject)
            identity(target)
            if subject == process:
                relevant.add(target)
        for key in evidence.get(values, {}):
            identity(key)
        if len(relevant) > 1:
            return {"status": "ambiguous", "relation": table}
        if not relevant:
            return {"status": "unknown", "relation": table}
        target, = relevant
        if target not in evidence.get(values, {}) or evidence[values][target] is None:
            return {"status": "unknown", "relation": table}
        backward[table] = {"identity": target, "value": evidence[values][target]}
    return {"status": "bound", **backward}


def evaluate(model, task, evidence, *, derived_duration=None, source_rows=()):
    """Translate explicit relational evidence to a canonical formulation."""
    process = task["process"]
    goal = task["objective"]
    if goal not in ("session.setting", "session.admissible", "session.energy"):
        return {"status": "unsupported"}
    # Resolving the identity permits remapping a known duration producer.
    duration_facts = dict(evidence.get("durations", {}))
    if derived_duration is not None:
        interval_id, _ = derived_duration
        identity(interval_id)
        if interval_id in duration_facts:
            raise ValueError("duration cannot be both observed and derived")
        duration_facts[interval_id] = True  # Availability marker, never sent as a quantity.
    associations = binding(process, dict(evidence, durations=duration_facts),
                           need_account=goal == "session.admissible")
    if associations["status"] != "bound":
        return associations
    roles = [list(row) for row in ROLE_ROWS]
    observations = [dict(item) for item in task["facts"]]
    if any(item["role"] in ("session.duration", "session.budget") for item in observations):
        raise ValueError("linked quantities must enter through relational evidence")
    duration = associations["covers"]
    if derived_duration is not None and duration["identity"] == derived_duration[0]:
        role = derived_duration[1]
        roles = [[row[0], row[1], *[role if field == "session.duration" else field
                                    for field in row[2:]]] for row in roles]
        roles.extend(source_rows)
    else:
        observations.append(dict(id="join/duration", role="session.duration", type="s",
                                 value=duration["value"]))
    if "charges" in associations:
        observations.append(dict(id="join/budget", role="session.budget", type="J",
                                 value=associations["charges"]["value"]))
    request = dict(objective=goal, facts=observations)
    if "assumptions" in task:
        request["assumptions"] = task["assumptions"]
    return solve(model, request, catalog(model, roles))
