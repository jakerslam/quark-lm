"""Follow-up graph baseline and paired production run, using identical observations."""
import json
from .ladder import fixtures,run,ROOT,matches


def main():
    references = {}
    for line in (ROOT/"ladder.jsonl").read_text().splitlines():
        x = json.loads(line)
        references[x["case"]] = x["waves"]
    for i,case in enumerate(fixtures()):
        for rep in range(3):
            arms = ["traversal","native","graph"]
            for arm in arms[rep:]+arms[:rep]:
                row = run(case,arm)
                acts = {}
                for w,v in zip(row["waves"],references[i]):
                    assert list(w["chosen"])==v["chosen"] and [list(p) for p in w["pairs"]]==v["pairs"]
                    acts[w["tid"]] = w["chosen"]
                    assert w.pop("answers")==[[tid for tid,ids in acts.items()
                        if all(matches(case[0][j],e) for j in ids)] for _,e in case[-1]]
                print(json.dumps(dict(case=i,rep=rep,**row)),flush=True)


if __name__=="__main__":
    main()
