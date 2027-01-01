# Cycle 122 independent challenge

**Result.** The expanded model answered 12 of 12 determinate requests under the five new objective names. It declined all 13 direct cases with missing, ambiguous or invalid evidence. Two inverse-mass degeneracies received the same generic rejection despite requiring different physical diagnoses. A sixth, withheld objective required three reviewer-supplied role relationships. After that intervention, three determinate decisions and one conflict were correct.

This is same-workspace AI review. The implementation author disclosed the intended problem families and role vocabulary. I separately specified the quantities and physical checks, tested the requests on Cycle 121 and withheld the transfer connectors until the core lock at `6717bb9`. That commit contains the implementation and challenge files together. This was an engineering evaluation with shared filesystem access, without external replication or independently blinded data custody.

## What was tested

- The frozen [20 core problems](reviewer-holdout.jsonl), [five lift cases](reviewer-lift.jsonl) and [four transfer cases](reviewer-transfer.jsonl) contain the original measurements, independent references and checks. Only each query enters the resolver. The adapter maps objective and role names to the published vocabulary. It computes no intermediate quantities.
- All 29 queries were [unsupported on Cycle 121](reviewer-before.txt) under these objectives. This checks the objective interface. Cycle 121 already knew some underlying laws, including volume divided by rate, terminal power and mechanical work. A missing role binding does not establish missing mathematics.
- The [Cycle 122 results](reviewer-after.txt) cover exact nonintegral acceleration, inverse mass and filling time, inclusive deadlines, negative decisions, unrelated same-unit observations, conflicting bindings, missing measurements, invalid physical inputs and equivalent or disagreeing derivations.
- I verified JSON restoration of the full 42-definition library and all 42 individual definition closures. For each query I also reconstructed the smaller closure of the necessary role laws and their executable definitions, reversed law and fact order and renamed fact IDs. The same answers and refusal statuses were preserved. The role laws are a separate dependency from the executable pack.

## Uncertainty and scope

The resistor tests include two common traps. A missing voltage still permits computation from current and resistance. Conversely, at zero current a nonzero voltage is inconsistent with a finite positive resistor, although both the terminal-power and current-squared formulas alone give zero. The reviewer raised that boundary before lock. The implementation now guards the terminal pair and includes the voltage-and-resistance pathway. It correctly rejected the contradiction.

I separately enumerated 165 steady-DC cases with two or three observed terminal quantities, including negative reference directions and zero. Reasoning from existence of a positive finite resistance, I found 59 consistent cases, all answered correctly. Of 106 impossible cases, 90 returned inconsistent and 16 were blocked. This is an additional implementation stress test, separate from the held-out counts.

The positive-magnitude inverse blocks both zero force with zero acceleration and nonzero force with zero acceleration. The former permits any positive inertial mass. The latter permits none. The checker records this loss of diagnostic precision. Zero resistance alongside otherwise usable terminal data returned inconsistent, while the physical reference describes the resistance as invalid. No invalid numerical result was returned. Neither those safe rejections nor the distinct unknown and ambiguous cases count as solved numerical objectives.

## Held-out transfer

An empty rectangular tank fills while a single ideal DC heater runs for the entire fill. Only heater energy is charged. The tank holds 60 cubic metres, delivered at 5 cubic metres per second. Starting at second 4 it finishes at second 16. The 2 A heater uses 24 W at 12 V, consuming 288 J. A separate inspection duration and old budget are distractions.

The canonical catalog alone returned unsupported on all four transfer queries. After lock I used three extra local role relationships in a private in-memory registry. The first supplies heater power and tank fill duration to the existing electrical energy law. The second compares this result with the heated batch's budget. The third conjoins that decision with the existing reservoir deadline decision. All three connectors are visible in [reviewer.py](reviewer.py). I did not install them in the canonical catalog.

The model accepted exact equality, rejected a one-joule shortfall and rejected a one-second shortfall. It flagged the fourth case as inconsistent. In that case, both terminal power and current-squared dissipation separately pass the final energy limit, despite disagreeing on power. Checking only the final Boolean answer would conceal the contradiction.

The transfer closure contained 13 executable definitions and ten role laws, including the three extra connectors. This demonstrates reuse across previously separate computations without adding an executable definition. The reviewer supplied the timing identity, objective semantics and connections. Their discovery remains untested.

## Reproduction

Run from `docs/c122` with assertions enabled. Set `C121` to a checkout of `96882d0` to replay the baseline.

```sh
PYTHONPATH="$C121/docs/synthetic/cumulative" python -B -c 'import reviewer; reviewer.baseline()' | diff -u reviewer-before.txt -
python -B reviewer.py | diff -u reviewer-after.txt -
```

These tests cover structured role-based queries, exact quantities and idealized laws. They do not validate electrical equipment, real-world safety or acquisition economics.
