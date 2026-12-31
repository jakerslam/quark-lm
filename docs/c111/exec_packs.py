"""Cycle 111 — Executable Portable Law Packs (`exec_laws_pack.json`).

Replaces Cycle 110's metadata-only Python-compiled laws with pure portable JSON AST
definitions evaluated directly by `ExecLibrary` (zero domain-specific Python compiler!).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from exec_lib import ExecLibrary

HERE = Path(__file__).resolve().parent
EXEC_LAWS_PATH = HERE / "exec_laws_pack.json"


def build_exec_law_records() -> list[dict[str, Any]]:
    """7 migrated executable domain laws + 3 shared helpers (100% pure JSON data!)."""
    return [
        {
            "id": "math.id_int",
            "version": 1,
            "status": "supplied_checked",
            "provenance_class": "supplied_foundational",
            "inputs": [[-64, 64]],
            "input_units": ["1"],
            "output_type": "int",
            "output_unit": "1",
            "dependencies": [],
            "body": ["kernel", "id", ["arg", 0]],
            "evidence": [[[3], 3], [[-2], -2], [[0], 0]],
            "verification": {"method": "exhaustive_finite", "checked_cases": 129, "scope_complete": True},
        },
        {
            "id": "math.mul_pair",
            "version": 1,
            "status": "supplied_checked",
            "provenance_class": "supplied_foundational",
            "inputs": [[-32, 32], [-32, 32]],
            "input_units": ["1", "1"],
            "output_type": "int",
            "output_unit": "1",
            "dependencies": [],
            "body": ["kernel", "mul", ["arg", 0], ["arg", 1]],
            "evidence": [[[2, 3], 6], [[-2, 4], -8], [[0, 5], 0]],
            "verification": {"method": "exhaustive_finite", "checked_cases": 4225, "scope_complete": True},
        },
        {
            "id": "math.abs_int",
            "version": 1,
            "status": "supplied_checked",
            "provenance_class": "supplied_practical",
            "inputs": [[-64, 64]],
            "input_units": ["m"],
            "output_type": "int",
            "output_unit": "m",
            "dependencies": [],
            "body": ["if", ["kernel", "le", ["literal", 0], ["arg", 0]], ["arg", 0], ["kernel", "sub", ["literal", 0], ["arg", 0]]],
            "evidence": [[[-4], 4], [[4], 4], [[0], 0]],
            "verification": {"method": "exhaustive_finite", "checked_cases": 129, "scope_complete": True},
        },
        # 1. Affine scaled difference: w * (x - c)
        {
            "id": "law.affine_diff",
            "version": 1,
            "status": "supplied_checked",
            "provenance_class": "supplied_domain_law",
            "inputs": [[-16, 16], [-16, 16], [-16, 16]],
            "input_units": ["1", "m", "m"],
            "output_type": "int",
            "output_unit": "m",
            "dependencies": [],
            "body": ["kernel", "mul", ["arg", 0], ["kernel", "sub", ["arg", 1], ["arg", 2]]],
            "evidence": [[[3, 5, 2], 9], [[2, -1, 1], -4], [[4, 2, 2], 0]],
            "verification": {"method": "finite_spot_check", "checked_cases": 3, "scope_complete": False},
        },
        # 2. Spatial clearance: |x - c| <= r
        {
            "id": "law.spatial_clearance",
            "version": 1,
            "status": "supplied_checked",
            "provenance_class": "supplied_domain_law",
            "inputs": [[-16, 16], [-16, 16], [0, 16]],
            "input_units": ["m", "m", "m"],
            "output_type": "bool",
            "output_unit": "bool",
            "dependencies": ["math.abs_int"],
            "body": ["kernel", "le", ["call", "math.abs_int", ["kernel", "sub", ["arg", 0], ["arg", 1]]], ["arg", 2]],
            "evidence": [[[-2, 0, 2], True], [[3, 0, 2], False], [[1, 3, 2], True]],
            "verification": {"method": "finite_spot_check", "checked_cases": 3, "scope_complete": False},
        },
        # 3. Signed mechanical moment: F * (x - p)
        {
            "id": "law.signed_moment",
            "version": 1,
            "status": "supplied_checked",
            "provenance_class": "supplied_domain_law",
            "inputs": [[1, 16], [-16, 16], [-16, 16]],
            "input_units": ["N", "m", "m"],
            "output_type": "int",
            "output_unit": "N*m",
            "dependencies": [],
            "body": ["kernel", "mul", ["arg", 0], ["kernel", "sub", ["arg", 1], ["arg", 2]]],
            "evidence": [[[3, -2, 1], -9], [[4, 2, -1], 12], [[2, 1, 1], 0]],
            "verification": {"method": "finite_spot_check", "checked_cases": 3, "scope_complete": False},
        },
        # 4. Mechanical equilibrium: fold_add(law.signed_moment, [F_vec, x_vec], [p]) == 0
        {
            "id": "law.mech_equilibrium",
            "version": 1,
            "status": "supplied_checked",
            "provenance_class": "supplied_domain_law",
            "inputs": [{"vec": [1, 16], "len": [1, 16]}, {"vec": [-16, 16], "len": [1, 16]}, [-16, 16]],
            "input_units": ["vec[N]", "vec[m]", "m"],
            "output_type": "bool",
            "output_unit": "bool",
            "dependencies": ["law.signed_moment"],
            "body": ["kernel", "eq", ["fold_add", "law.signed_moment", [["arg", 0], ["arg", 1]], [["arg", 2]]], ["literal", 0]],
            "evidence": [[[[2, 2], [-1, 1], 0], True], [[[2, 1], [-1, 1], 0], False], [[[3, 1], [0, 4], 1], True]],
            "verification": {"method": "finite_spot_check", "checked_cases": 3, "scope_complete": False},
        },
        # 5. Additive resource / scheduling budget: fold_add(math.mul_pair, [w_vec, a_vec], []) <= B
        {
            "id": "law.additive_budget",
            "version": 1,
            "status": "supplied_checked",
            "provenance_class": "supplied_domain_law",
            "inputs": [{"vec": [0, 32], "len": [1, 16]}, {"vec": [0, 32], "len": [1, 16]}, [0, 128]],
            "input_units": ["vec[rate]", "vec[qty]", "cap"],
            "output_type": "bool",
            "output_unit": "bool",
            "dependencies": ["math.mul_pair"],
            "body": ["kernel", "le", ["fold_add", "math.mul_pair", [["arg", 0], ["arg", 1]], []], ["arg", 2]],
            "evidence": [[[[1, 2], [1, 1], 3], True], [[[1, 2], [2, 2], 3], False]],
            "verification": {"method": "finite_spot_check", "checked_cases": 2, "scope_complete": False},
        },
        # 6. DC Electrical Ohm + KCL laws (pure executable JSON!)
        {
            "id": "law.ohm_law",
            "version": 1,
            "status": "supplied_checked",
            "provenance_class": "supplied_domain_law",
            "inputs": [[0, 64], [0, 16], [0, 16]],
            "input_units": ["V", "A", "ohm"],
            "output_type": "bool",
            "output_unit": "bool",
            "dependencies": [],
            "body": ["kernel", "eq", ["arg", 0], ["kernel", "mul", ["arg", 1], ["arg", 2]]],
            "evidence": [[[6, 2, 3], True], [[5, 2, 3], False], [[0, 4, 0], True]],
            "verification": {"method": "finite_spot_check", "checked_cases": 3, "scope_complete": False},
        },
        {
            "id": "law.kcl_balance",
            "version": 1,
            "status": "supplied_checked",
            "provenance_class": "supplied_domain_law",
            "inputs": [{"vec": [0, 64], "len": [1, 16]}, {"vec": [0, 64], "len": [1, 16]}],
            "input_units": ["vec[A]", "vec[A]"],
            "output_type": "bool",
            "output_unit": "bool",
            "dependencies": ["math.id_int"],
            "body": [
                "kernel", "eq",
                ["fold_add", "math.id_int", [["arg", 0]], []],
                ["fold_add", "math.id_int", [["arg", 1]], []],
            ],
            "evidence": [[[[3, 2], [5]], True], [[[3, 1], [5]], False]],
            "verification": {"method": "finite_spot_check", "checked_cases": 2, "scope_complete": False},
        },
    ]


def write_and_verify_exec_laws() -> ExecLibrary:
    recs = build_exec_law_records()
    EXEC_LAWS_PATH.write_text(json.dumps(recs, indent=2) + "\n")
    lib = ExecLibrary()
    lib.import_records(json.loads(EXEC_LAWS_PATH.read_text()))
    return lib


if __name__ == "__main__":
    lib = write_and_verify_exec_laws()
    print(f"Wrote and verified {len(lib.records)} executable records in {EXEC_LAWS_PATH}")
