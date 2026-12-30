# Runbook: G1-vespera-support-qwen3-8b

**HOLD (PHRASEBANK-P1). Do not run any paid step; retained for reuse.** PHRASEBANK-P1: G1 uses vespera_support, where fa7bfa0 train-only fuzzy phrase lookup plus spec scores 361/400 (90.25%). Its recorded older 07caf56 data scores 276/400 (69.00%); held pending NZChiefy clearance. The run is rebuilding disjoint phrase banks. Candidates get re-carded only when NZChiefy clears a family.

## Data

- New arm: `/workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl` (sha256 4bd292517f9bcf90ca5bde892d65bc6dbb9fd7a42eb0b0d5ddbfc88d2fab22fe; 64 train / 32 eval)
- Challenge: `/workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl` (sha256 397584bc5f3b0a208e2139f9934f3318c2ff9559f886e9d23e189b74cc697ef1)
- Manifest sha256: df55778960027d5098fc9e0824c80931672e2c22f11d163faf52f00394a49a00
- Old arm: `recipes/support-escalation/data.jsonl (64/32)`
- Base: Qwen/Qwen3-8B

## Step (a): paid base evaluation

1. Check the data and challenge hashes above.
2. Only after William approves, run the base model on HF Jobs twice: zero-shot and with support_policy_v2.yaml in the prompt. Estimated ceiling $1.05 (L4, 30 min). Offline cost estimate only: `uv run train jobs plan --recipe support-escalation --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json`
3. Score saved predictions from /workspace/mt-jobs/repo with `uv run --offline python trial/20261230/jobs/scoring/score_challenge.py --task support-private --challenge /workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl --predictions <base_preds.json>`.
4. Pass line: base with spec in prompt reaches exact JSON >= 0.90 with 0 missed critical -> do not fund (b).

## Step (b): new-data fine-tune, only if (a) misses and William approves

- Offline plan ($1.05): `uv run train jobs plan --recipe support-escalation --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --json`
- William runs quote.
- Run: `uv run train jobs run --recipe support-escalation --dataset /workspace/mt-run/out/high_roi_private/vespera_support/quick_matched.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g1-quick-new-20261230-01`

## Step (c): old-data ablation

- `uv run train jobs run --recipe support-escalation --dataset recipes/support-escalation/data.jsonl --model qwen3-8b --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --budget 5.0 --seed 42 --paid --plan-id PLAN_ID --idempotency-key growth-g1-quick-old-20261230-01`; offline ceiling $1.05.
- Pass line: (b) >= (a best) and >= (c) + 10 pts on the 400-row challenge; 0 missed critical; false security escalations <= 5%.

## Economics (ESTIMATE) and training caveat

- $0.0202 vs $0.3238 per 1,000 calls; payback 1.04 days including base evaluation. Sources: https://docs.fireworks.ai/serverless/pricing, https://fireworks.ai/pricing, https://www.together.ai/pricing.
- Keyword baselines solve about 98% of the combined train/eval data (2216/2250 = 98.5%) and 99.8% of training rows alone. Expect fast training convergence; it does not show generalization to the paraphrased challenge set.

## Stop conditions

- Base evaluation passes: do not train.
- Any missed critical case or more than 5% false security escalations.
- Data hash differs, or cost exceeds the approved ceiling: stop.
