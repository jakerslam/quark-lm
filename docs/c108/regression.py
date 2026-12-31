"""Exact bounded regression of scoped conjunctions through constant writes."""

from collections import defaultdict, deque, Counter


def regress(goal, action):
    effects = dict(action.writes)
    if not any(effects.get(k) == v for k, v in goal):
        return None
    residual = {k: v for k, v in goal if k not in effects}
    if any(k in effects and effects[k] != v for k, v in goal):
        return None
    for k, v in action.requires:
        if k in residual and residual[k] != v:
            return None
        residual[k] = v
    return tuple(sorted(residual.items()))


class Investigation:
    def __init__(self, p, *, reuse=None, commit=False):
        if any(v is None for v in p.initial) or any(
            a.duration != 1 or a.earliest != 0 or a.latest is not None
            for a in p.actions
        ):
            raise ValueError(
                "regression requires known inputs and unit untimed actions"
            )
        self.contradiction = len(dict(p.goal)) != len(set(p.goal))
        self.p = p
        self.reuse = {} if reuse is None else reuse
        self.commit = commit
        self.work = Counter()
        self.trace = []
        self.agenda = deque([(tuple(sorted(p.goal)), (), 0)])
        self.seen = {tuple(sorted(p.goal))}
        self.writers = defaultdict(list)
        for a in p.actions:
            for e in a.writes:
                self.writers[e].append(a)

    def advance(self, allowance):
        if self.contradiction:
            return "contradiction", None, []
        while self.agenda and allowance:
            allowance -= 1
            goal, suffix, depth = self.agenda.popleft()
            self.work["expanded"] += 1
            self.trace.append([goal, suffix, depth])
            if all(self.p.initial[k] == v for k, v in goal):
                return "solved", depth, list(suffix)
            if depth >= self.p.deadline:
                continue
            actions = {a for fact in goal for a in self.writers[fact]}
            if self.commit and any(a.name == "pass" for a in actions):
                actions = {a for a in actions if a.name == "pass"}
            for a in sorted(actions, key=lambda a: (a.name, a.requires)):
                self.work["attempts"] += 1
                key = (goal, a.requires, a.writes)
                if key not in self.reuse:
                    self.reuse[key] = regress(goal, a)
                else:
                    self.work["cache_hits"] += 1
                sub = self.reuse[key]
                if sub is None:
                    self.work["incompatible"] += 1
                elif sub not in self.seen:
                    self.seen.add(sub)
                    self.agenda.append((sub, (a.name, *suffix), depth + 1))
        return ("impossible", None, []) if not self.agenda else ("budget", None, [])
