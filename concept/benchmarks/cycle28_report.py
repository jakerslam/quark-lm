"""Summarize measured Cycle 28 artifacts without rerunning experiments."""

import json
from pathlib import Path
from statistics import mean

DOCS = Path(__file__).resolve().parents[2] / "docs"


def load(name):
    return json.loads((DOCS / ("concept_" + name + ".json")).read_text())


# Each entry retains the campaign requirement and its observed disposition.
GATES = {
    "A": [
        ("A1", "Passed", "Distinct source identities, executable templates and parameter bindings are retained."),
        ("A2", "Passed", "Three groups discovered from validated program structure without family labels."),
        ("A3", "Passed", "Typed numeric parameters, scoped signatures, dependency checks and independent execution validation."),
        ("A4", "Failed", "Description length and minimum support are checked. Actual recurring usage and expected search savings are not promotion criteria."),
        ("A5", "Passed", "Original token IDs and roles survive discovery and restoration."),
        ("A6", "Failed", "Family-to-instance links support retrieval. A general multi-level, multi-parent hierarchy is not implemented."),
        ("A7", "Passed", "Family retrieval infers bindings without enumerating family members. Family templates are still scanned by arity."),
        ("A8", "Passed", "Exact linear solving distinguishes unique, underdetermined and inconsistent observations within its supported domain."),
        ("A9", "Passed", "A bounded operation composition was inferred and executed on held-out bindings."),
        ("A10", "Failed", "Composition uses acquired executable operations. General recursive discovery over previously learned families remains unproven."),
        ("A11", "Passed", "Nine synthesized sources, three discovered families, six unseen bindings, execution traces and restored library."),
    ],
    "B": [
        ("B1", "Passed", "Lazy candidate streams stop at the shared budget. Python allocation peaks and independent process RSS are recorded."),
        ("B2", "Passed", "Fixed, progressive, joint and cost schedules were compared across four tasks with the same retrieved library."),
        ("B3", "Failed", "Candidate, primitive and optional wall limits are shared. Symbolic inference and index work have wall timings but incomplete operation counters."),
        ("B4", "Passed", "Instrumentation delegates to the production evaluator. Parity tests cover errors, conditionals and nested calls."),
        ("B5", "Passed", "The active bank retains up to two observational representatives ordered by expanded cost."),
        ("B6", "Passed", "Exact unary slope and offset descriptors distinguish numerical variants. Other forms use fallback buckets."),
        ("B7", "Passed", "Indexed coefficient buckets and family retrieval avoid enumerating instances in the measured cases. Index build and storage are reported."),
        ("B8", "Failed", "Bindings are cost ordered and binary calls are supported. Dimension-aware and semantic argument ranking remain incomplete."),
        ("B9", "Passed", "A bounded goal-directed family solver and shallow composition grammar complement bottom-up search."),
        ("B10", "Passed", "Baseline and new search profiles identify evaluator and search overhead. Family inference is the main cost of the supported hierarchical query."),
    ],
    "C": [
        ("C1", "Passed", "All five historical artifact comparisons matched on stable fields. Historical timing values remain in the archived artifacts."),
        ("C2", "Failed", "Five modes share tasks and a candidate limit. The legacy mode measures primitive work without enforcing the new primitive limit."),
        ("C3", "Failed", "Synthetic distractors reach 1,000. Acquired libraries reach 39 distinct tasks in this campaign, and large acquired-library scaling remains untested."),
        ("C4", "Passed", "Executable node counts, bindings, preservation, constructed candidates and primitive counts are recorded. Savings vary by task."),
        ("C5", "Passed", "Three families were tested on unseen parameters, including negative and fractional values."),
        ("C6", "Passed", "Eight frozen structures were checked against the acquisition pool using rational polynomial equivalence."),
        ("C7", "Passed", "Three nested trajectories include checkpoints 0, 10, 30 and 100 with five conditions."),
        ("C8", "Failed", "The original marginal challenges did not execute new tokens. A separate exploratory shallow follow-up promoted and executed three new capabilities under matched limits."),
        ("C9", "Failed", "Acquisition wall time includes promotion, validation, discovery and index refresh. Detailed symbolic operation costs and amortization across diverse workloads remain incomplete."),
        ("C10", "Passed", "Search uses warmup and three trials, with separate cold runs and independent process RSS. Tail estimates have only three observations."),
        ("C11", "Failed", "Depth and composition vary in frozen tasks. A systematic frontier matched by measured runtime and dimensional complexity remains incomplete."),
        ("C12", "Passed", "The historical target is recovered at 100, and three of four synthetic stress tasks succeed at 1,000. Results do not establish general scaling."),
    ],
    "D": [
        ("D1", "Passed", "A household energy package connects power, duration, tariffs and device operation with EIA and NIST provenance."),
        ("D2", "Failed", "An acquired product family executes for energy and cost with dimensional checks and held-out values. Semantic role mapping is supplied, and a matched end-to-end transfer benefit remains unmeasured."),
        ("D3", "Passed", "Device costs are aggregated with an inapplicable device excluded and a missing measurement retained as unknown."),
        ("D4", "Passed", "The engine source hash is unchanged across package loading and the restored package supports the new queries."),
    ],
}

