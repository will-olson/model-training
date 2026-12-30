# Independent Checker API (`generators.audit_independent.api`)

**Roadmap:** `N4 | KR1.2`  
**API Version:** `1.1.0`  
**Dependencies:** Pure Python standard library only (`ast`, `dataclasses`, `decimal`, `json`, `re`, `sqlite3`, `typing`). Zero network calls, zero third-party packages.

## Purpose
Provides an independent, spec-derived second-opinion oracle for `will-olson/model-training` synthetic datasets. Every checker derives the expected label directly from the prompt/context and versioned YAML spec—never by importing or inspecting generator or first-party audit code.

## Interface

```python
from generators.audit_independent.api import (
    API_VERSION,
    CHECKER_REGISTRY,
    CheckResult,
    SPEC_PINS,
    rederive,
)

result: CheckResult = rederive(family="vespera_doc_to_json", row=row_dict)
# CheckResult(
#   family="vespera_doc_to_json",
#   derived_label={...} | str | None,
#   agrees=True | False,
#   reason="ok" | "<diagnostic reason>",
#   rule_ids=("fiscal_calendar", "region:EMEA", "rounding:integer_floor"),
#   spec_sha256="6ef1270c...",
# )
```

### Return Contract
- `derived_label`: Re-derived canonical target object/string, or `None` when the label cannot be derived from the row (with a diagnostic explanation in `reason`).
- `agrees`: `bool` indicating whether the row's `target` matches `derived_label` (or passes exact execution/grounding verification for `sql_challenge`, `api_snippets`, `lecture_advisor`, `reconciliation_messy`, `tool_router`).
- `rule_ids`: Tuple of spec rule IDs applied.
- `spec_sha256`: SHA-256 of the pinned spec YAML when applicable.
- Calling `rederive()` with an unknown family raises `KeyError`.

## Registered Families (10)
1. `vespera_doc_to_json`
2. `kestrel_reconcile`
3. `vespera_tools`
4. `vespera_support`
5. `support_escalation`
6. `lecture_advisor`
7. `reconciliation_messy`
8. `api_snippets`
9. `tool_router`
10. `sql_challenge`

## Pinned Spec SHA-256 (`SPEC_PINS`)
| Family | Spec File (v3.0) | SHA-256 |
|---|---|---|
| `vespera_doc_to_json` | `generators/rule_specs/doc_schema_v2.yaml` | `6ef1270c500fb23e56411ee360f5a56c799faa9712684bde3f5c27e4f5a898af` |
| `vespera_tools` | `generators/rule_specs/private_tool_catalog_v2.yaml` | `d03e5436aa2f3c49de921b7d9af24279f8cd7e37e0e13e14b4af26a8c6b9ef0b` |
| `kestrel_reconcile` | `generators/rule_specs/reconcile_house_rules_v2.yaml` | `bd1005333f0a91faa6983cc8abc1bc54e85ca38695dba28b3a3880a45c1e8543` |
| `vespera_support` / `support_escalation` | `generators/rule_specs/support_policy_v2.yaml` | `c7470e9c9f522c03dd87c49dafb33559dbd323d807b6bb36f70acfd84d476ea1` |
| `api_snippets` | `generators/rule_specs/internal_sdk_v2.yaml` | `6a3ca4e320a866ba9f3d9ccbe5b6aafedf1c883c93df21270a5a8f77ebcd0138` |

## Tests
```bash
uv run --frozen --extra dev pytest -q generators/audit_independent/
```
Verifies API versioning, registry completeness, unknown-family `KeyError`, and that all **600 independent gold rows** (60 per family across 10 families in `trial/20261230/audit/gold/*.jsonl`) re-derive 100% to their gold labels.

---

## Strong Baselines & Truncation Check (`generators.audit_independent.baselines`)

**Roadmap:** `N5 | KR1.3`  
**Version:** `1.0.0` (pure Python stdlib; callable by `gold_gate`)

```python
from generators.audit_independent.baselines import STRONG_BASELINE_REGISTRY, run_strong_baseline
res = run_strong_baseline("kestrel_reconcile", rows)
# {"family": ..., "baseline": ..., "accuracy": 1.0, "correct": 300, "n": 300, "fails_70_bar": True, "preds": [...]}
```

### Registered Strong Baselines (10)
- `kestrel_reconcile` — spec solver
- `vespera_doc_to_json` — spec regex
- `vespera_tools` — spec phrase & natural-language horizon table
- `vespera_support`, `support_escalation` — spec keyword classifier
- `purchase_orders`, `payroll_stubs`, `insurance_claims`, `medical_billing` — multimodal regex extraction
- `shipping_manifests` — prompt truncation & container-row grounding check (`truncated_count`, `truncated_ids`, `fails_grounding_gate`)


---

## Retrieval Baseline (`generators/audit_independent/retrieval_baseline.py`)

**Roadmap:** `N5 | KR1.3`

```bash
python3 generators/audit_independent/retrieval_baseline.py <train_eval.jsonl> <challenge.jsonl> [--exact] [--train-only]
```

The Python function `run_nn_retrieval(train_path, eval_path, n=3, max_eval=2000, exact=False, train_only=False)` predicts the target of the word n-gram nearest neighbor by Jaccard similarity. By default it uses every row of a separate corpus file, including selection/eval rows, and searches at most 50 indexed candidates. `exact=True` searches all corpus rows; `train_only=True` excludes non-training rows. Candidate ties prefer earlier corpus rows, and equal similarities choose the earliest retained corpus row.

## QUEUE-001 Reproduction

**Roadmap:** `N5 | KR1.3`

```bash
python3 generators/audit_independent/repro_queue001.py
```

Reproduces the `f1e2ac2` queue failures and, when present, checks the standalone replacement commands. Requires Linux `bwrap` and the existing `/workspace/mt-run` checkout and virtual environment. Runs offline with temporary prediction files.

---

## Supplemental surface baselines (`N5 | KR1.3`)

`python3 generators/audit_independent/surface_baselines.py <out-directory>` measures the seven extraction and tool-routing shortcuts after normalizing the wording introduced at `fa7bfa0`. It is separate from the original baseline registry.
