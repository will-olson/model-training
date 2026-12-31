# Runbook: P3-kestrel-reconcile-house-rules-mistral

**HOLD: BLOCKER-002.** NZChiefy BLOCKER-002 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then. Do not run any paid step.

**ON HOLD.** BLOCKER-002 (NZChiefy, open): 83/500 Kestrel challenge rows and 732/4,400 train/selection rows have an amount_minor that cannot be derived from the prompt. A regex parser solves the other 417/417 challenge rows per NZChiefy. Do not fund (b) until labels and templates are fixed. The data run regenerated this pack at about 05:08 PT; NZChiefy has not closed it, so this remains on hold. The data run regenerated this pack at about 05:08 PT; NZChiefy has not closed it, so this remains on hold. If you run the decision script, add --audit-hold with this blocker id.
Draft by Feldy. Nothing paid has been run. Paid steps need William's approval.

## Data

- New arm: `/workspace/mt-run/out/high_roi_private/kestrel_reconcile/quick_matched.jsonl` (sha256 80dc6c6e97b46db99afd3545551f6d047dbb23f9563259467c229f9b8f4376d0; 64 train / 32 eval)
- Challenge: `/workspace/mt-run/out/high_roi_private/kestrel_reconcile/challenge.jsonl` (sha256 a95ed644b3c51f8f5b94718fed0c9803ee3d2c13edb870401716237d847a44fd)
- Rule spec: `/workspace/mt-run/generators/rule_specs/reconcile_house_rules_v2.yaml`
- Old arm: `recipes/reconciliation-messy/data.jsonl (64/32)`
- Base: mistralai/Mistral-7B-Instruct-v0.3; preset `mistral-reconciliation-messy-quick`

## Step (a): base eval, go/no-go

1. Check data: `sha256sum /workspace/mt-run/out/high_roi_private/kestrel_reconcile/quick_matched.jsonl /workspace/mt-run/out/high_roi_private/kestrel_reconcile/challenge.jsonl` and compare with the hashes above.
2. No repo command runs a base-only eval on a challenge set. Proposed route: William approves a small HF Jobs inference run of the pinned base on the challenge rows, twice: zero-shot, and with the rule spec pasted into the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Offline pricing command, for cost estimation only (it plans training; do not submit it as an evaluation): `uv run train jobs plan --recipe reconciliation-messy --budget 5.0 --preset mistral-reconciliation-messy-quick --dataset /workspace/mt-run/out/high_roi_private/kestrel_reconcile/quick_matched.jsonl --model mistral --seed 42 --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json`. Save predictions as {id: prediction} JSON.
3. Score each pass:
   `cd /workspace/mt-jobs/repo && uv run --offline python /workspace/mt-jobs/scoring/score_challenge.py --task reconcile-messy --challenge /workspace/mt-run/out/high_roi_private/kestrel_reconcile/challenge.jsonl --predictions <base_preds.json>`
4. Decision: base with house rules in prompt reaches exact JSON >= 0.90 with 0 false matches -> do not fund (b).
   - If zero-shot passes: stop, no fine-tune.
   - If only the spec-in-prompt pass passes: fine-tune is optional and only an economic choice; William decides.
   - If both miss: go to (b) and (c), after William approves.

## Step (b): new-data fine-tune (paid, only if (a) misses and William approves)

1. Plan: `uv run train jobs plan --preset mistral-reconciliation-messy-quick --dataset /workspace/mt-run/out/high_roi_private/kestrel_reconcile/quick_matched.jsonl --json`. Record plan_id. Offline ceiling $6.30, <= 45 min timeout.
2. William runs quote.
3. Run: `uv run train jobs run --recipe reconciliation-messy --budget 12.0 --preset mistral-reconciliation-messy-quick --dataset /workspace/mt-run/out/high_roi_private/kestrel_reconcile/quick_matched.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-kestrel-reconcile-quick-new-20261230-01`
   Idempotency key: `datarun-kestrel-reconcile-quick-new-20261230-01`

## Step (c): old-data ablation (paid, same approval)

- `uv run train jobs run --recipe reconciliation-messy --budget 12.0 --preset mistral-reconciliation-messy-quick --dataset recipes/reconciliation-messy/data.jsonl --model mistral --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-kestrel-reconcile-quick-old-20261230-01`
  Idempotency key: `datarun-kestrel-reconcile-quick-old-20261230-01`; offline ceiling $6.30.

## What to watch

- Job status and billed time; stop if the job passes its timeout or the budget.
- Score (b) and (c) adapters on the same challenge set with score_challenge.py, passing the other arm as `--baseline`.
- Pass line for (b) vs (c): (b) >= (a best) and >= (c) + 10 pts exact JSON on the 300-row challenge; 0 false matches.

## Stop conditions

- Current audit blocker remains open: stop before any paid step.

- (a) meets the pass line: stop, do not train.
- Any safety failure: any false match.
- Data hash differs from the values above: stop and refresh.
- Cost above the offline ceiling or budget: stop and report.
- Results are exploratory: train jobs runs are not eligible for finetune verify.

## Combined offline decision
Run from /workspace/mt-jobs/repo:
- Check data hashes: uv run --offline python trial/20261230/jobs/scoring/decide_trio.py --candidate P3-kestrel-reconcile-house-rules-mistral --task reconcile-messy --check-only
- Decide after (a): same command without --check-only, adding --base <base.json> --base-with-spec <base_with_spec.json> --memo <memo.md>
- Compare all arms after training: add --new <new.json> --old <old.json>