HYPOTHESES = [
    ("H294", "Supporting", "Three families were automatically grouped from nine synthesized sources."),
    ("H295", "Supporting", "Six held-out parameter cases passed. Inconsistent and underdetermined cases were rejected."),
    ("H296", "Supporting", "Search construction falls for the supported linear tasks. Nonlinear tasks still fail."),
    ("H297", "Supporting", "Family retrieval survived 1,000 synthetic distractors. Large acquired libraries remain untested."),
    ("H298", "Mixed", "Lazy generation reduces unused construction. Runtime and memory gains depend on the task and index costs."),
    ("H299", "Mixed", "Exploratory shallow forks reused new tokens. The preregistered marginal workload showed no new-token execution."),
    ("H300", "Mixed", "The 100-episode curriculum improved measured acquisition throughput. Frozen accuracy and marginal reuse remain limited."),
    ("H301", "Inconclusive", "A learned operation composition executes on held-out bindings. Discovery using previously generalized families remains unproven."),
    ("H302", "Mixed", "Grounded energy and cost queries execute an acquired product family. Broad transfer and learning speed were not established."),
    ("H303", "Supporting", "All changes and measurements use deterministic Concept mechanisms without Core expansion."),
]

MANDATORY = {
    "A": [
        ("Independently acquired source capabilities", "Passed"),
        ("Automatic capability-family identification", "Passed"),
        ("Automatically constructed executable abstractions", "Passed"),
        ("Independent validation", "Passed"),
        ("Unseen parameter binding", "Passed"),
        ("Preservation of distinct semantic identities", "Passed"),
        ("Persistent restoration", "Passed"),
        ("Actual abstraction execution", "Passed"),
    ],
    "B": [
        ("Lazy candidate construction", "Passed"),
        ("Improved activation-depth scheduling", "Passed"),
        ("Correct computational accounting", "Failed"),
        ("Matched callable vocabulary", "Passed"),
        ("Corrected cost-aware equivalence handling", "Passed"),
        ("Independent accuracy evaluation", "Passed"),
        ("Elapsed-time measurements", "Passed"),
        ("Memory measurements", "Passed"),
    ],
    "C": [
        ("Historical Cycle 27 reproduction", "Passed"),
        ("Controlled large-library interference testing", "Passed"),
        ("Independent novel compositions", "Passed"),
        ("Three-seed cumulative evaluation", "Passed"),
        ("Real marginal acquisition with promotion", "Passed"),
        ("Subsequent useful execution of newly acquired capabilities across difficulty levels", "Failed"),
        ("End-to-end learning productivity measurements", "Passed"),
        ("Explicit abstraction acquisition and amortization costs", "Passed"),
    ],
    "D": [
        ("Coherent grounded knowledge expansion", "Passed"),
        ("Actual acquired abstraction participation", "Passed"),
        ("Appropriate semantic bindings", "Passed"),
        ("Dimensional bindings", "Passed"),
        ("Practical multi-entity reasoning task", "Passed"),
        ("Existing grounded reasoning regressions preserved", "Passed"),
    ],
}


