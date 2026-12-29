from concept.benchmarks.cycle64.blind import acquire, run_one, make


def test_masks_and_identity():
    s = 64172
    lr, snap, _ = acquire(s)
    tasks = dict(make(s))
    a = run_one(lr, snap, tasks[9], "all", s)
    assert a["correct"] and a["parents"]
    for mode in ("expanded", "restored"):
        b = run_one(lr, snap, tasks[9], mode, s)
        assert a["stream"] == b["stream"] and b["correct"]
    assert not run_one(lr, snap, tasks[9], "mask", s, a["parents"])["correct"]
    for mode in ("all", "primitive"):
        assert not run_one(lr, snap, tasks["conflict"], mode, s)["accepted"]
