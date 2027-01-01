# Canonical synthetic Concept model

[Manifest](manifest.json) · [Cycle 114 evidence and playbook](../../c114/README.md)

This experimental model is loaded from independent domain packs. Its formulas use declared input and output quantities, explicitly referenced dependencies and a small practical host vocabulary. Definitions contain bounded evidence, scope and provenance. Former-format knowledge remains accessible at the source paths in the manifest under native validation. It is separate from the new typed recipe runtime.

From this directory:

```sh
python model.py inspect
python model.py inspect electrical
python model.py export electrical.parallel electrical.current
python model.py solve ../../c114/delivery-example.json
```

Use `Model(json.loads(exported_text))` to restore an exported closure. Standalone packs load their dependency closures. `build.py` is the source generator for the existing JSON data. A problem specifies typed facts, named invocation steps and output goals. A fact is a pair of a quantity tag and value. Exact fractions may use an object with a `fraction` pair. Duplicate producers, incompatible bindings and cyclic reachable recipes are rejected. Unknown referenced facts yield an unknown status. An unreachable route is a legitimate route output and blocks a later request for its duration. Traces record evaluated values. External checks establish verification.

The recipe format describes a preformulated problem. It has no implicit unit conversions, dynamic solver dispatch, alternative producers, generalized theorem prover or automatic authority for supplied facts. Legacy scopes and present SI scopes are distinct.
