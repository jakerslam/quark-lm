"""Summarize measured Cycle 30 artifacts without rerunning experiments."""
from collections import Counter
import json
from pathlib import Path
import statistics

ROOT=Path(__file__).resolve().parents[2]
DOCS=ROOT/"docs"
MODES=("A_foundation","B_cycle29","C_decomposition","D_analogy","E_learning")


def read(name):
    return json.loads((DOCS/("concept_cycle30_"+name+".json")).read_text())


def avg(values):
    return round(statistics.mean(values),4) if values else 0


def summarize(data):
    rows=[]
    for seed in data["seeds"]:
        for checkpoint in ("0","10","30","100"):
            point=seed["checkpoints"][checkpoint]
            for mode in MODES:
                p=point[mode]
                episodes=seed["episodes"][mode][:int(checkpoint)]
                seen=set()
                familiar,first=[],[]
                for e in episodes:
                    (familiar if e["task"] in seen else first).append(e)
                    seen.add(e["task"])
                solved=sum(e["correct"] for e in episodes)
                seconds=p["totals"]["seconds"]
                frozen=p["frozen"]
                rows.append({"seed":seed["seed"],"checkpoint":int(checkpoint),"mode":mode,
                    "ordinary_solved":solved,"ordinary_total":len(episodes),
                    "first_solved":sum(e["correct"] for e in first),"first_total":len(first),
                    "repeat_solved":sum(e["correct"] for e in familiar),"repeat_total":len(familiar),
                    "distinct_verified":len({e["task"] for e in episodes if e["correct"]}),
                    "frozen_solved":sum(e["correct"] for e in frozen),"frozen_total":len(frozen),
                    "max_frozen_depth":max((e["depth"] for e in frozen if e["correct"]),default=0),
                    "constructed":sum(e["work"]["constructed"] for e in episodes),
                    "evaluated":sum(e["work"]["evaluated"] for e in episodes),
                    "primitive_ops":sum(e["work"]["primitives"] for e in episodes),
                    "call_ops":sum(e["work"]["calls"] for e in episodes),
                    "inverse_ops":sum(e["work"]["inverse_ops"] for e in episodes),
                    "symbolic_steps":sum(e["work"]["symbolic_steps"] for e in episodes),
                    "inferred_bindings":sum(e["work"]["inferred_bindings"] for e in episodes),
                    "inferred_calls_verified":sum(any(b["token"] in e["calls"] for b in e["work"]["bindings"])
                                                  for e in episodes if e["correct"]),
                    "verified_calls":sum(bool(e["calls"]) for e in episodes if e["correct"]),
                    "promotions":sum(bool(e["promoted"]) for e in episodes),
                    "seconds_including_warm":seconds,"ordinary_verified_per_second":round(solved/seconds,3) if seconds else 0,
                    "totals":p["totals"],"storage":p["storage"]})
    causal=[]
    for seed in data["seeds"]:
        for checkpoint,point in seed["checkpoints"].items():
            for r in point["causal"]:
                p,c,a=(r["outcomes"][k] for k in ("promote","control","ablated"))
                causal.append({"seed":seed["seed"],"checkpoint":int(checkpoint),"level":r["level"],
                    "promoted":r["promoted"],"executed_new":r["executed_new"],
                    "contribution":r["causal_contribution"],"diagnosis":r.get("diagnosis"),
                    "correct":[p["correct"],c["correct"],a["correct"]],
                    "candidate_counts":[x["work"]["evaluated"] for x in (p,c,a)],
                    "primitive_counts":[x["work"]["primitives"] for x in (p,c,a)],
                    "total_fork_seconds":r["initial_fork"]["seconds"]+r["maintenance_seconds"]+p["seconds"],
                    "total_control_seconds":r["initial_control"]["seconds"]+c["seconds"],
                    "promotion_validation_ops":r.get("promotion_validation_ops")})
    return {"rows":rows,"causal":causal}


