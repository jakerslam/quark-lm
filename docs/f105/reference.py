"""Unindexed time-layer enumeration and replay written independently of Search."""

def replay(problem, plan):
    values = dict(enumerate(problem.initial))
    actions = {action.name: action for action in problem.actions}
    clock = 0
    for name in plan:
        action = actions[name]
        assert all(values[k] == v for k, v in action.requires)
        clock = max(clock, action.earliest) + action.duration
        assert clock <= problem.deadline
        assert action.latest is None or clock <= action.latest
        values.update(action.writes)
    assert all(values[k] == v for k, v in problem.goal)
    return clock

def solve(problem):
    if any(len({value for key, value in problem.goal if key == slot}) > 1
           for slot, _ in problem.goal):
        return 'contradiction', None
    # Explicit idle steps provide independent time-window semantics.
    timeline = [set() for _ in range(problem.deadline + 1)]
    timeline[0].add(problem.initial)
    uncertain = False
    for clock, states in enumerate(timeline):
        for state in states:
            if all(state[key] == value for key, value in problem.goal):
                return 'solved', clock
            if any(state[key] is None for key, _ in problem.goal):
                uncertain = True
            if clock < problem.deadline:
                timeline[clock + 1].add(state)
            for action in problem.actions:
                finish = clock + action.duration
                if clock < action.earliest or finish > problem.deadline:
                    continue
                if action.latest is not None and finish > action.latest:
                    continue
                if any(state[key] != value and state[key] is not None for key, value in action.requires):
                    continue
                if any(state[key] is None for key, _ in action.requires):
                    uncertain = True
                    continue
                writes = dict(action.writes)
                timeline[finish].add(tuple(writes.get(i, value) for i,value in enumerate(state)))
    return ('unknown' if uncertain else 'impossible'), None
