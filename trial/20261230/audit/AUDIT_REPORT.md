## QUEUE-001 — Funding P1: base-eval scoring commands (`N5 | KR1.3`)

**BLOCKING at `f1e2ac2`; RESOLVED and re-verified at `07caf56` (`07caf565103c1d5e087868a58b2acdfff7ce0e6b`).** Source: Feldy; previously re-verified by the coordinating reviewer at `f1e2ac2aa01eb2001db169ef67705313eddeee43`, and reproduced here. At `f1e2ac2`, all five base-eval scoring commands (Q1–Q5) in `trial/20261230/queue.json` failed. Q6 is on hold and has no scoring command.

| Queue | Queued scorer / default metric | Task metric | Result of queued command at `f1e2ac2` | Exit |
|---|---|---|---|---:|
| Q1 vespera_support | `llama` / `exact` | `json` | `Dataset must contain both 'train' and 'eval' splits` | 1 |
| Q2 vespera_doc_to_json | `qwen` / `python` | `json` | `Dataset must contain both 'train' and 'eval' splits` | 1 |
| Q3 vespera_tools | `nemotron` / `crm` | `json` | `Invalid reference target for metric 'crm' at row 1` | 1 |
| Q4 kestrel_reconcile | `liquid` / `exact` | `json` | `Dataset must contain both 'train' and 'eval' splits` | 1 |
| Q5 insurance_claims | `qwen` / `python` | `json` | `Dataset must contain both 'train' and 'eval' splits` | 1 |

The CLI printed these errors to stderr as JSON and returned a nonzero exit code. It does not silently return 0 for these errors. All five challenge files contain only rows with `split: "eval"`; `src/model_training/eval/validator.py` requires both `train` and `eval`. Q3 fails even earlier because each reference target is checked against the metric first.

**Offline reproduction (free; uses the existing virtual environment):**

```bash
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 - "$tmp/preds.json" <<'PY'
import json, sys
rows = [json.loads(line) for line in open("/workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl") if line.strip()]
with open(sys.argv[1], "w") as f:
    json.dump({r["id"]: r["target"] if isinstance(r["target"], str) else json.dumps(r["target"]) for r in rows}, f)
PY
(
  cd /workspace/mt-run
  bwrap --ro-bind / / --dev /dev --proc /proc --bind "$tmp" "$tmp" \
    --tmpfs /workspace/mt-run/runs --unshare-net --die-with-parent \
    env -u HF_TOKEN HOME="$tmp" PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
    .venv/bin/train eval score llama "$tmp/preds.json" \
    --dataset out/high_roi_private/vespera_support/challenge.jsonl --json
  echo "exit=$?"
)
```

Expected at `f1e2ac2`: `{"error": "Dataset must contain both 'train' and 'eval' splits", "hint": null}` on stderr, and `exit=1`. The CLI initializes its run store, so the sandbox makes `runs/` temporary; the rest of mt-run is read-only and networking is disabled.

Full reproduction for Q1–Q5: `cd /workspace/mt-audit && python3 generators/audit_independent/repro_queue001.py`. It reads the original queue from `f1e2ac2`, creates target-derived predictions in a temporary directory, and also tests a diagnostic temporary dataset containing 20 training rows plus the challenge rows. Those diagnostic copies are not a change to the data.

**Q3 — both reported issues confirmed.**
- `llama`, `qwen`, `nemotron`, and `liquid` are model-specific recipes. `recipes/nemotron/recipe.yaml` defaults to `metric: crm`, which requires a `log_note` call with exactly `account`, `action`, and `tool`. The training preset `nemotron-tool-router-quick` in `recipes/tool-router/recipe.yaml` belongs to a task whose metric is `json`. Vespera targets instead contain fields such as `action`, `arguments`, and `tool` (for example `vsp_us_acct_read`).
- The queue named `nvidia/NVIDIA-Nemotron-Nano-4B-v1.1`. The preset points to `model_id: nemotron`, whose repo is `nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1`. These identifiers differ.

