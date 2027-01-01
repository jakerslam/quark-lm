"""Reproduce alternating-process parity and resource measurements."""
import json, random, subprocess, sys
from pathlib import Path

if __name__ == "__main__":
    previous = str(Path(sys.argv[1]).resolve())
    rng = random.Random(115)
    with open("matched-profiles.jsonl", "w") as out:
        for repeat in range(5):
            arms = [
                ("before", ["--runtime", previous]),
                ("after", []),
                ("compact", ["--compact"]),
            ]
            rng.shuffle(arms)
            for name, args in arms:
                raw = subprocess.check_output([sys.executable, "measure.py", *args])
                print(json.dumps([repeat, name, json.loads(raw)]), file=out)
