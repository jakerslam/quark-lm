import json, statistics as st, collections, sys


def table(name, groups, fields):
    d = collections.defaultdict(list)
    for line in open(name + ".jsonl"):
        row = json.loads(line)
        if name == "address":
            row["bpe"] = row["linkbytes"] / row["links"]
        d[tuple(row[k] for k in groups.split())].append(row)
    print(groups, fields)
    for k, rows in sorted(d.items()):
        print(
            *k,
            *[
                round(
                    st.median(row[f.lstrip("@")] for row in rows)
                    / (1e6 if f.startswith("@") else 1),
                    4,
                )
                for f in fields.split()
            ],
        )


if __name__ == "__main__":
    table(
        "address",
        "n mode codec",
        "bpe snapshot resident @layout @pack @decode @nav @life",
    )
    table(
        "growth",
        "form policy",
        "stale holes moved rewritten snapshot @build @identify @rewrite @verify @life",
    )