**Q4 — `liquid` does not match Mistral, but the scorer itself does not run a model.** `recipes/liquid/recipe.yaml` describes `LiquidAI/LFM2.5-1.2B-Instruct` and defaults to `exact`. The preset `mistral-reconciliation-messy-quick` uses `model_id: mistral`; `catalog/models/mistral.yaml` defines `mistralai/Mistral-7B-Instruct-v0.3`, matching the queue model. `train eval score` only uses the chosen recipe to select a default metric (and a default dataset when none is given). Therefore `liquid --metric json` could score supplied Mistral predictions on a compatible combined dataset, but using the task recipe `reconciliation-messy` is the consistent choice.

**Metric override — needed for all five families on the old `train eval score` commands.** The actual option is **`--metric json`**; there is no `--override` option (the CLI exits 2). Alternatively, pass the queue's task recipe (`support-escalation`, `doc-to-json`, `tool-router`, `reconciliation-messy`), which defaults to `json`. Adding a metric does not fix the missing training split.
- On diagnostic combined datasets, both default metrics and `--metric json` scored literal target copies as fully correct for Q1, Q2, Q4, and Q5; Q3 still failed with its default metric.
- With semantically equivalent JSON that reverses top-level key order and adds indentation, every default metric scored **0** correct: Q1 0/400, Q2 0/300, Q3 invalid reference, Q4 0/300, Q5 0/60. `--metric json` scored every row correct for all five families. The equivalent-JSON comparison used the CLI's underlying graders; the CLI itself was run on literal and compact predictions.
- Also, the `qwen` scoring recipe describes Qwen3-1.7B, whereas Q2 and Q5 train with the `qwen-small` preset (Qwen3-0.6B).

**Fix condition:** each base-eval command parses and runs offline against the real CLI, or the data run adds a standalone base-eval/score command with tests. Re-verify when fixed.

**Re-verification at `07caf56`:** the queue now points Q1–Q5 to `generators/base_eval.py`, with tests in `tests/generators/test_base_eval.py`. Q3's model identifier now matches its preset. Offline runs against the original challenge files passed: literal and equivalent JSON scored 400/400, 300/300, 300/300, 300/300, and 60/60, exit 0. Incorrect predictions scored 0 with exit 0 (a completed scoring run), and missing predictions returned exit 1. The three new tests passed. No inference was run. The old `train eval score` command itself is unchanged.

**Non-blocking note on the new scorer:** its Python equality treats JSON `true` and `1` as equal, unlike the canonical `json` grader. It also only records the supplied model identifier.

---

## Support retrieval reconciliation (`N5 | KR1.3`) — non-blocking

| Method | `vespera_support` | `support_escalation` |
|---|---:|---:|
| Exhaustive word 3-gram search, full `train_eval.jsonl` | **105/400 = 26.25%** | **104/400 = 26.00%** |
| Original `retrieval_baseline.py`, two fresh processes, full `train_eval.jsonl` | 101/400 = 25.25% both runs | 98/400 = 24.50% both runs |
| Original script with `PYTHONHASHSEED=0` | 98/400 = 24.50% | 95/400 = 23.75% |
| Deterministic default script, full `train_eval.jsonl` | 101/400 = 25.25% | 98/400 = 24.50% |
| Deterministic default script, train only | 77/400 = 19.25% | 84/400 = 21.00% |
| Exhaustive search, train only | 89/400 = 22.25% | 89/400 = 22.25% |
| Feldy's own exact-search method (reported, details not provided) | 24.00% (96/400) | 19.75% (79/400) |

Feldy's 25.25% / 24.50% results are exactly what the committed default script produces. The previously published **105/400 and 104/400** are exactly reproduced by exhaustive nearest-neighbor search over the same full corpus, choosing the earliest row on ties. Thus the difference is candidate pruning between two retrieval methods, not a change in the support data. Feldy's 24.00% / 19.75% method was not described, so those two values cannot be specifically reconciled. None of these results changes a verdict: all are below 70% and 95%.

