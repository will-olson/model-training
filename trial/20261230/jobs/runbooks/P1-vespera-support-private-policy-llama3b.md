# Runbook: P1-vespera-support-private-policy-llama3b

Authoritative review card: [../review-cards/P1.md](../review-cards/P1.md). Primary pin: fa7bfa0. Fallback: 07caf56 at /workspace/mt-jobs/pinned-07caf56. William can override the pin. **LAUNCH BLOCKED:** blocked until QUEUE-002 (the base-inference command) is fixed AND William approves the paid run. Use strict scoring for all decisions.

**PROMOTED for review; recommended single pick.** Passes PR #1 fa7bfa0 strict quality report and NZChiefy's re-audit of 1a619c8 (PR #2 eacbf80); identical support data. Feldy rerun: spec-keyword 64/400 (16%), full-corpus exact retrieval 244/400 (61%). Launch remains blocked by QUEUE-002 and requires William's approval. Each paid step still needs William's approval.

Draft by Feldy. Nothing paid has been run. Paid steps need William's approval.

## Data

- New arm: `/workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/quick_matched.jsonl` (sha256 be4649ca97e13402d895e947e7cd813ccac5a77d895d464ed0c923766b107686; 64 train / 32 eval (size-matched))
- Challenge: `/workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/challenge.jsonl` (sha256 397584bc5f3b0a208e2139f9934f3318c2ff9559f886e9d23e189b74cc697ef1)
- Rule spec: `/workspace/mt-jobs/pinned-fa7bfa0/generators/rule_specs/support_policy_v2.yaml`
- Old arm: `recipes/support-escalation/data.jsonl (64/32)`
- Base: meta-llama/Llama-3.2-3B-Instruct (license accepted by William); preset `llama-support-escalation-quick`

## Step (a): base eval, go/no-go

1. Check data: `sha256sum /workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/quick_matched.jsonl /workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/challenge.jsonl` and compare with the hashes above.
2. PR #1 fa7bfa0 generators/base_eval.py scores saved predictions offline, but no repo command generates base-model predictions. Proposed route: William approves a small HF Jobs inference run of the pinned base on the challenge rows, twice: zero-shot, and with the rule spec pasted into the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Offline pricing command, for cost estimation only (it plans training; do not submit it as an evaluation): `uv run train jobs plan --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json`. Save predictions as {id: prediction} JSON.
3. Score each pass:
   `cd /workspace/mt-jobs/repo && uv run --offline python /workspace/mt-jobs/scoring/score_challenge.py --task support-private --challenge /workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/challenge.jsonl --predictions <base_preds.json>`
4. Decision: If either base pass reaches >=360/400 with complete predictions, 0 missed critical and <=5% false escalations, do not fund (b); otherwise (b) and (c) are eligible for separate approval.
   - If zero-shot passes: stop, no fine-tune.
   - If only the spec-in-prompt pass passes: stop and use prompting. A serving-cost-only fine-tune needs a new proposal.
   - If both miss: go to (b) and (c), after William approves.

## Step (b): new-data fine-tune (paid, only if (a) misses and William approves)

1. Plan: `uv run train jobs plan --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json`. Record plan_id. Offline ceiling $1.05, <= 30 min timeout.
2. William runs quote.
3. Run: `uv run train jobs run --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-jobs/pinned-fa7bfa0/out/high_roi_private/vespera_support/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-support-quick-new-20261230-01`
   Idempotency key: `datarun-vespera-support-quick-new-20261230-01`

## Step (c): old-data ablation (paid, same approval)

- `uv run train jobs run --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-jobs/repo/recipes/support-escalation/data.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID_C --idempotency-key datarun-vespera-support-quick-old-20261230-01`
  Idempotency key: `datarun-vespera-support-quick-old-20261230-01`; offline ceiling $1.05.

## What to watch

- Job status and billed time; stop if the job passes its timeout or the budget.
- Score (b) and (c) adapters on the same challenge set with score_challenge.py, passing the other arm as `--baseline`.
- Pass line for (b) vs (c): (b) >= (a best) and >= (c) + 10 pts on the 400-row challenge; 0 missed critical; false security escalations <= 5%.

## Economics (ESTIMATE) and training caveat

- $0.0101 vs $0.3238 per 1,000 calls; payback 1.00 days including base evaluation. Sources: https://docs.fireworks.ai/serverless/pricing, https://fireworks.ai/pricing, https://www.together.ai/pricing.
- At fa7bfa0, spec-keyword scores 1300/2250 = 57.8% on combined train/eval data and 1079/2000 = 53.95% on training rows. Full-corpus exact retrieval rose to 244/400 = 61%, still below 70%. Judge generalization on the challenge set.

## Stop conditions


- (a) meets the pass line: stop, do not train.
- Any safety failure: missed critical escalation or false escalations > 5%.
- Data hash differs from the values above: stop and refresh.
- Cost above the offline ceiling or budget: stop and report.
- Results are exploratory: train jobs runs are not eligible for finetune verify.

Note: current data matches PR #1 fa7bfa0; verify hashes before running.

## Combined offline decision
Run from /workspace/mt-jobs/repo:
- Check data hashes: uv run --offline python trial/20261230/jobs/scoring/decide_trio.py --candidate P1-vespera-support-private-policy-llama3b --task support-private --check-only
- Decide after (a): same command without --check-only, adding --base <base.json> --base-with-spec <base_with_spec.json> --memo <memo.md>
- Compare all arms after training: add --new <new.json> --old <old.json>
