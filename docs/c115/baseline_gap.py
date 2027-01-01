"""Execute the old policy before introducing the new relationship."""

from pathlib import Path
import sys

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "synthetic" / "cumulative")
)
from model import load


def main():
    model = load()
    edges = [
        ("a", "b", 1, 8),
        ("b", "d", 1, 8),
        ("a", "c", 2, 3),
        ("c", "d", 2, 3),
        ("a", "e", 4, 1),
        ("e", "d", 4, 1),
    ]
    fastest = model.call(
        "algorithms.shortest_route", [(a, b, t) for a, b, t, e in edges], "a", "d"
    )
    cheapest = model.call(
        "algorithms.shortest_route", [(a, b, e) for a, b, t, e in edges], "a", "d"
    )
    assert fastest == (2, ("a", "b", "d")) and cheapest == (2, ("a", "e", "d"))
    print("fastest", fastest, "known energy", 16, "budget", 7)
    print("cheapest-energy", cheapest, "known duration", 8, "deadline", 5)
    print("valid alternative a-c-d, time 4 energy 6")
    assert "algorithms.resource_route" not in model.records


if __name__ == "__main__":
    main()
