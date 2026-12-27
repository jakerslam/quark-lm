"""Produce an evidence-based Cycle 29 report from the recorded campaign."""

import json
from pathlib import Path
from statistics import mean

DOCS = Path(__file__).resolve().parents[2] / "docs"
MODES = ("A_foundational", "B_cycle28", "C_recursive", "D_autonomous", "E_guided")


def load(name):
    return json.loads((DOCS / ("concept_cycle29_" + name + ".json")).read_text())


def main():
    tournament = load("tournament")
    audit, domains = load("recursive_audit"), load("domains")
    inspector, autopsy = load("inspector"), load("autopsy")
    baseline, tests = load("baseline"), load("regressions")
    ablation, grounded = load("exploratory_reuse_ablation"), load("grounded_transfer")
    operations = load("operation_parameters")
    seeds = tournament["seeds"]
    novel = {name for name, overlap in tournament["frozen_overlap"].items() if not overlap}
    summaries = {}
    for mode in MODES:
        summaries[mode] = {}
        for checkpoint in ("0", "10", "30", "100"):
            rows = [s["checkpoints"][checkpoint][mode] for s in seeds]
            states = [r["state"] for r in rows]
            frozen = [r["frozen"] for r in rows]
            marginal = [m for r in rows for m in r["marginal"]]
            summaries[mode][checkpoint] = {
                "verified_distinct_by_seed": [s["validated"] for s in states],
                "source_records_by_seed": [s["sources"] for s in states],
                "abstractions_by_seed": [s["abstractions"] for s in states],
                "max_level_by_seed": [s["max_level"] for s in states],
                "seconds_by_seed": [s["seconds"] for s in states],
                "mean_verified_per_second": mean(s["validated"] / s["seconds"] if s["seconds"] else 0 for s in states),
                "frozen_solved_by_seed": [f["solved"] for f in frozen],
                "novel_solved_by_seed": [sum(t["correct"] for t in f["tasks"] if t["task"] in novel) for f in frozen],
                "novel_total": len(novel),
                "max_frozen_depth": max((t["reasoning_depth"] for f in frozen for t in f["tasks"] if t["correct"]), default=0),
                "marginal_trials": len(marginal),
                "marginal_contributions": sum(m["demonstrated_contribution"] for m in marginal),
                "marginal_new_calls": sum(bool(m["downstream"]["fork"]["new_calls"]) for m in marginal),
                "storage_bytes_by_seed": [s["storage_bytes"] for s in states],
                "state_metrics": states,
            }
        for s in seeds:
            rows = s["episodes"][mode]
            summaries[mode]["100"].setdefault("ordinary_prior_call_episodes_by_seed", []).append(
                sum(r["correct"] and bool(r["prior_calls"]) for r in rows))
    d = summaries["D_autonomous"]["100"]
    e = summaries["E_guided"]["100"]
    b = summaries["B_cycle28"]["100"]
    a = summaries["A_foundational"]["100"]
    tests_ok = all(r["exit_code"] == 0 for r in tests)
    gates = [
        ("Baseline reproduction", "Passed" if all(baseline["matches"].values()) else "Failed",
         "Cycle 28 family, interference and cumulative results compared with committed evidence."),
        ("Recursive execution and restoration", "Passed" if audit["state"]["max_level"] >= 2
         and audit["restored_correct"] and audit["remaining_tokens_after_undo"] == 0 else "Failed",
         "Ordinary warmup produced the recorded graph. Held-out execution and reversal were checked."),
        ("Actual storage reduction", "Passed" if audit["state"]["storage_bytes"] < audit["state"]["unfactored_source_bytes"]
         else "Failed", "Compare serialized graph including evidence and journal with source-only records."),
        ("Ordinary acquisition and execution", "Passed" if any(d["ordinary_prior_call_episodes_by_seed"])
         else "Failed", "Counts verified ordinary episodes that executed a previously learned definition. Contribution is tested separately."),
        ("Controlled marginal contribution", "Passed" if d["marginal_contributions"] or e["marginal_contributions"]
         else "Failed", "Requires a newly linked definition to execute and improve correctness or candidate count over the fork control."),
        ("Novel reasoning improvement", "Passed" if sum(d["novel_solved_by_seed"]) > max(
            sum(a["novel_solved_by_seed"]), sum(b["novel_solved_by_seed"])) else "Failed",
         "Compare held-out structures without algebraic overlap with the warmup or training pool."),
        ("Scoped failure recovery", "Passed" if not inspector["scoped_failure"]["first_correct"]
         and inspector["scoped_failure"]["second_correct"] else "Failed",
         "An independently rejected candidate is avoided only for the same problem and observations."),
        ("External gap verification", "Passed" if len(inspector["external_verification"]["compatible_candidates"]) == 1
         else "Failed", "The proposed query is answered by an external benchmark oracle."),
        ("Cross-domain factoring", "Passed" if all(domains["domains"][k]["tokens"] for k in ("logic", "spatial"))
         else "Failed", "Logical and spatial source programs are supplied fixtures."),
        ("Grounded recursive transfer", "Passed" if grounded["status"] == "completed"
         and all(r["correct"] for r in grounded["records"]) else "Failed",
         "A learned recursive definition executes in two supplied semantic roles. Transfer efficiency remains unmeasured."),
        ("Operation parameters", "Passed" if operations.get("correct") and operations.get("restored") else "Failed",
         "Synthesized call compositions were generalized to callable parameters and tested with a new binding."),
        ("Autonomous cross-domain learning", "Deferred", "The ordinary learner currently synthesizes numeric programs only."),
        ("Inspectable execution", "Passed" if bool(inspector["record"]["tree"]) else "Failed",
         "Arithmetic execution records contain nested calls, bindings and primitive operations."),
        ("Neural ranking necessity", "Blocked", "A privileged witness is an upper bound. Exact stream reachability does not prove ranking is the sole bottleneck."),
        ("Concept and Core regressions", "Passed" if tests_ok else "Failed", "Both suites ran without Core changes."),
    ]
    result = {"baseline": "6f4c34b", "workload_hash": tournament["workload_hash"], "gates": [
        {"requirement": g, "status": s, "evidence": v} for g, s, v in gates],
        "summaries": summaries, "novel_tasks": sorted(novel), "baseline_matches": baseline["matches"],
        "identical_recursive_warm_graphs": [s["identical_recursive_warm_graphs"] for s in seeds],
        "exploratory_ablation": {m: {
            "unfamiliar_trials": len(rows),
            "accuracy_gains": sum(not r["control_correct"] for r in rows),
            "fewer_candidates": sum(r["candidate_saving"] > 0 for r in rows),
            "fewer_primitives": sum(r["primitive_saving"] > 0 for r in rows)}
            for m in ("D_autonomous", "E_guided")
            for rows in [[r for r in ablation["rows"] if r["mode"] == m and r["first_occurrence"]]]},
        "hypotheses": {
            "H304": "Supporting" if audit["state"]["max_level"] >= 2 else "Contradictory",
            "H305": "Supporting" if audit["state"]["storage_bytes"] < audit["state"]["unfactored_source_bytes"] else "Contradictory",
            "H306": "Mixed" if any(d["ordinary_prior_call_episodes_by_seed"]) else "Inconclusive",
            "H307": "Supporting" if inspector["scoped_failure"]["second_correct"] else "Inconclusive",
            "H308": "Supporting" if len(inspector["external_verification"]["compatible_candidates"]) == 1 else "Inconclusive",
            "H309": "Supporting" if sum(e["novel_solved_by_seed"]) > sum(d["novel_solved_by_seed"]) else "Inconclusive",
            "H310": "Supporting" if all(domains["domains"][k]["tokens"] for k in ("logic", "spatial")) else "Inconclusive",
            "H311": "Supporting" if inspector["record"]["tree"] else "Inconclusive",
            "H312": "Inconclusive",
            "H313": "Mixed" if d["mean_verified_per_second"] > b["mean_verified_per_second"] else "Inconclusive"},
        "artifacts": ["docs/" + p.name for p in sorted(DOCS.glob("concept_cycle29_*.json"))]}
    (DOCS / "concept_autoresearch_cycle29.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    lines = ["# Cycle 29 · Recursive Intelligence and Autonomous Learning", "",
             "## Findings", "",
             f"The ordinary warmup produced a hierarchy of depth {audit['state']['max_level']}. "
             f"Restored execution checks {'passed' if audit['restored_correct'] else 'failed'}, "
             f"and {audit['reverted']} rewrites were reversed. "
             "The campaign distinguishes recorded source solutions, executable abstractions and demonstrated downstream contributions.", "",
             "## Checkpoint 100", "",
             "| Condition | Distinct verified tasks by seed | Source records | Abstraction counts | Verified tasks/s | Frozen solved | Novel solved |",
             "|---|---|---|---|---:|---|---|"]
    for mode in MODES:
        r = summaries[mode]["100"]
        lines.append(f"| {mode} | {r['verified_distinct_by_seed']} | {r['source_records_by_seed']} | "
                     f"{r['abstractions_by_seed']} | {r['mean_verified_per_second']:.1f} | "
                     f"{r['frozen_solved_by_seed']} | {r['novel_solved_by_seed']} |")
    lines += ["", f"Seeds are 2901, 2902 and 2903. Novel counts use {len(novel)} frozen structures with no detected rational equivalence to the training pool. "
              "The equivalence check is conservative about unsupported expressions and does not prove domain equivalence. "
              "The verified rate counts distinct successful task identities, including the shared warmup, divided by measured learning time. "
              "It is not a rate of independently useful intelligence acquisition.", "",
              "## Ordinary reuse and marginal forks", ""]
    for mode in MODES:
        r = summaries[mode]["100"]
        lines.append(f"- {mode} executed prior definitions in {r['ordinary_prior_call_episodes_by_seed']} verified ordinary episodes. "
                     f"At checkpoint 100, {r['marginal_contributions']} of {r['marginal_trials']} forks demonstrated a linked contribution.")
    lines += ["", "A marginal contribution requires a newly linked definition to execute and improve accuracy or candidate expenditure "
              "against the unchanged fork. A prior call by itself does not establish a causal benefit. "
              "All checkpoint and seed results, including failed forks, are in the tournament artifact.", "",
              "### Exploratory paired ablation", "",
              "After the primary campaign, the same streams were replayed with executed post-warmup definitions "
              "removed from the alternative search. Only first occurrences of problems are counted below. "
              "This is separate from the preregistered marginal test.", "",
              "| Mode | Unfamiliar paired trials | Accuracy gains | Fewer candidates | Fewer primitives |",
              "|---|---:|---:|---:|---:|"]
    for mode, r in result["exploratory_ablation"].items():
        lines.append(f"| {mode} | {r['unfamiliar_trials']} | {r['accuracy_gains']} | "
                     f"{r['fewer_candidates']} | {r['fewer_primitives']} |")
    lines += ["", "Candidate and primitive improvements can overlap and may trade off. "
              "These selected trials do not establish a general learning advantage.", "",
              "## Storage and cost", "",
             f"The complete warm learner occupied {audit['state']['storage_bytes']} bytes, compared with "
              f"{audit['state']['unfactored_source_bytes']} bytes for source-only records with evidence. "
              f"Plain graph encoding occupied {audit['state']['plain_storage_bytes']} bytes. "
              "The graph includes original bodies, evidence, identity metadata, history and reversible rewrites. "
              "These are actual serialized UTF-8 byte counts. Graph factoring can increase storage even when repeated code is shared.", "",
              "The tournament records candidate construction, evaluation, primitive operations, calls, elapsed learning time, "
              "factoring time, index time, verification failures and expanded reasoning depth. "
              "Budget accounting includes inverse probes and production execution. Serialization snapshots and frozen evaluation "
              "are outside the learning clock. Search bookkeeping and graph processing are reflected in elapsed time.", "",
              "| Mode | Mean learning seconds | Mean candidates | Mean primitives | Mean verification failures | Maximum verified frozen depth |",
              "|---|---:|---:|---:|---:|---:|"]
    for mode in MODES:
        r = summaries[mode]["100"]
        states = r["state_metrics"]
        lines.append(f"| {mode} | {mean(s['seconds'] for s in states):.3f} | "
                     f"{mean(s['constructed'] for s in states):.0f} | {mean(s['primitive_execs'] for s in states):.0f} | "
                     f"{mean(s['verification_failures'] for s in states):.1f} | {r['max_frozen_depth']} |")
    lines += ["",
              "## Failure autopsy and Core readiness", ""]
    for row in autopsy["rows"]:
        lines.append(f"- {row['task']} — {row['classification']}. "
                     f"Known primitive witness valid {row['witness_valid']}. Exact bounded stream found it {row['found_exact_in_bounded_stream']}. "
                     f"Normal search solved {row['normal_correct']}, oracle-ranked search solved {row['oracle_ranked_correct']}.")
    lines += ["", "The oracle ranks generated candidates using held-out answers. The exact-stream test separately checks "
              "whether the known witness syntax is reachable under bounded search. A direct witness is also checked. None is autonomous reasoning. "
              "Equivalent paths may exist even when the exact syntax is absent. The evidence does not establish a need for neural ranking.", "",
              "## Domains and inspection", "",
              f"Logical factoring produced {len(domains['domains']['logic']['tokens'])} definitions and spatial factoring produced "
              f"{len(domains['domains']['spatial']['tokens'])}. These tests supplied source programs. "
              "The numeric learner discovers its own programs during ordinary use.", "",
              f"Inspector full trace recorded {inspector['profile']['operations']}. "
              "Timing batches for none, summary and full detail are in the inspector artifact. "
              "Counterfactual replay is labeled separately from the original execution. "
              "The gap query required an external observation. Scoped rejection is limited to the same problem and observations.", "",
              "The grounded experiment executed a learned recursive definition for packaging cost and energy use. "
              "Role mappings, fixed fees and units were supplied. The experiment did not establish automatic semantic binding "
              "or a matched transfer speedup. "
              f"Callable-parameter composition passed held-out execution and restoration {bool(operations.get('correct') and operations.get('restored'))}.", "",
              "## Acceptance gates", "", "| Requirement | Status | Evidence |", "|---|---|---|"]
    lines += [f"| {g} | {s} | {v} |" for g, s, v in gates]
    lines += ["", "## Hypotheses", "", "| Hypothesis | Evidence |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in result["hypotheses"].items()]
    lines += ["", "## Research questions", "",
              "1. Recursive discovery worked on the ordinary warmup and produced two levels.",
              "2. Structural sharing did not reduce total persisted bytes in the warm learner.",
              "3. Verified ordinary problems supplied source programs and triggered factoring.",
              "4. Paired removal found some benefits in the exploratory replay. The primary marginal gate failed.",
              "5. A scoped rejection recovered an ambiguous case after independent verification.",
              "6. A separating query identified an input requiring external evidence.",
              "7. Recursive search improved frozen results over the Cycle 28 comparison. Frozen and novel scores were similar for C, D and E.",
              "8. The factoring code handled supplied logical and spatial programs. Autonomous synthesis remains numeric.",
              "9. Oracle ranking did not improve the bounded stream on the autopsy tasks. Neural guidance remains unproven.",
              "10. Arithmetic execution and dependency traces can be expanded. Full tracing adds overhead.",
              "11. The graph shares the existing expression representation, with additional storage and maintenance costs.",
              "12. Verified-task throughput improved in this synthetic comparison. Useful acquisition throughput remains less certain."]
    lines += ["", "## Architecture audit", "",
              "| Mechanism | Purpose and cost | Decision |", "|---|---|---|",
              "| Structural factoring | Shares typed subprograms and infers literal parameters. Scans the source corpus and checks expansion. | Retain for bounded learning |",
              "| Shared graph and journal | Preserves identities and reversibility. Hashing, evidence and history add bytes. | Retain inspectability, investigate bounded history |",
              "| Linear normalization | Exposes equivalent total arithmetic. Limited to exact linear forms. | Retain with strict error boundaries |",
              "| Goal refinement | Inverts uniquely determined binary goals against a forward bank. Costs inverse probes and misses ambiguous inversions. | Retain as a bounded option |",
              "| Context guidance | Soft ranks previously used definitions. Can favor familiar paths. | Keep experimental until matched gains persist |",
              "| Scoped rejection | Avoids repeating verified failures for identical observations and problem identity. | Retain with narrow scope |",
              "| Gap queries | Selects an input separating hypotheses. Requires independent evidence. | Retain as an explicit request |",
              "| Inspector | Records actual calls and supports labeled replay. Full traces allocate and cost time. | Retain selectable detail |",
              "| Domain adapters | Reuse the graph with existing spatial execution and a small Boolean evaluator. | Retain experiments, defer autonomous cross-domain synthesis |", "",
              "## Remaining bottlenecks", "",
              "Bounded search does not infer arbitrary nonlinear parameters. Source factoring uses syntactic matching after limited normalization. "
              "The numeric search accepts only unary and binary learned calls. Semantic binding and domain-independent source discovery remain incomplete. "
              "The corpus is synthetic and repeated. Timing includes warmup and maintenance but not evaluation. "
              "A valid oracle witness cannot distinguish unavailable candidates from poor ranking in every case. "
              "Core was unchanged.", "",
              "## Reproduction", "", "Run from the repository root with Python 3.10 or newer and Git history containing 6f4c34b.", "",
              "~~~sh", "python3 -m concept.benchmarks.autoresearch_cycle29",
              "python3 -m concept.benchmarks.cycle29_report",
              "python3 -m concept.tokens.cognitive_inspector docs/concept_cycle29_learner_state.json execute --identity warm_affine_ADD_1 --inputs '{\"x\": 2}'",
              "python3 -m unittest discover -s concept/tests",
              "python3 -m unittest discover -s tests", "~~~", "",
              "The runner accepts --part baseline, tournament, diagnostics or tests. "
              "The first run uses a temporary archive of the baseline. "
              "See docs/concept_cognitive_spec.md for portable semantics and docs/concept_cycle29_preregistration.md for the protocol.", "",
              "## Research context", "",
              "- [DreamCoder](https://arxiv.org/abs/2006.08381) studies iterative library learning from solved programs.",
              "- [Stitch](https://arxiv.org/abs/2211.16605) studies corpus-guided abstraction search.",
              "- [ReGAL](https://proceedings.mlr.press/v235/stengel-eskin24a.html) studies program refactoring for reusable abstractions."]
    (DOCS / "concept_cycle29_report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