**Method in `generators/audit_independent/retrieval_baseline.py`:**
- **Corpus:** the default input is the whole `train_eval.jsonl` file. For each support family this is 2,000 `train` rows plus 250 `eval` (selection) rows, not train only. The challenge file is not added to the corpus. Optional `--train-only` restricts the corpus to `split=train`. If the corpus and evaluation paths are identical, the existing behavior also splits that file into train and non-train rows.
- **Normalization:** prompts have whitespace collapsed and trimmed, then are case-folded. Tokens are `[a-z0-9]+`; punctuation separates tokens. Each prompt becomes a set of consecutive three-word grams (a shorter nonempty prompt becomes one gram). Empty corpus prompts are skipped. Similarity is set Jaccard. Targets that parse as JSON objects or arrays are compared as canonical JSON with sorted keys; other string targets are whitespace-normalized and case-folded.
- **Candidates:** each corpus row indexes every `max(1, number_of_grams // 30)`th sorted gram. The default search keeps the 50 rows with the most shared indexed grams, then computes Jaccard on those. This approximation can miss the true nearest neighbor. New `--exact` compares every indexed corpus row and reproduces the earlier exhaustive numbers.
- **Tie-breaking:** the old candidate accumulation iterated over a Python set. Stable sorting therefore let process hash randomization decide tied candidate cutoffs and tied similarities. Two initial reruns agreed, but `PYTHONHASHSEED=0` showed the variation.
- **Fix:** candidate ties now prefer the earlier corpus row. Retained candidates are scanned in corpus order, and the first row wins equal Jaccard scores. No voting or challenge-label information is used. After the fix, each support mode returned identical results twice with randomized hashes and with `PYTHONHASHSEED=0` and `1`. `tool_router` remains 276/500 = 55.20% in both default and exact modes.

```bash
cd /workspace/mt-audit
python3 generators/audit_independent/retrieval_baseline.py /workspace/mt-run/out/high_roi_private/vespera_support/train_eval.jsonl /workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl
python3 generators/audit_independent/retrieval_baseline.py /workspace/mt-run/out/high_roi_private/vespera_support/train_eval.jsonl /workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl --exact
# support_escalation: use /workspace/mt-run/out/text/support_escalation/; add --train-only to exclude selection rows.
```

## Workflows manifest — RESOLVED (`N5 | KR1.3`)

`5a1df42` corrected `out/workflows/manifest.json` for `sample_20.jsonl`: the manifest, committed file, and disk file now agree at `9be3145670728a26e3ea966095829c39752eb9df34d3e83badafa3543a37bfad` (18,684 bytes). The previous manifest recorded `53c3607e57d7`. From `452cb30` to `f1e2ac2`, only this manifest and `trial/20261230/MORNING_BRIEF.md` changed. No data changed, and neither did data at `07caf56`, so the `452cb30` data verdicts stand: **DO NOT SHIP**.

At `07caf56`, `generators/gold_gate.py` defaults to a strict bar that fails a family when an available auditor strong baseline reaches 70%. The gate note below describes the earlier behavior.

---

# Independent Audit Report — `will-olson/model-training` (2026-12-30)

