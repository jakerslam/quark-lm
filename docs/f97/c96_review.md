# Independent Audit of Cycle 96 (`docs/c96/`, `463c46f` / lock `ff5336f`)

Completed as requested by Foundations 97 Section 2 via independent source inspection and read-only replay (`python3 -B`, zero modifications to `docs/c96/`).

## Bottom Line

Cycle 96's **headline negative findings are real and honestly reported**: `loop` ties the first-coordinate cache (`refine`) exactly on `main` (`-0.014% [-0.217, 0.182]`), fails Gate C (`dense`), fails Gate E (`chain`), fails Gate F (distinctiveness), and its published numbers match `results.txt` and `locked.gz` (`3,840` rows, `review.py` exit 0, `crosscheck.py` exit 0, `stats96.py locked` matches `results.txt` byte-for-byte, `pilot.gz` empty).

However, **four material flaws** undercut specific secondary claims and diagnostics:

1. **`planner` stale-`skip` reference bug (`loop.py:142,160-161`) accidentally exploits the `+1 mod 8` shift direction:**
   - `skip = evidence.get(z, ())` binds a local reference before the candidate loop; on a stale-hint miss, line 161 rebinds `evidence[z] = set()` without clearing local `skip`.
   - Under `+1 mod 8` shifts (`change`, `rapid`), stale `skip` still excludes `0..win_old-1`, jumping straight to `win_old + 1 = win_new` in 1 extra attempt (and causing premature exits below `cap`: `162/3,072` `change`, `1,112/3,072` `rapid`, `1,626/3,072` `random`).
   - Read-only 32-seed replay fixing only `skip`:
     - `change` (`+1 mod 8`): `old_planner = 54.969` vs **`fixed_planner = 37.656`** vs `loop = 35.719` (`+17.31` of `planner`'s `+19.25` lead is the bug!).
     - `rapid` (`+1 mod 8`): `old_planner = 15.781` vs **`fixed_planner = 10.438`** vs `loop = 9.906` (`+5.34` of `+5.87` is the bug!).
     - Reversing shift to `-1 mod 8` flips it into a catastrophic penalty: `old_planner = 18.594` vs `fixed_planner = 29.844` vs `loop = 27.906`.
     - Random non-identity shifts (`+1..+7 mod 8`): `old_planner = 32.781` < `fixed_planner = 34.312` (vs `loop = 32.375`).
     - `random`: early exits artificially deflate `old_planner` price (`73.10` vs `97.22` for `loop`).
     - `main` (stationary) is unaffected (`0/3,072` early exits).
   - **Action:** Do **not** cite `planner = 54.97/96` on `change` as adaptive-planning superiority without flagging the `+17.31` bug artifact!

2. **`dense` (`0/3,072`, Gate C) is a `cap = 10` + unexcluded-retry artifact:**
   - Across all 32 locked seeds, **0/3,072** `dense` episodes satisfy `sum(goal+1) <= 10` (even the 6 smallest distinct non-negative integers sum to `15 > 4` spare attempts).
   - Read-only replay isolating `cap` alone (`n=100,000, w=128, b=128` sorted, 32 seeds):
     - `cap = 10`: `loop = 0.00/96` | `planner = 9.88/96`
     - `cap = 64`: `loop = 9.62/96` | `planner = 84.00/96`
     - `cap = 134`: `loop = 90.62/96` | `planner = 92.03/96`
     - `cap = 768`: `loop = 96.00/96` | `planner = 96.00/96`
   - `dense` proves only that stateless retry without persistent negative exclusion cannot cross `cap < w`. (Also `diagnostic.py` dropped `n` from `100,000` to `128` without noting it in `README.md:61`.)

3. **`review.py` is circular on world generation and `stats96.py` performs zero verification:**
   - `review.py` imports `from trial import *`, omits seed validation, uniqueness/completeness, `cpu`/`price` formulas, `transfer`, `new1..new4`, frozen immutability, arm conformance, and Gate assertions. `crosscheck.py` fills uniqueness, completeness, SHA-256 seeds, `main` trace equality, and `redirect=2,607` / `rescued=499`. `stats96.py` has a minor percentile off-by-one (`z[125]` = 2.52%).

4. **Degenerate / unexercised conditions & minor arm quirks:**
   - `units == attempts` across **all 3,840/3,840 rows** (`cost > 1` never attempted; `copies` never tests cost-sensitive choice).
   - `main`, `small`, `dense8`, `wide`, `copies`, and `guard` produce identical `loop` values on all 13 behavioral columns.
   - `change` `recovery` (`499 = 15.59/stream`) includes `99` (`3.09/stream`) pre-shift cold-start recoveries in `ep 0..15`; post-shift is `400` (`12.50/stream`, still `≥ 10`).
   - `weighted` ignores `table[z]` and beats `loop` on `main` (`88.34` vs `87.44`) via accidental Laplace unary negative tracking (`1/3 < 1/2`), not cost weighting; becomes sticky on `change` (`23.41` vs `35.72`).
   - `noise` and `blind` split 2-tuple step-0 keys from 1-tuple step-1+ keys (disclosed for `noise` only).
   - `change` and `rapid` freeze at shift boundary `ep=64`, forcing `transfer=0` by construction.
   - `chain`: `delete1 == cold` on `new2` in `32/32` seeds (`14` censored at `97`); `delete5 == loop` in `32/32`; `loop` censored on `new4` in `17/32` seeds.

## Gate A–F Independent Assessment

| Gate | C96 Verdict | Independent Verdict |
|---|---|---|
| A computation | Pass | **Pass** (`2,798/3,072 = 91.08%`, depth `5.717`, `96.31%` hits; oracle-supplied key + exact step-level accept/reject) |
| B causal benefit | Pass within cap | **Pass** (`+85.03 / +87.27 / +84.08 pp`; note `noise`/`blind` tuple-shape split & `cap=10`) |
| C dense competition | Fail | **Fail as locked**, confounded by `cap=10` + unexcluded retries (`planner` hits `84/96` at `cap=64`; `loop` hits `90.6/96` at `cap=134`) |
| D recovery | Pass narrowly | **Pass narrowly** (`12.50/stream` post-shift, `15.59` incl. cold-start; `planner` `54.97` is inflated `+17.31` by stale-`skip` bug!) |
| E cumulative discovery | Fail | **Fail** (pure `cap=8` starvation on a fixed 4-step script) |
| F independent economics | Fail | **Fail** (`-0.014%` vs identical-attempt `refine` cache) |

## Verification of Cycle 96's `autopsy.md` Critiques of Cycle 95 (`384b3fd`)

All factual claims and profiling counts in `docs/c96/autopsy.md` are **accurate**:
- `verify.py` checks `1,536/1,536` rows (`0` invalid) while sharing the world route law; only `r==0` primary traces are logged.
- `run_all.py:1273-1278` Milestone A checks primary invalidity without gating on primary discovery accuracy (though Suite 2 records `causal_key_acc = 1.0`).
- **Critical acceptance of Cycle 95 Suite 3 critique:** `docs/c95/run_all.py:736-758` hardcoded parity evaluation (`bin(ep["s0_out"] & 0xF).count("1") & 1`), mask cancellation against `ep["x"]`, and literally assigned `found_u = ep["x"] & 1` (handing the exposed bit directly!) — so Cycle 95's Milestone D establishes **reuse in a designed sequence**, NOT fully autonomous invention of `A → B → C`. Cycle 97's proposed protocol ([protocol_c97.md](protocol_c97.md)) explicitly addresses this gap.
- Profiling counts (`learners.py:893-925` rebuilding dicts/lists even on hits; `20,336` guard matches & `5,065` Wilson computations; `+2,102.5 B` serialized overhead; `654` vs `527` adaptation attempts; `−10.258%` E savings) all match `profile.txt` verbatim.
