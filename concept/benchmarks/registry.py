"""Permanent versioned Quark Concept benchmark registry (AutoResearch)."""

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class BenchmarkSpec:
    benchmark_id: str
    version: str
    tier: int
    capability: str
    module: str
    oracle_type: str
    ood_axis: str
    metrics: tuple[str, ...]
    status: str
    repro_command: str


BENCHMARK_SPECS: tuple[BenchmarkSpec, ...] = (
    BenchmarkSpec(
        benchmark_id="tier0.invariants",
        version="1.0",
        tier=0,
        capability="correctness_invariants",
        module="concept/tests/test_concept.py",
        oracle_type="deterministic_unit_assertions",
        ood_axis="n/a",
        metrics=("pass_rate",),
        status="active",
        repro_command="python3 -m unittest discover -s concept/tests -v",
    ),
    BenchmarkSpec(
        benchmark_id="tier1.binding_fortified",
        version="4.0",
        tier=1,
        capability="role_bound_matching",
        module="concept/environments/fortified.py",
        oracle_type="exact_binding_oracle",
        ood_axis="unseen_combo,entity_count_2_128,query_arity_1_8",
        metrics=("accuracy", "pos_ratio", "train_eval_overlap", "params"),
        status="active",
        repro_command="python3 -m concept.evaluation.genesis_iii_1",
    ),
    BenchmarkSpec(
        benchmark_id="tier1.rule_functional",
        version="1.0",
        tier=1,
        capability="learnable_logical_rules",
        module="concept/environments/rule_families.py",
        oracle_type="exhaustive_finite_domain_64",
        ood_axis="held_out_states,non_linear_xor,dnf,exception",
        metrics=("neural_acc", "extracted_acc", "exact_equiv", "counterexamples"),
        status="active",
        repro_command="python3 -m concept.evaluation.genesis_iii_1",
    ),
    BenchmarkSpec(
        benchmark_id="tier1.primitive_repr",
        version="1.0",
        tier=1,
        capability="primitive_representation_efficiency",
        module="concept/benchmarks/autoresearch_cycle1.py",
        oracle_type="exact_binding_and_rule_oracles",
        ood_axis="unseen_combo,randomized_hierarchy_control",
        metrics=("iid_acc", "ood_acc", "params", "storage_bytes"),
        status="active",
        repro_command="python3 -m concept.benchmarks.autoresearch_cycle1",
    ),
    BenchmarkSpec(
        benchmark_id="tier2.integrated_scene",
        version="1.0",
        tier=2,
        capability="binding_routing_rule_cooperation",
        module="concept/environments/integrated_scene.py",
        oracle_type="exact_integrated_oracle",
        ood_axis="unseen_shape_material,directed_distractors",
        metrics=("iid_acc", "ood_acc", "executed_messages", "ablation_drops"),
        status="active",
        repro_command="python3 -m concept.evaluation.genesis_iii_1",
    ),
    BenchmarkSpec(
        benchmark_id="tier3.multihop_depth",
        version="1.0",
        tier=3,
        capability="recursive_reachability_halting",
        module="concept/environments/multihop.py",
        oracle_type="exact_bfs_oracle",
        ood_axis="depth_4_8,stress_9_16,three_class_unprovable",
        metrics=("accuracy", "mean_hops", "class_balance"),
        status="active",
        repro_command="python3 -m concept.evaluation.genesis_iii_1",
    ),
    BenchmarkSpec(
        benchmark_id="tier3.sparse_execution",
        version="2.0",
        tier=3,
        capability="genuine_sparse_contextual_execution",
        module="concept/connectivity/sparse_exec.py",
        oracle_type="forward_hook_vector_count_and_dense_ref",
        ood_axis="graph_size_100_10000,fixed_active_budget",
        metrics=("hook_vectors", "max_diff", "median_ms", "p90_ms", "speedup"),
        status="active",
        repro_command="python3 -m concept.benchmarks.autoresearch_cycle1",
    ),
    BenchmarkSpec(
        benchmark_id="tier5.targeted_learning",
        version="1.0",
        tier=5,
        capability="active_information_gain_acquisition",
        module="concept/environments/rule_families.py",
        oracle_type="version_space_identifiability",
        ood_axis="unique_observations_k_4_32",
        metrics=("mean_domain_acc", "identifiable_rate"),
        status="active",
        repro_command="python3 -m concept.evaluation.genesis_iii_1",
    ),
)


def export_benchmark_registry() -> dict:
    return {
        "schema_version": 1,
        "benchmarks": [asdict(b) for b in BENCHMARK_SPECS],
    }
