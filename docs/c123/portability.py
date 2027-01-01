"""Replay a portable law-and-role closure in a clean Python process."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from tournament import HERE, RUNTIME, request
from formulation import catalog, solve
from model import Model, load, validate_value


def replay(path):
    portable = json.loads(path.read_text())
    model = Model(portable["definitions"])
    registry = catalog(model, portable["roles"])
    reply = solve(model, portable["request"], registry)
    assert reply["answer"]["values"] == {"derived:mass.solutions": ["domain", "positive"]}
    print("Portable inverse returned every positive mass.")


def create():
    model = load()
    for kind, value in (
        ("solution:kg", ["singleton", 0]),
        ("solution:kg", ["domain", "nonnegative"]),
        ("solution:s", ["domain", "positive"]),
        ("solution:s", ["singleton", {"fraction": [-1, 2]}]),
        ("solution:s", ["empty", 3]),
    ):
        try:
            validate_value(kind, value)
        except ValueError:
            continue
        raise AssertionError((kind, value))
    roles = json.loads((RUNTIME / "roles.json").read_text())
    mass_roles = [row for row in roles if row[0] == "mass.solutions"]
    query = request("mass.solutions", ("net_force", "N", 0), ("acceleration", "m/s2", 0))
    bundle = dict(definitions=model.export([mass_roles[0][1]]), roles=mass_roles, request=query)
    path = HERE / "mass-portable.json"
    path.write_text(json.dumps(bundle, indent=2) + "\n")
    sample = request("plan.within_budget", ("power_1", "W", 6), ("power_2", "W", 2),
                     ("duration_1", "s", 4), ("duration_2", "s", 5),
                     ("steady_1", "bool", True), ("steady_2", "bool", True), ("budget", "J", 33))
    answer = solve(model, sample)
    assert answer["answer"]["values"] == {"derived:plan.within_budget": False}
    assert solve(model, dict(sample, assumptions=["Intervals cover the requested work"]))["status"] == "conditional"
    (HERE / "plan-example.json").write_text(json.dumps(sample, indent=2) + "\n")
    subprocess.run([sys.executable, "-B", __file__, "--replay", str(path)], check=True)
    print("Invalid typed solution payloads rejected and conditional scope preserved.")


if __name__ == "__main__":
    flags = argparse.ArgumentParser()
    flags.add_argument("--replay", type=Path)
    args = flags.parse_args()
    if args.replay:
        replay(args.replay)
    else:
        create()