**Roadmap:** `N5 | KR1.3`  
**Auditor:** NZChiefy (independent)  
**Target:** PR #1 committed HEAD **`452cb30`** (`452cb301c85b6a158bbced9b1640cc0e12504ddb`), which includes `e567209` and `52de96c`. Working tree was clean.  
**Audit branch:** `bots/audit-20261230` (PR #2)  
**VERDICT AT `452cb30`: DO NOT SHIP**

> The **>= 70%** spec-parser bar is pending William's decision and **stays in force meanwhile**.

## Data identity
`out/` challenge/train files are gitignored. Disk SHA-256 matches the committed `452cb30` manifests for every audited family, including support challenge, shipping, and tool_router. The previous workflows `sample_20.jsonl` manifest mismatch was **RESOLVED** in `5a1df42`; manifest and file are now `9be314567072`.

## OPEN BLOCKERS at `452cb30`

1. **BLOCKER-002 `kestrel_reconcile`: STILL OPEN.** Strong spec solver **300/300 = 100.0%** challenge. API agreement 1800/1800 train and 300/300 challenge. `nn3 = 0.0%`. Data unchanged from the `3ce5867` audit (`challenge a95ed644b3c5`). Example: `syn-kch-rec-challenge-00000`. Fix: strong spec solver on challenge < 70%, or William waives the spec-parser bar.

2. **BLOCKER-003 `vespera_doc_to_json`: STILL OPEN.** Strong spec regex **300/300 = 100.0%** challenge. API agreement 1800/1800 and 300/300. `nn3 = 0.0%`. Challenge hash `46434fad2246`, unchanged. Example: `syn-vsp-doc-challenge-00000`.

3. **BLOCKER-004 `vespera_tools`: STILL OPEN.** Strong spec phrase table **300/300 = 100.0%** challenge (train 1591/1800 = 88.4%). API agreement 1800/1800 and 300/300. `nn3 = 34.3%` (103/300), under 70%. Challenge hash `35d1fc51ee42`, unchanged. Example: `syn-vsp-tool-challenge-00000`.

4. **NEW-B Wave-3 docs: STILL OPEN.** Regex extraction on challenge: `purchase_orders` **60/60**, `payroll_stubs` **60/60**, `insurance_claims` **60/60**, `medical_billing` **60/60**. Examples: `po-00540`, and the corresponding first challenge ids `pay-00540`, `clm-00540`, `eob-00540`.

## RESOLVED at `452cb30`

5. **NEW-A support keyword: RESOLVED on challenge.** Unadapted keyword baseline, built from spec/train cues only (not refit on challenge):
   - `vespera_support` challenge **64/400 = 16.0%**; train remains **2216/2250 = 98.5%**.
   - `support_escalation` challenge **60/400 = 15.0%**; train remains **2209/2250 = 98.2%**.
   - `nn3`: exhaustive search: vespera_support **26.25%** (105/400), support_escalation **26.00%** (104/400). See retrieval reconciliation above.
   - Challenge paraphrases replaced keyword symptoms. Grammar fix in `452cb30` removed `reported that please` (0/400 on both challenge splits; it was 28/400 and 21/400 at `e567209`). Labels still match provenance `rule_id` 400/400 challenge and 2250/2250 train. `api.py` support check only validates the policy enum, so provenance plus hand review were used for prompt-to-label consistency.
   - Examples: `syn-vespera_-challenge-00375` (MFA paraphrase -> access/identity-ops), `syn-support_-challenge-00234` (takeover paraphrase -> security P0).
   - No baseline adaptation was made. Using challenge paraphrases to rebuild the keyword list would not be a fair train-only baseline.

6. **NEW-C `shipping_manifests` truncation: RESOLVED.** Truncation check: **0/540** train, **0/60** challenge, **0/60** gold anchor missing container rows. Container count, weight, customs cents, and hazmat count re-derived from prompt rows match the label on every row. `Totals:` present on 60/60 challenge. Example: `bol-00540`. Generator change removed `it["text"][:3200]`.

7. **DEFECT-01 `tool_router`: RESOLVED at `452cb30`.** `52de96c` set `apply_typo(..., rate=0.0)` and refreshed the manifest. Double regeneration from committed `452cb30` generator, seed `20261230`, scale `large`: `r1 == r2 == manifest`. train_eval `2d79ce0b9bdc`, challenge `752888cfac53`. At `e567209` this was still open: generator reproduced `d42eabdb5ca5` / `6197dab01203` while the manifest recorded `efd2b419c47a` / `5f7998a59238`.

## gold_gate hardening (`3ce5867` -> `452cb30`)
They **do import** our checkers: `generators/gold_core/independent.py` loads `/workspace/mt-audit/generators/audit_independent/api.py` and `baselines.py`. The gate reports the strong-baseline score, but the report text says those scores **are not used to flip the first-party verdict**. Pass/fail still uses schema, spec lint, the first-party shortcut suite < 70%, independent agreement >= 98%, and anchor >= 50. So the gate **would not fail** BLOCKER-002/003/004 or NEW-B even though it can display the 100% strong-baseline scores. NEW-A challenge and NEW-C are fixed in the data, not merely hidden by the gate.

## Leakage
Locked/eval leakage on train and challenge: **0** for the text, private, and Wave-3 families checked. Auditor-authored gold (`kestrel`, `doc`, `tools`, `vespera_support`) has **0** exact challenge overlap. Audited-from-run gold was sampled from challenge earlier, so exact overlap remains for those families (`lecture_advisor`, `reconciliation_messy`, `api_snippets`, `sql_challenge`; `tool_router` 56/60). That is selection overlap, not a locked-set leak.

## Hand review (seed 20261230, 10 challenge rows each)
Changed families: `vespera_support`, `support_escalation`, `shipping_manifests`, `tool_router`. Support paraphrases in the sample match the provenance rule and the policy output, including the grammar-fixed quote/payment/invoice lines. Shipping samples keep BOL id and vessel in the prompt; full-split sum check found 0 mismatches. tool_router samples match call/clarify/refuse contracts; `direvtory` typo count is 0.

## Determinism at `452cb30`
Regenerated twice from the committed `452cb30` source exported with `git archive`, compared with committed manifests, then deleted regen output. Disk stayed at 82%.

| Family | r1 == r2 | r1 == manifest | SHA-256 [:12] train / challenge |
|---|:---:|:---:|---|
| `vespera_support` | True | True | `bd856a8a5071` / `397584bc5f3b` |
| `support_escalation` | True | True | `5d2e7a216021` / `fd93839891ee` |
| `tool_router` | True | True | `2d79ce0b9bdc` / `752888cfac53` |
| `shipping_manifests` | True | True | `b4886eee46bf` / `2fb1d1f7e2d0` |

## Per-family table at `452cb30`

| Family | Challenge strong baseline | <70% bar | API / grounding | Verdict |
|---|---:|:---:|---|:---:|
| `kestrel_reconcile` | 100.0% | FAIL | 300/300 | STILL OPEN (002) |
| `vespera_doc_to_json` | 100.0% | FAIL | 300/300 | STILL OPEN (003) |
| `vespera_tools` | 100.0% | FAIL | 300/300 | STILL OPEN (004) |
| `vespera_support` | 16.0% keyword | PASS | provenance 400/400 | NEW-A RESOLVED |
| `support_escalation` | 15.0% keyword | PASS | provenance 400/400 | NEW-A RESOLVED |
| `purchase_orders` | 100.0% regex | FAIL | — | STILL OPEN (NEW-B) |
| `payroll_stubs` | 100.0% regex | FAIL | — | STILL OPEN (NEW-B) |
| `insurance_claims` | 100.0% regex | FAIL | — | STILL OPEN (NEW-B) |
| `medical_billing` | 100.0% regex | FAIL | — | STILL OPEN (NEW-B) |
| `shipping_manifests` | 0 truncated | PASS | sums grounded 60/60 | NEW-C RESOLVED |
| `tool_router` | nn3 55.2% | PASS | 500/500 | DEFECT-01 RESOLVED |

## Non-blocking
- Gold anchors are now challenge copies (60 rows; `vespera_tools` anchor is 60, fixing the old 24-row count).
- **RESOLVED in `5a1df42`:** `workflows/sample_20.jsonl` and its manifest both record `9be314567072`.
- Support train keyword baseline remains about 98%, while challenge is below 70%.