def run():
    primary,confirm,confirm_v2=(summarize(read(n)) for n in ("tournament","confirmation","confirmation_v2"))
    diag=read("construction_autopsy")
    ab=read("mechanism_ablations")
    logic=read("logic_learning")
    policy=read("strategy_learning")
    storage=read("storage_scaling")
    baseline=read("baseline")
    gates=[
        {"requirement":"Cycle 29 reproduction","status":"Passed" if baseline["matches"] else "Failed"},
        {"requirement":"Constructive reasoning exceeds backward-only on frozen tasks",
         "status":"Passed" if sum(r["correct"] for r in ab if r["mode"]=="forward_backward") >
                               sum(r["correct"] for r in ab if r["mode"]=="backward") else "Failed"},
        {"requirement":"Typed transfer with supplied semantics and rejection",
         "status":"Passed" if read("grounded_transfer")["verified_transfer"]["status"]=="verified" else "Failed"},
        {"requirement":"Autonomous semantic role discovery","status":"Deferred"},
        {"requirement":"Non-arithmetic discovery and downstream reuse",
         "status":"Passed" if any(r["outcomes"]["learned"]["correct"] and not r["outcomes"]["ablated"]["correct"]
                                  for r in logic) else "Failed"},
        {"requirement":"Reliable causal improvement at checkpoint 100",
         "status":"Passed" if all(any(r["contribution"] for r in primary["causal"] if r["seed"]==s and r["checkpoint"]==100)
                                  for s in (3001,3002,3003)) else "Failed"},
        {"requirement":"Total persistent storage reduction on scaling workloads",
         "status":"Passed" if all(r["after"]["complete_bytes"]<r["naive_bytes"] for r in storage) else "Failed"},
        {"requirement":"Learned strategy exceeds fixed combined on held-out tasks",
         "status":"Passed" if sum(r["ok"] for r in policy["evaluation"] if r["mode"]=="learned") >
                               sum(r["ok"] for r in policy["evaluation"] if r["mode"]=="fixed_combined") else "Failed"},
        {"requirement":"Neural ranking is necessary","status":"Blocked"},
        {"requirement":"Concept and Core regressions",
         "status":"Passed" if all(r["exit_code"]==0 for r in read("regressions")) else "Failed"},
    ]
    follow=read("causal_followthrough")
    summary={"baseline_matches":baseline["matches"],"primary":primary,"confirmation":confirm,"confirmation_v2":confirm_v2,"gates":gates,
             "followthrough": [{k:r[k] for k in ("suite","seed","checkpoint","level","new_downstream_acquisition_with_link")}
                               for r in follow["rows"]]}
    (DOCS/"concept_autoresearch_cycle30.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
    lines=["# Cycle 30 · Compositional Reasoning and Self-Reinforcing Intelligence","",
        "## Findings","",
        "The constructor can derive intermediate objectives and combine forward anchors with backward constraints. "
        "It expands the reachable frontier on some tasks. Cycle 29 outperformed the frozen analogy variant on the primary suite, "
        "while autonomous learning improved that variant on the primary suite. "
        "Autonomous promotion sometimes helps individual forks, but the preregistered checkpoint-100 causal requirement failed. "
        "The independent confirmation suite is reported separately.","",
        "## Checkpoint 100","",
        "Each score lists the three seeds in order. Times include common warmup for B, D and E, and ordinary learning costs. "
        "Frozen evaluation and diagnostic forks are outside that clock.",""]
    for label,part in (("Primary",primary),("Confirmation",confirm),("Confirmation v2",confirm_v2)):
        lines += [f"### {label}","",
            "| Mode | Frozen solved / 8 | Ordinary verified / 100 | Max verified depth | Mean learning seconds | Complete bytes by seed |",
            "|---|---|---|---|---:|---|"]
        for mode in MODES:
            rs=[r for r in part["rows"] if r["mode"]==mode and r["checkpoint"]==100]
            lines.append(f"| {mode} | {[r['frozen_solved'] for r in rs]} | {[r['ordinary_solved'] for r in rs]} | "
                         f"{[r['max_frozen_depth'] for r in rs]} | {avg([r['seconds_including_warm'] for r in rs])} | "
                         f"{[r['storage'].get('complete_system_bytes',r['storage']['complete_bytes']) for r in rs]} |")
        lines += [""]
    lines += ["## Ordinary search expenditure","",
        "Primary suite at checkpoint 100, averaged across seeds. Counts exclude the common warmup and diagnostic forks. "
        "Promotion validation is charged separately in the state artifact. Calls are counted separately from primitives.","",
        "| Mode | Constructed | Evaluated | Runtime primitives | Calls | Inverse operations | Symbolic steps | Verified tasks/s |",
        "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for mode in MODES:
        rs=[r for r in primary["rows"] if r["mode"]==mode and r["checkpoint"]==100]
        fields=("constructed","evaluated","primitive_ops","call_ops","inverse_ops","symbolic_steps",
                "ordinary_verified_per_second")
        lines.append("| "+mode+" | "+" | ".join(str(avg([r[k] for r in rs])) for k in fields)+" |")
    lines += ["","### Parameter inference","",
        "The corrected warmup discovers families from verified programs. A binding is inferred from observations "
        "and checked by execution. Counts below are ordinary verified episodes with an inferred family call.","",
        "| Mode | Inferred bindings by seed | Verified episodes using an inferred call |","|---|---|---|"]
    for mode in MODES:
        rs=[r for r in primary["rows"] if r["mode"]==mode and r["checkpoint"]==100]
        lines.append(f"| {mode} | {[r['inferred_bindings'] for r in rs]} | {[r['inferred_calls_verified'] for r in rs]} |")
    lines += [""]
    lines += ["## Costs and causal tests","",
        "Full per-seed checkpoints, first-occurrence and repeat accuracy, construction, evaluation, primitive work, "
        "promotion costs and throughput are in docs/concept_autoresearch_cycle30.json. "
        "Ordinary verified-task throughput includes repeated tasks and is distinct from useful acquisition throughput. "
        "Primitive counts for ordinary episodes exclude warmup and promotion; warmup replay counts and promotion validation "
        "counts are recorded separately in the warmup and checkpoint storage artifacts. "
        "Runtime primitives, calls, inverse probes and symbolic steps are separate counters. Symbolic steps count "
        "visited symbolic nodes and elimination cell updates, which have different costs from runtime primitives. "
        "The constructive budget bounds their combined count. Elapsed time includes retrieval and bookkeeping. "
        "Parameter inference attempts and bindings are recorded per task in the tournament.","",
        "| Suite | Checkpoint | Causal contributions / forks |","|---|---:|---:|"]
    for label,part in (("Primary",primary),("Confirmation",confirm),("Confirmation v2",confirm_v2)):
        for ck in (0,10,30,100):
            rs=[r for r in part["causal"] if r["checkpoint"]==ck]
            lines.append(f"| {label} | {ck} | {sum(r['contribution'] for r in rs)} / {len(rs)} |")
    lines += ["","A contribution requires the promoted definition to execute, a measured improvement over the no-promotion control "
        "and loss of that improvement under ablation. The criterion permits a candidate or primitive saving, which may trade off "
        "against the other metric. The report records maintenance time and total paired elapsed cost. Repeated forks across "
        "checkpoints are not independent acquisitions.",""]
    for label,part in (("Primary",primary),("Confirmation",confirm),("Confirmation v2",confirm_v2)):
        rs=[r for r in part["causal"] if r["checkpoint"]==100]
        reasons=Counter(r["diagnosis"] for r in rs)
        lines.append(f"- {label} checkpoint-100 diagnoses: {dict(reasons)}.")
    lines += ["","### Downstream acquisition follow-through","",
        "A separate post hoc replay attempts downstream promotion in both branches. A linked acquisition requires "
        "execution of the newly promoted initial definition and a new validated downstream implementation with "
        "better accuracy or candidate count than control. Initial and downstream promotion costs are included in the artifact.","",
        "| Suite | Checkpoint | Linked downstream acquisitions / forks |","|---|---:|---:|"]
    for label in ("primary","confirmation","confirmation_v2"):
        for ck in (0,10,30,100):
            rs=[r for r in follow["rows"] if r["suite"]==label and r["checkpoint"]==ck]
            lines.append(f"| {label} | {ck} | {sum(r['new_downstream_acquisition_with_link'] for r in rs)} / {len(rs)} |")
    lines += ["","At checkpoint 100, total paired elapsed costs include both promotion attempts. These short timings "
        "are noisy and do not establish an amortized benefit.","",
        "| Suite | Mean fork seconds | Mean control seconds | Linked acquisitions |",
        "|---|---:|---:|---:|"]
    for label in ("primary","confirmation","confirmation_v2"):
        rs=[r for r in follow["rows"] if r["suite"]==label and r["checkpoint"]==100]
        lines.append(f"| {label} | {avg([r['results']['fork']['total_seconds'] for r in rs])} | "
                     f"{avg([r['results']['control']['total_seconds'] for r in rs])} | "
                     f"{sum(r['new_downstream_acquisition_with_link'] for r in rs)} |")
    lines += ["","## Mechanism experiments","",
        "| Search ablation | Primary frozen solved / 8 |","|---|---:|"]
    for mode in ("backward","forward_backward","backward_library","combined"):
        lines.append(f"| {mode} | {sum(r['correct'] for r in ab if r['mode']==mode)} |")
    prior=read("cycle29_marginal_autopsy")
    lines += ["",f"Cycle 29 marginal failure diagnoses at checkpoint 100: {dict(Counter(r['diagnosis'] for r in prior))}. "
              "These labels describe observed outcomes and do not establish a unique cause."]
    ar=diag["rows"]
    reachable=sum(r["combined"]["correct"] and not r["flat_oracle_ranked"] for r in ar)
    lines += ["",f"Across the two frozen suites, combined search verified {reachable} tasks for which privileged ranking "
        "of the bounded foundational candidate stream found no verified solution. A direct witness is representable for each task. "
        "Exact syntax reachability is a lower bound and oracle ranking never injects candidates.","",
        f"Boolean learning validated {sum(r['initial_valid'] for r in logic)} / {len(logic)} initial tasks. "
        f"Learned downstream search solved {sum(r['outcomes']['learned']['correct'] for r in logic)} / {len(logic)}, "
        f"versus {sum(r['outcomes']['ablated']['correct'] for r in logic)} / {len(logic)} with the learned token excluded. "
        "This is a small truth-table experiment and includes failures. The source and target semantic roles, dimensions "
        "and target relation in the grounded transfer test are supplied. Independent target observations verify the call; "
        "wrong roles, dimensions and evidence are rejected.","",
        f"Exploratory strategy selection chose {policy['policy']}. Held-out successes were "
        + ", ".join(f"{m} {sum(r['ok'] for r in policy['evaluation'] if r['mode']==m)} / 24"
                    for m in ("fixed_backward","fixed_combined","learned")) +
        ". Training evaluated both strategies and its cost is recorded. This does not demonstrate a learned-policy advantage.","",
        "## Storage","",
        "| Workload | Sources | Naive source bytes | Active bytes | Archive bytes | Complete envelope bytes |",
        "|---|---:|---:|---:|---:|---:|"]
    for r in storage:
        s=r["after"]
        lines.append(f"| {r['diversity']} | {r['volume']} | {r['naive_bytes']} | {s['active_bytes']} | {s['archive_bytes']} | {s['complete_bytes']} |")
    lines += ["","The envelope includes audit history and the active-archive binding. Naive source records include evidence and "
        "provenance but no rewrite journal. These workloads do not establish sublinear total storage growth. "
        "Complete learner bytes in the tournament also include learner metadata.","",
        "## Acceptance","", "| Requirement | Status |","|---|---|"]
    lines += [f"| {g['requirement']} | {g['status']} |" for g in gates]
    lines += ["","## Hypotheses and research questions","",
        "H314 has bounded-stream evidence, with the exact limitations described in the construction autopsy. "
        "H315 has partial support from the forward/backward ablation. H316 has support conditional on supplied semantics. "
        "H317 is mixed at earlier checkpoints and fails the checkpoint-100 gate. H318 is contradicted by total bytes. "
        "H319 has limited support from the Boolean experiment. H320 remains unsupported by the fixed-policy comparison.","",
        "1. Some pathways were constructed beyond the measured foundational stream.",
        "2. Forward anchors helped on the ablation. Backward-only search remained weak.",
        "3. Factoring and analogy now share a typed structural matcher.",
        "4. A learned product transferred under supplied role and dimension contracts.",
        "5. Ordinary verified programs were promoted or linked to existing implementations.",
        "6. Individual causal benefits occurred, but sustained marginal benefit was not established.",
        "7. The learned strategy did not beat fixed combined search.",
        "8. Shared nodes did not reduce total persisted bytes on the tested workloads.",
        "9. The Boolean experiment used the same constructor with a small domain adapter.",
        "10. Search records and separately recorded execution traces remain inspectable.",
        "11. The evidence does not establish that neural ranking is necessary.",
        "12. The shared mechanisms increased capability, with added storage and search bookkeeping costs.","",
        "## Architecture audit","",
        "| Mechanism | Purpose and cost | Decision |","|---|---|---|",
        "| Goal refinement | Derives missing operands from anchors. Inverse probes can dominate work. | Retain bounded |",
        "| Forward bank | Resolves shared observed behaviors. Finite signatures can overfit. | Retain with verification |",
        "| Structural matcher | Checks typed correspondence for factoring and analogy. Roles require explicit contracts. | Retain shared |",
        "| Linear inference | Solves uniquely constrained parameter bindings. Nonlinear cases remain limited. | Retain bounded |",
        "| Consolidation | Links equivalent total linear programs and factors repeated structure. Validation and history add cost. | Retain experimentally |",
        "| Active and archive split | Separates executable nodes from evidence with a hash binding. Total bytes remain high. | Retain for inspection |",
        "| Context policy | Chooses between existing search directions from observed costs. Training explores both. | Keep experimental |",
        "| Inspector | Records bounded search and actual execution separately. Full detail adds allocation. | Retain selective |","",
        "## Remaining limitations","",
        "The solver uses finite observed signatures, bounded anchor sets and uniquely invertible numeric operations. "
        "It cannot infer arbitrary nonlinear parameters or semantic roles. D versus C changes both forward anchors and library access; "
        "the separate ablations isolate them. B uses the Cycle 29 search with the shared warm families and supports "
        "one- and two-argument calls; D and E also infer parameters for three-argument families. "
        "An inferred family is an observational hypothesis, and its semantic applicability still requires verification. "
        "The corpus repeats ordinary tasks. Timings are local measurements and are not "
        "hardware-independent. The initial tournament is preserved as exploratory evidence after subsequent implementation changes. "
        "An audit found that the pre-family runs never invoked parameter inference. These runs are preserved in compressed "
        "artifacts. The corrected condition shares automatically discovered warm families across B, D and E. "
        "The v2 confirmation was fixed after that audit and before the corrected run. Core remained unchanged.","",
        "## Reproduction","",
        "From the repository root with Python 3.10+ and Git history containing the baseline, run","",
        "~~~sh","python3 -m concept.benchmarks.autoresearch_cycle30",
        "python3 -m concept.benchmarks.cycle30_report",
        "python3 -m concept.benchmarks.cycle30_accounting",
        "python3 -m concept.tokens.constructive_inspector docs/concept_cycle30_state_primary_3001.json docs/concept_cycle30_example_observations.json --names x",
        "python3 -m unittest discover -s concept/tests","python3 -m unittest discover -s tests","~~~","",
        "The runner supports --part baseline, tournament, confirmation, confirmation_v2, diagnostics and tests. "
        "The preregistration, source hashes, partition hashes, task programs, traces, seed results and negative findings are in "
        "docs/concept_cycle30_* and concept/benchmarks/cycle30_tasks.py. The portable specification and cumulative registry are "
        "docs/concept_cognitive_spec.md and docs/concept_bottleneck_registry.md. "
        "The state files are restored and checked in the follow-through replay. Their hashes are recorded in "
        "docs/concept_cycle30_causal_followthrough.json.","",
        "## Research context","",
        "- [FlashMeta](https://alexpolozov.com/publication/flashmeta/) describes inverse semantics and witness functions for goal refinement. "
        "Concept uses bounded inverse operations and forward anchors.",
        "- [Structure mapping theory](https://onlinelibrary.wiley.com/doi/10.1207/s15516709cog0702_3) motivates relational correspondence.",
        "- [DreamCoder](https://arxiv.org/abs/2006.08381) studies iterative library learning.",
        "- [MIT synthesis lecture](https://people.csail.mit.edu/asolar/SynthesisCourse/Lecture9.htm) discusses library learning and search.",""]
    (DOCS/"concept_cycle30_report.md").write_text("\n".join(lines))


if __name__=="__main__": run()
