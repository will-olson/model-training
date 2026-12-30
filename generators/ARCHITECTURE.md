# Gold-Standard Synthetic Data Architecture (`generators/`)

**Principle:** Quality, grounding, and fidelity to the gold standard outrank raw volume. Every dataset row must be relationally consistent, solved exclusively from a machine-readable spec, rendered across diverse natural-language surface forms with split-disjoint compositional holdouts, and gated before entering `train_eval.jsonl` or `queue.json`.

## 1. Spec as Single Source of Truth (`generators/rule_specs/*.yaml` + `generators/spec_lint.py`)
- Every private-knowledge family has one machine-readable YAML spec declaring:
  - `version`, `family`, `recipe`, `rounding_rule`, `precedence_rules`, `tie_rules`, `enumerated_tools` / `enumerated_fields`, and structured rule tables.
  - Human-readable summary prose (`generated_prose`) is **mechanically generated** from the YAML tables by `generators/spec_lint.py --sync`. Hand-written prose is forbidden so prose/table counts and names can never drift.
  - `generators/spec_lint.py` fails hard on any count, key, or name mismatch.

## 2. World -> Solve -> Render Pipeline (`generators/gold_core/`)
1. **World (`world.py`):** Deterministically samples a relationally consistent world using seeded Faker + RNG (entities, accounts, invoices, ledgers, tickets, dates, amounts, difficulty tier `easy | medium | hard`, and compositional split assignment).
2. **Solve (`solver.py`):** Reference solver reads **only** the YAML spec and the world state, outputting:
   - `target`: canonical strict JSON string
   - `dependencies`: explicit list of grounding facts used by the solver (IDs, amounts, dates, cues)
   - `uniqueness_ok`: boolean confirming exactly one valid answer under the spec (no ambiguous ties)
3. **Render (`render.py`):** Renders each world into varied surface forms (`email`, `chat`, `free_prose`, `semi_structured`, `table_note`, or PDF) using:
   - Split-disjoint paraphrase banks (`train` vs `selection` vs `challenge`)
   - Compositional held-out splits: `challenge` holds out unseen combinations of conditions, surface forms, and paraphrases
   - Field-name and field-order variation, realistic distractors, and contradicting-but-overridden fields (e.g., an earlier line superseded by an explicit correction)
   - Seeded noise that **explicitly protects** all label-bearing tokens, IDs, amounts, and allowed tool names

## 3. Per-Row Gold Gates & Quarantine (`generators/gold_core/gates.py`)
Every candidate row is checked; failing rows are written to `out/<family>/quarantine/rejected.jsonl` with an explicit `reason` (never silently dropped):
- **(a) Grounding:** Dependency tracing verifies every fact in `dependencies` appears in the rendered prompt.
- **(b) Uniqueness:** Solver confirms `uniqueness_ok == True`.
- **(c) Independent Re-derivation:** Second-opinion checker re-derives the target independently from world + spec (and cross-checks against `/workspace/mt-audit/generators/audit_independent/`).
- **(d) Schema Validation:** `uv run train data validate --recipe <recipe> --dataset <path> --method lora --json` must return `valid: true`.

## 4. Per-Family Shortcut Suite (Hard Gate: ALL < 70% on `challenge.jsonl`)
A family **FAILS** if any of the 5 deterministic baselines achieves `>= 0.70` exact match on `challenge.jsonl`:
1. `regex_template_baseline` (spec-aware regex/template extractor)
2. `nn_ngram_3_retrieval` (word 3-gram Jaccard nearest-neighbor retrieval from train)
3. `baselines_py_rule` (repo `baselines.py` rule baseline where applicable)
4. `majority_baseline`
5. `empty_baseline`

## 5. Gold Anchors, Distribution Match & Per-Row Provenance
- Each migrated family emits `gold_anchor_60.jsonl` (60 hand-verifiable rows stratified across difficulty tiers and rule branches for NZChiefy's row-by-row review).
- Distribution-match stats compare synthetic `train`/`challenge` against `gold_anchor_60.jsonl` (prompt length p50/p90, label total-variation distance TVD, difficulty mix).
- Per-row provenance is written to `provenance.jsonl` (seed, spec version, spec SHA-256, generator version, difficulty, surface form, gate results) alongside `manifest.json` (file SHA-256s), keeping `train_eval.jsonl` strictly within `train data validate`'s allowed columns.

## 6. One-Command Gate Runner
```bash
uv run --with-requirements generators/requirements.txt python -m generators.gold_gate --family <family>
uv run --with-requirements generators/requirements.txt python -m generators.gold_gate --all
```
Writes `trial/20261230/QUALITY_REPORT.md` (and `.json`) with a PASS/FAIL table. `trial/20261230/queue.json` may only mark a job READY if its family PASSES `gold_gate`; all other jobs are marked `HOLD` with the exact failing gate reason.

## 7. Why vespera_support passes the strict bar

`vespera_support` passes because its labels come from many interacting policy clauses applied to free-text customer situations, not from a field the prompt states outright.

The hidden world state selects an event, and `solve_vespera_support` maps that event through `support_policy_v2.yaml` to category, priority, queue, SLA, and human-review. The renderer then describes the situation in free text. Challenge wording is split-disjoint from train wording, so a keyword or nearest-neighbor retrieval shortcut often lands on the wrong clause. Security, VIP, federal, billing, sales, access, and bug clauses interact through priority and override rules. No single surface phrase is the label.

The independent support checker only verifies that the target tuple is in the policy enum. Prompt-to-label consistency is checked against provenance `rule_id`, which records the hidden event the generator solved. That is why a support-style family can keep gold agreement without exposing the deciding state as a labeled field.

The seven structured-extraction families are different. Their targets are re-derivable from the prompt, which the agreement and grounding gates require, and under the strict bar a fixed computation from the prompt must not produce them. They stay HOLD and are eval-only structured-extraction families.

## 8. New policy-judgment candidates

Three families follow the support pattern. Each label is solved from hidden world state through a private rule spec, and the prompt renders a free-text situation without naming the decision.

- `kestrel_refund_adjudication`: `generators/rule_specs/kestrel_refund_policy_v1.yaml`
- `vespera_access_approval`: `generators/rule_specs/vespera_access_policy_v1.yaml`
- `insurance_claim_triage`: `generators/rule_specs/insurance_triage_policy_v1.yaml`

Gold agreement for these families re-solves the hidden state in `hidden_state.jsonl`. The prompt does not expose that state as a labeled field.

`vespera_support_v2` is written beside the pinned P1 `vespera_support` files. Its challenge split adds held-out compositional cases: a higher-priority clause plus an earlier lower-priority note. The P1 files are unchanged.

These candidates are not READY. P1 remains the only READY job until NZChiefy clears a new family.

Caveat: the challenge paraphrases are a closed set in the generator. A lookup built from that phrase bank, followed by the spec solver, recovers 300/300 on each new family. The keyword, retrieval, and wording-normalized baselines reported for review do not use that phrase bank. NZChiefy should decide whether the phrase-bank lookup counts as a wording-normalized baseline.