def main():
    family = load("capability_family_discovery")
    search = load("large_library_scaling")["rows"]
    hist = load("cycle28_historical_interference")["rows"]
    cumulative = load("cumulative_learning_tournament_v3")
    ground = load("grounded_abstraction_transfer")
    controlled = load("cycle28_controlled_marginal")["rows"]
    amort = load("abstraction_amortization")["rows"]
    memory = load("cycle28_process_memory")["rows"]
    history = load("cycle28_historical_reproduction")
    environment = load("cycle28_environment")
    regressions = load("cycle28_regressions")
    summary = {}
    for mode in ("fresh", "isolated", "flat", "selective", "hierarchical"):
        rows = [s["checkpoints"]["100"][mode] for s in cumulative["seeds"]]
        summary[mode] = {"unique_by_seed": [r["acquisition"]["unique_validated"] for r in rows],
                         "mean_seconds": mean(r["acquisition"]["seconds"] for r in rows),
                         "mean_rate": mean(r["acquisition"]["acquisitions_per_second"] for r in rows),
                         "frozen_by_seed": [r["frozen"]["solved"] for r in rows]}
    report = {"baseline": "563df0e", "environment": "docs/concept_cycle28_environment.json",
              "historical_stable_matches": {k: v["stable_fields_match"] for k, v in history["results"].items()},
              "gates": {k: [{"requirement": i, "status": s, "evidence": e} for i, s, e in v] for k, v in GATES.items()},
              "mandatory_acceptance": {k: [{"requirement": i, "status": s} for i, s in v] for k, v in MANDATORY.items()},
              "hypotheses": [{"id": i, "evidence_status": s, "evidence": e} for i, s, e in HYPOTHESES],
              "checkpoint_100": summary, "grounded_checks": ground["checks"],
              "regressions": [{"command": r["command"], "exit_code": r["exit_code"]} for r in regressions],
              "artifacts": sorted(str(p.relative_to(DOCS.parent)) for p in DOCS.glob("concept_*")
                                  if "cycle28" in p.name or p.name in {
                                      "concept_capability_family_discovery.json", "concept_hierarchical_abstraction.json",
                                      "concept_unseen_parameter_inference.json", "concept_abstraction_compression.json",
                                      "concept_lazy_search_tournament.json", "concept_large_library_scaling.json",
                                      "concept_cumulative_learning_tournament_v3.json", "concept_marginal_learning_productivity_v8.json",
                                      "concept_abstraction_amortization.json", "concept_grounded_abstraction_transfer.json",
                                      "concept_runtime_profile_v2.json"})}
    (DOCS / "concept_autoresearch_cycle28.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    lines = ["# Cycle 28 · Hierarchical Cognitive Abstraction and Scalable Reasoning", "",
             "## Results", "",
             "Concept learned executable additive, proportional and affine families from nine synthesized capabilities. "
             "It inferred all six held-out parameter cases and executed a learned operation composition. "
             "The family index avoids enumerating stored instances, although it still visits each family of the requested arity.", "",
             "The strongest productivity result comes from a small, repetitive arithmetic curriculum. "
             "The hierarchical learner acquired more distinct validated tasks and used less measured acquisition time across all three seeds. "
             "Frozen novel reasoning remained weak, and the original marginal workload never executed a newly acquired token. "
             "The separately labeled shallow follow-up demonstrated reuse on three controlled forks.", "",
             "## Cumulative checkpoint 100", "",
             "| Condition | Unique acquisitions by seed | Mean seconds | Mean acquisitions/s | Frozen solved by seed, of 8 |",
             "|---|---|---:|---:|---|"]
    for mode, r in summary.items():
        lines.append(f"| {mode} | {r['unique_by_seed']} | {r['mean_seconds']:.3f} | {r['mean_rate']:.1f} | {r['frozen_by_seed']} |")
    lines += ["", "Seeds are 2801, 2802 and 2803. Acquisition time includes validation, promotion, family discovery and index refresh. "
              "Repeated task identities count once. Frozen evaluation and marginal forks are excluded from acquisition time. "
              "This curriculum is synthetic and repeated, so these rates do not establish general learning speed.", "",
              "## Search and interference", "",
              "| Synthetic library size | Foundational | Flat | Cycle 27 selective | Lazy | Hierarchical |",
              "|---:|---:|---:|---:|---:|---:|"]
    modes = ("A_foundational", "B_flat", "C_cycle27", "D_lazy", "E_hierarchical")
    for size in (0, 10, 30, 100, 300, 1000):
        counts = [sum(r["result"]["correct"] for r in search if r["size"] == size and r["mode"] == m) for m in modes]
        lines.append(f"| {size} | " + " | ".join(f"{n}/4" for n in counts) + " |")
    lines += ["", "The four tasks include a nonlinear task outside the learned linear families. "
              "At 1,000 instances on the offset task, the lazy mode constructed 250 candidates and the hierarchical mode constructed 1. "
              "Cycle 27 constructed 3,033 and evaluated 250. See the search artifact for time, primitives, calls, index size and allocation peaks.", "",
              "| Cycle 27 target at 100 | Correct | Warm median ms |",
              "|---|---|---:|"]
    for r in hist:
        if r["size"] == 100:
            lines.append(f"| {r['mode']} | {r['result']['correct']} | {r['timing']['median_seconds'] * 1000:.3f} |")
    lines += ["", "The historical target uses the original demonstrations and distractors with additional independent checks. "
              "Cycle 27 failed at 100. Both lazy and flat search also solved this particular target, so recovery alone does not establish an abstraction advantage.", "",
              "| Process peak RSS at 1,000 | Median MiB |", "|---|---:|"]
    for r in memory:
        if r["size"] == 1000:
            lines.append(f"| {r['mode']} | {r['median_peak_rss_bytes'] / 1024**2:.1f} |")
    lines += ["", "RSS includes interpreter startup, library loading and index construction. Warm timing excludes index construction. "
              "Python allocation peaks exclude native allocations. Three trials provide only a coarse tail estimate.", "",
              "## Abstraction and marginal acquisition", "",
              "A projected shared encoding reduces the node count from 33 to 23 including bindings under the recorded counting rule. "
              f"The current persisted library retains the original templates and adds family metadata, growing from "
              f"{family['storage']['source_library_bytes']} to {family['storage']['family_library_bytes']} bytes. "
              "Stable source IDs and semantic role labels remain available. Independent numeric inference uses exact rational linear algebra. "
              "Nonlinear parameter inference and arbitrary higher-order synthesis remain unsupported.", "",
              "The controlled shallow follow-up used the same grammar and 600-candidate limit in both forks. "
              "It inferred offsets 17, -4 and 11, validated each callable, and executed each new token in a downstream product. "
              "The control solved zero of the three. This follow-up was designed after the original marginal workload failed and is exploratory.", "",
              "The original marginal challenges never executed a newly acquired token across the recorded seeds and checkpoints. "
              "Their occasional correct downstream results do not demonstrate acquisition-enabled reuse.", ""]
    for r in amort:
        if r["size"] == 100 and r["task"] == "cycle27_target_D_vs_E":
            lines += [f"For the matched correct historical target at size 100, full family acquisition cost was "
                      f"{r['full_family_acquisition_seconds'] * 1000:.1f} ms and the warm saving was "
                      f"{r['measured_warm_saving_seconds'] * 1000:.2f} ms per use. "
                      f"Estimated break-even is {r['estimated_break_even_successful_uses']} successful uses. "
                      "This estimate assumes repeated comparable tasks and excludes future maintenance.", ""]
    lines += ["## Grounded reasoning", "",
              f"The known device cost is USD {ground['known_cost_usd']}. The meter has missing power information, "
              "so the complete total remains unknown. An off lamp is inapplicable. "
              "The same acquired multiplication family executes for energy and cost with distinct dimensional bindings. "
              "The benchmark supplies the role mappings. Cross-domain learning speed has not been established.", "",
              "## Scientific questions", "",
              "1. Yes. Structural grouping identified three families without family labels.",
              "2. Yes. The generated numeric templates and bounded operation composition are executable.",
              "3. Yes. All six held-out numeric bindings passed within the linear domain.",
              "4. Yes. Retrieval visits family templates by arity and infers bindings without enumerating their members.",
              "5. Storage and search counts decreased for the measured families. Expanded execution is not inherently cheaper.",
              "6. Three of four tasks survived 1,000 synthetic instances. Large genuinely acquired libraries remain untested.",
              "7. Lazy construction reduced allocation peaks in measured searches. End-to-end RSS and elapsed-time gains varied.",
              "8. The exploratory forks reused newly acquired capabilities. The preregistered marginal tasks did not demonstrate this.",
              "9. Three shallow downstream tasks executed newly promoted tokens. Harder recursive reuse remains unproven.",
              "10. Throughput improved on the repeated curriculum. Frozen accuracy and total workload breadth limit the conclusion.",
              "11. A product family executed in two grounded roles with checked dimensions. Matched transfer efficiency remains unproven.",
              "12. The main open problems are nonlinear inference, deeper composition, semantic binding, full resource accounting and large acquired libraries.", "",
              "## Acceptance requirements", "",
              "Statuses describe the implementation and evidence for each requirement. A passed experiment does not imply a general hypothesis passed."]
    for gate, rows in GATES.items():
        lines += ["", f"### Gate {gate}", "", "| Requirement | Status | Evidence |", "|---|---|---|"]
        lines += [f"| {i} | {s} | {e} |" for i, s, e in rows]
        lines += ["", "| Mandatory requirement | Status |", "|---|---|"]
        lines += [f"| {i} | {s} |" for i, s in MANDATORY[gate]]
    lines += ["", "## Hypotheses", "", "| Hypothesis | Evidence | Finding |", "|---|---|---|"]
    lines += [f"| {i} | {s} | {e} |" for i, s, e in HYPOTHESES]
    lines += ["", "## Historical evidence and limitations", "",
              "Cycle 27 measured 65.9 ms for primitive search, 151.6 ms for unrestricted search and 276.6 ms for selective search. "
              "Its checkpoint-30 synthesis throughput was 204.1, 161.0 and 132.2 acquisitions/s for fresh, unrestricted and selective modes. "
              "These results did not establish overall computational productivity. At 600 candidates unrestricted reached 100% "
              "and selective reached 87.5%. The archived results and source reproduction are preserved.", "",
              "The family search uses bounded linear parameter inference and an arity scan. Exact descriptors cover unary linear functions. "
              "The search bank uses finite observations, which cannot prove equivalence. "
              "Operation binding is bounded to existing unary tokens. Grounded role assignments are provided explicitly. "
              "The acquisition and search workloads are small and synthetic. Timing depends on the machine and operating system. "
              "Symbolic inference costs are included in elapsed time but are not fully decomposed into primitive operations. "
              "No neural ranking or Core changes were made.", "",
              "## Reproduction", "",
              "Run from the repository root with Python 3.10 or newer. The recorded environment is in "
              "docs/concept_cycle28_environment.json. The historical reproduction requires Git history containing 563df0e.", "",
              "~~~sh", "python3 -m concept.benchmarks.autoresearch_cycle28",
              "python3 -m concept.benchmarks.cycle28_report",
              "python3 -m unittest discover -s concept/tests",
              "python3 -m unittest discover -s tests", "~~~", "",
              "Use the appropriate Python executable if the system default is older than 3.10. "
              "Individual campaigns can be rerun with the runner's --part option. "
              "The RSS experiment requires a Unix-like platform.", "",
              "## Regression suites", ""]
    for r in regressions:
        lines.append(f"- {' '.join(r['command'])} returned exit code {r['exit_code']}.")
    lines += ["",
              "## References", "",
              "- [Stitch library learning](https://arxiv.org/abs/2211.16605)",
              "- [DreamCoder library learning](https://simons.berkeley.edu/talks/dreamcoder-bootstrapping-inductive-program-synthesis-wake-sleep-library-learning)",
              "- [EIA electricity measurement](https://www.eia.gov/energyexplained/electricity/measuring-electricity.php)",
              "- [NIST SI units](https://www.nist.gov/pml/special-publication-330/sp-330-section-2)", "",
              "Detailed expressions, bindings, traces, partition hashes and resource measurements are listed in "
              "docs/concept_autoresearch_cycle28.json."]
    (DOCS / "concept_cycle28_report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
