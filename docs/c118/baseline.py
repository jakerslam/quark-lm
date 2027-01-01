"""Execute with the Cycle 117 runtime, supplied as a parameter."""

from pathlib import Path
import sys
from fixtures import merge
from oracle import exact


def main():
    sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
    from model import load

    lib = load()
    p = merge()
    outcome = exact(p)
    assert outcome[0] == 7 and any(s[0] == "late" for s in outcome[1])
    print("Independent costly-wait oracle", outcome)
    try:
        lib.call("algorithms.guarded_plan", p, 100)
    except ValueError as e:
        print("Cycle 117", e)
    else:
        raise AssertionError("prior runtime accepted the idle contract")
    del p["idle"]
    r = lib.call("algorithms.guarded_plan", p, 100)
    assert r[2][0][0] == "early"
    print("Deleting idle costs admits a physically invalid witness", r)
    assert exact(merge(3))[0] == 4
    print("Earlier route is preferred when release is at 3.")


if __name__ == "__main__":
    main()
