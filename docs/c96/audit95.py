import gzip, json, statistics as st, cProfile, pstats, sys

sys.path.insert(0, "../c95")
import run_all as r

rows = [
    x
    for x in map(json.loads, gzip.open("../c95/confirmatory_raw.jsonl.gz"))
    if x["k_alts"] == 128 and x["n_unrelated"] == 10000
]
for arm in ["state_refinement", "concept_ard"]:
    a = sorted([x for x in rows if x["arm"] == arm], key=lambda x: x["seed"])
    print(
        arm,
        {
            k: st.median(x[k] for x in a)
            for k in "price_ms acq_attempts tr_attempts ad_attempts probes prim_execs verifies feature_scans activations revisions_count state_bytes".split()
        },
    )
    prices = [x["price_ms"] for x in a]
    if arm == "state_refinement":
        base = prices
    else:
        print(
            "rep0 paired median saving",
            st.median(1 - y / x for x, y in zip(base, prices)),
        )
    p = cProfile.Profile()
    for x in a[:5]:
        y = p.runcall(r._run_primary_once, x["seed"], 128, 10000, arm)
        assert all(y[k] == x[k] for k in ["traces", "chosen_cids", "total_solved"])
    pstats.Stats(p).strip_dirs().sort_stats("time").print_stats(
        "learners|obs|verify|pickle", 18
    )
    print(
        "peak",
        r._run_primary_once(1001, 128, 10000, arm, measure_mem=True).get("peak_bytes"),
    )
