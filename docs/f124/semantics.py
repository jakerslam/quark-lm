"""Replay the historical cross-domain examples with explicit identity facts."""

import json
from pathlib import Path
from siege import RUNTIME, load
from grounding import evaluate


def rows(family, key):
    path = RUNTIME.parent.parent / family / key
    return list(map(json.loads, path.read_text().splitlines()))


def new_fact(key, role, kind, value):
    return dict(id=key, role=role, type=kind, value=value)


def historical(model):
    catalog_rows = json.loads((RUNTIME / "roles.json").read_text())
    # The old heated-batch problem also asks for a deadline conjunction.
    # Reuse its canonical reservoir chain, independently check the deadline
    # and combine with the joined budget result.
    from formulation import solve
    for case in rows("c122", "reviewer-transfer.jsonl"):
        obs = case["query"]["facts"]
        reservoir = [dict(f, role="reservoir." + f["role"]) for f in obs
                     if f["role"] in {"length", "width", "depth", "rate", "start", "deadline"}]
        resistor = [dict(f, role="resistor." + f["role"]) for f in obs
                    if f["role"] in {"voltage", "current", "resistance"}]
        kitchen = dict(process="heater", objective="session.admissible", facts=[
            *reservoir, *resistor, new_fact("steady", "session.steady", "bool", True)
        ])
        evidence = dict(covers=[["heater", "fill"]], charges=[["heater", "energy-account"]],
                        budgets={"energy-account": next(f["value"] for f in obs if f["role"]=="budget")})
        deadline = solve(model, dict(objective="reservoir.on_time", facts=reservoir))
        # Preserve independent resistor calculations when supplying steady draw.
        power = solve(model, dict(objective="resistor.power", facts=resistor))
        if power["status"] != "verified":
            actual = power["status"]
        else:
            kitchen["facts"].append(new_fact("dissipation", "session.power", "W", power["values"]["resistor.power"]))
            source = [r for r in catalog_rows if r[0] in ("reservoir.volume", "reservoir.duration")]
            answer = evaluate(model, kitchen, evidence, derived_duration=("fill", "reservoir.duration"),
                              source_rows=source)
            actual = next(iter(answer["answer"]["values"].values())) and (
                deadline["answer"]["values"]["derived:reservoir.on_time"])
        assert actual == case["reference"], (case, actual)
        print("C122", case["id"], actual)

    for case in rows("c123", "reviewer-unseen.jsonl"):
        obs = []
        for fact in case["query"]["facts"]:
            role = fact["role"]
            if role.startswith("lift."):
                role = "session." + role.split(".")[1]
            obs.append(dict(fact, role=role))
        obs += [new_fact("constant", "netflow.constant", "bool", True),
                new_fact("steady", "session.steady", "bool", True)]
        source = [r for r in catalog_rows if r[0] in ("netflow.rate", "netflow.change")]
        source.append(["transfer.duration", "temporal.fill_duration", "netflow.change", "transfer.rate"])
        answer = evaluate(model, dict(process="lift", objective="session.setting", facts=obs),
                          dict(covers=[["lift", "transfer"]]),
                          derived_duration=("transfer", "transfer.duration"), source_rows=source)
        expected = case["reference"]
        actual = (next(iter(answer["answer"]["values"].values()))
                  if answer["status"] == "formulated" else answer["status"])
        from fractions import Fraction
        from model import decode
        if isinstance(expected, list) and expected[0] == "singleton":
            assert actual[0] == "singleton" and decode(actual[1]) == Fraction(expected[1])
        else:
            assert actual == ("blocked" if expected == "outside" else expected)
        print("C123", case["code"], actual)


if __name__ == "__main__":
    historical(load())
