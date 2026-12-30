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

# Blockers — `will-olson/model-training` at `452cb30`

**Roadmap:** `N5 | KR1.3`  
**HEAD:** `452cb301c85b6a158bbced9b1640cc0e12504ddb`  
**VERDICT: DO NOT SHIP**  
The >= 70% spec-parser bar is pending William's decision and stays in force meanwhile.

## OPEN
- **BLOCKER-002 `kestrel_reconcile` STILL OPEN:** spec solver 300/300 = 100.0% challenge. Example `syn-kch-rec-challenge-00000`.
- **BLOCKER-003 `vespera_doc_to_json` STILL OPEN:** spec regex 300/300 = 100.0% challenge. Example `syn-vsp-doc-challenge-00000`.
- **BLOCKER-004 `vespera_tools` STILL OPEN:** phrase table 300/300 = 100.0% challenge. Example `syn-vsp-tool-challenge-00000`.
- **NEW-B STILL OPEN:** regex extraction 60/60 = 100.0% on `purchase_orders`, `payroll_stubs`, `insurance_claims`, `medical_billing`.

## RESOLVED
- **QUEUE-001 RESOLVED at `07caf56`:** standalone base-eval scorer verified for Q1–Q5; details at the top.
- **NEW-A RESOLVED on challenge:** keyword baseline 64/400 = 16.0% `vespera_support`, 60/400 = 15.0% `support_escalation`. Train remains 98.5% / 98.2%. Grammar defect `reported that please` is 0/400 after `452cb30`.
- **NEW-C RESOLVED:** shipping truncation 0/60 challenge, 0/540 train, 0/60 anchor; row sums match labels.
- **DEFECT-01 RESOLVED:** tool_router regen `r1 == r2 == manifest` (`2d79ce0b9bdc` / `752888cfac53`).

## Gate note
`gold_gate` loads NZChiefy `api.py` and `baselines.py`, reports the strong baseline, and explicitly does not use it to flip the verdict. It would not catch the remaining 100% spec/regex shortcuts.

## Resolved non-blocking item
- **workflows manifest RESOLVED in `5a1df42`:** `workflows/sample_20.jsonl` and its manifest both record `9be314567072`.
