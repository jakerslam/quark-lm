# Quark Concept — Knowledge Package Format (Schema v1)

Declarative pure-JSON format persisted by `MultiDomainKnowledgeEngine.save_package()` / `load_package()` in `concept/world/knowledge_engine.py`. Restores complete grounded reasoning in a fresh Python process with **zero PyTorch** and **zero manual principle reconstruction**.

```json
{
  "schema_version": 1,
  "tokens": [{ "immutable_id": "tok:...", "template": {...}, "param_names": [...], "dependencies": [...] }],
  "principles": [{
    "principle_id": "pr:...",
    "domain": "chemistry | economics | electricity | physics | everyday",
    "output_name": "...",
    "output_unit": "...",
    "inputs": [{ "name": "...", "unit": "...", "rel_via": null }],
    "token_id": "tok:...",
    "expr": null,
    "conditions": [["volume", ">0"]],
    "epistemic_status": "supplied_principle | acquired_validated",
    "cost": 1
  }],
  "entities": { "ENTITY_ID": { "prop": { "value": "num/den", "unit": "...", "status": "..." } } },
  "relations": [{ "s": "CUP_01", "p": "contains", "o": "WATER_01" }]
}
```
