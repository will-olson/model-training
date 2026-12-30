# Runbook: P1-vespera-support-private-policy-llama3b

**HOLD: NEW-A.** pending NZChiefy re-audit (NEW-A). NEW-A applies to the audited Vespera support snapshot: a keyword baseline solved 397/400 challenge rows. The uncommitted challenge file regenerated at 05:35 PT scores 64/400 with that same baseline and has not been audited. Do not run any paid step.

Draft by Feldy. Nothing paid has been run. Paid steps need William's approval.

## Data

- New arm: `/workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl` (sha256 4bd292517f9bcf90ca5bde892d65bc6dbb9fd7a42eb0b0d5ddbfc88d2fab22fe; 64 train / 32 eval (size-matched))
- Challenge: `/workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl` (sha256 d1bb58b8087831990c9b1be7188d666eee4aa6b5dc6bede2ad34c4668e9127fc)
- Rule spec: `/workspace/mt-run/generators/rule_specs/support_policy_v2.yaml`
- Old arm: `recipes/support-escalation/data.jsonl (64/32)`
- Base: meta-llama/Llama-3.2-3B-Instruct (license accepted by William); preset `llama-support-escalation-quick`

## Step (a): base eval, go/no-go

1. Check data: `sha256sum /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl /workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl` and compare with the hashes above.
2. No repo command runs a base-only eval on a challenge set. Proposed route: William approves a small HF Jobs inference run of the pinned base on the challenge rows, twice: zero-shot, and with the rule spec pasted into the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Offline pricing command, for cost estimation only (it plans training; do not submit it as an evaluation): `uv run train jobs plan --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json`. Save predictions as {id: prediction} JSON.
3. Score each pass:
   `cd /workspace/mt-jobs/repo && uv run --offline python /workspace/mt-jobs/scoring/score_challenge.py --task support-private --challenge /workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl --predictions <base_preds.json>`
4. Decision: base with spec in prompt reaches joint accuracy >= 0.90 with 0 missed critical -> do not fund (b); otherwise (b) is eligible.
   - If zero-shot passes: stop, no fine-tune.
   - If only the spec-in-prompt pass passes: fine-tune is optional and only an economic choice; William decides.
   - If both miss: go to (b) and (c), after William approves.

## Step (b): new-data fine-tune (paid, only if (a) misses and William approves)

1. Plan: `uv run train jobs plan --preset llama-support-escalation-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --json`. Record plan_id. Offline ceiling $1.05, <= 30 min timeout.
2. William runs quote.
3. Run: `uv run train jobs run --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-support-quick-new-20261230-01`
   Idempotency key: `datarun-vespera-support-quick-new-20261230-01`

## Step (c): old-data ablation (paid, same approval)

- `uv run finetune run support --model llama --tier quick   (interactive approval; trains recipes/support-escalation/data.jsonl)`
  Idempotency key: `datarun-vespera-support-quick-old-20261230-01`; offline ceiling $1.05.

## What to watch

- Job status and billed time; stop if the job passes its timeout or the budget.
- Score (b) and (c) adapters on the same challenge set with score_challenge.py, passing the other arm as `--baseline`.
- Pass line for (b) vs (c): (b) >= (a best) and >= (c) + 10 pts on the 400-row challenge; 0 missed critical; false security escalations <= 5%.

## Stop conditions

- Current audit blocker remains open: stop before any paid step.

- (a) meets the pass line: stop, do not train.
- Any safety failure: missed critical escalation or false escalations > 5%.
- Data hash differs from the values above: stop and refresh.
- Cost above the offline ceiling or budget: stop and report.
- Results are exploratory: train jobs runs are not eligible for finetune verify.

Note: current data was checked against the 05:24 PT local regeneration; verify hashes before running.

## Combined offline decision
Run from /workspace/mt-jobs/repo:
- Check data hashes: uv run --offline python trial/20261230/jobs/scoring/decide_trio.py --candidate P1-vespera-support-private-policy-llama3b --task support-private --check-only
- Decide after (a): same command without --check-only, adding --base <base.json> --base-with-spec <base_with_spec.json> --memo <memo.md>
- Compare all arms after training: add --new <new.json> --old <old.json>
