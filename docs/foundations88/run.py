import gc
import json
import random
from time import process_time_ns as now

from domains import DOMAINS, check, queue
from models import ABC, FITS, fit, predict, words
from plan import actual, brute, direct_plan, learned_plan


def emit(**row):
    print(json.dumps(row, separators=(",", ":")), flush=True)


def unique(rng, make, n):
    d = {}
    while len(d) < n:
        d[make()] = None
    return list(d)


def generate(seed, idx):
    rng = random.Random(seed * 100 + idx)
    code = dict(zip(ABC, rng.sample(ABC, 3)))
    test = [
        w
        for n in (8, 24, 96, 384)
        for w in unique(rng, lambda n=n: "".join(rng.choices(ABC, k=n)), 128)
    ]
    return code, test


def measure(seed, name, idx):
    law = DOMAINS[name]
    code, test = generate(seed, idx)
    trans = str.maketrans(code)
    train = words(7)
    start = now()
    y = {w: law(w.translate(trans)) for w in train}
    collect = now() - start
    assert all(check(name, w.translate(trans)) == v for w, v in y.items())
    assert len(y) == 3280 and len(set(test)) == 512 and not set(test) & y.keys()
    challenge = ("0" * 40 + "1" * 40 + "2" * 40) * 2
    stress = challenge.translate(str.maketrans({v: k for k, v in code.items()}))
    if name == "queue":
        assert all(queue(w.translate(trans), 7) == v for w, v in y.items())
        assert queue("0" * 8 + "1" * 8) == 8 and queue("0" * 8 + "1" * 8, 7) == 7
    truth = [law(w.translate(trans)) for w in test]
    models = {}
    order = list(FITS) + ["known"]
    random.Random(seed * 77 + idx).shuffle(order)
    for arm in order:
        gc.collect()
        build = store = 0
        m = None
        saved = ""
        if arm == "known":
            f = lambda w: law(w.translate(trans))
        else:
            start = now()
            m = fit(arm, y)
            build = now() - start
            if m:
                start = now()
                saved = json.dumps(m, separators=(",", ":"))
                m = json.loads(saved)
                store = now() - start
            f = lambda w, m=m: predict(m, w)
        fit_ns = collect + build + store if arm != "known" else 0
        start = now()
        preds = [f(w) for w in test]
        test_ns = now() - start
        late = fit_ns > 5e9 or test_ns > 5e9
        if m and not late:
            models[arm] = m
        # Diagnostics only. No label is sent back to the algorithm.
        status = "".join(
            "L" if late else "-" if v is None else "1" if v == z else "0"
            for v, z in zip(preds, truth)
        )
        emit(
            kind="fit",
            seed=seed,
            name=name,
            code=code,
            arm=arm,
            collect=collect if arm != "known" else 0,
            build=build,
            restore=store,
            execute=test_ns,
            total=fit_ns + test_ns,
            saved_bytes=len(saved),
            states=(len(m["start"]) if arm == "linear" else len(m["table"]))
            if m
            else None,
            gain=m.get("gain") if m else None,
            train_exact=sum(f(w) == v for w, v in y.items()),
            late=late,
            status=status,
            stress=str(f(stress)),
            expected=str(law(challenge)),
            model=m if arm in ("affine", "additive", "absolute", "linear") else None,
        )
    return code, models


def planning(seed, learned):
    h, rob = learned["robot"]
    j, jobs = learned["jobs"]
    rng = random.Random(9 * seed)
    masks = [
        ms
        for n in (10, 32, 128)
        for ms in unique(
            rng, lambda n=n: tuple(rng.choices(("01", "02", "12"), k=n)), 16
        )
    ]
    arms = ["known"]
    for method in ("additive", "affine"):
        if (
            method in rob
            and method in jobs
            and all(x[method]["gain"] == [1, 1, 1] for x in (rob, jobs))
        ):
            arms.extend(
                [method + "-" + k for k in ("both", "robot", "jobs", "neither")]
            )
    used = {k: 0 for k in arms}
    for i, ms in enumerate(masks):
        rng.shuffle(arms)
        outputs = {}
        for arm in arms:
            if arm != "known":
                m, k = arm.split("-")
                keep = k in ("both", "robot"), k in ("both", "jobs")
            start = now()
            if arm == "known":
                res = direct_plan(ms, h, j)
            else:
                res = learned_plan(ms, rob[m], jobs[m], keep)
            cost = now() - start
            used[arm] += cost
            outputs[arm] = res, cost
        optimum = outputs["known"][0][0]
        if len(ms) == 10:
            assert optimum == brute(ms, h, j)
        for arm, ((v, w, peak, trials), cost) in outputs.items():
            assert len(w) == len(ms) and all(c in a for c, a in zip(w, ms))
            assert actual(w, h, j) == v <= optimum
            emit(
                kind="plan",
                seed=seed,
                i=i,
                n=len(ms),
                arm=arm,
                value=v,
                optimum=optimum,
                witness=w,
                peak=peak,
                trials=trials,
                execute=cost,
                late=used[arm] > 5e9,
            )


if __name__ == "__main__":
    for seed in range(8801, 8806):
        learned = {name: measure(seed, name, i) for i, name in enumerate(DOMAINS)}
        planning(seed, learned)
