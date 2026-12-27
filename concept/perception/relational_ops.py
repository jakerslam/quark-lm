"""Object correspondence & relational selection utilities (Cycle 14, P1.5)."""

from __future__ import annotations

from dataclasses import dataclass

from concept.perception.objects import SceneObject, same_shape


@dataclass(frozen=True)
class ObjectMatch:
    in_id: str
    out_id: str
    cost: float
    same_color: bool
    same_shape_rigid: bool
    delta_rc: tuple[float, float]


def match_objects_correspondence(
    in_objs: list[SceneObject],
    out_objs: list[SceneObject],
    *,
    max_cost: float = 10.0,
) -> tuple[list[ObjectMatch], list[str], list[str]]:
    """Deterministic greedy cost-based object matching allowing unmatched objects.

    Never forces incorrect matches when cost exceeds `max_cost`.
    """
    candidates: list[tuple[float, int, int, ObjectMatch]] = []
    for i, a in enumerate(in_objs):
        for j, b in enumerate(out_objs):
            cost = 0.0
            sc = a.primary_color == b.primary_color
            sr = same_shape(a, b, ignore_translation=True, ignore_rotation=False, ignore_reflection=False, ignore_color=True)
            srr = same_shape(a, b, ignore_translation=True, ignore_rotation=True, ignore_reflection=True, ignore_color=True)
            if not sc:
                cost += 2.0
            if sr:
                cost += 0.0
            elif srr:
                cost += 1.0
            else:
                cost += 6.0
            cost += 0.5 * abs(a.area - b.area)
            dr = round(b.centroid[0] - a.centroid[0], 3)
            dc = round(b.centroid[1] - a.centroid[1], 3)
            cost += 0.05 * (abs(dr) + abs(dc))
            if cost <= max_cost:
                candidates.append((cost, i, j, ObjectMatch(a.local_id, b.local_id, round(cost, 3), sc, sr, (dr, dc))))

    candidates.sort(key=lambda x: (x[0], x[1], x[2]))
    used_in: set[int] = set()
    used_out: set[int] = set()
    matches: list[ObjectMatch] = []
    for _, i, j, m in candidates:
        if i not in used_in and j not in used_out:
            used_in.add(i)
            used_out.add(j)
            matches.append(m)

    unmatched_in = [in_objs[i].local_id for i in range(len(in_objs)) if i not in used_in]
    unmatched_out = [out_objs[j].local_id for j in range(len(out_objs)) if j not in used_out]
    return matches, unmatched_in, unmatched_out
