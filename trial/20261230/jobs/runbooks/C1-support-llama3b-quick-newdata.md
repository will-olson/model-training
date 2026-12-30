# Runbook: C1-support-llama3b-quick-newdata

**HOLD (PHRASEBANK-P1). Do not run any paid step; retained for reuse.** PHRASEBANK-P1: support_escalation train-only fuzzy phrase lookup plus spec scores 354/400 (88.50%) at fa7bfa0 and 282/400 (70.50%) on C1's recorded older 07caf56 data, both at or above 70%. The run is rebuilding disjoint phrase banks. Candidates get re-carded only when NZChiefy clears a family.

## Data

- New arm: `/workspace/mt-run/out/text/support_escalation/quick_matched.jsonl` (sha256 25a260d3c016c97b0016ec2b5686d9ddd3cb02321de5877d06a9c41d9e51ced8; 64 train / 32 eval)
- Challenge: `/workspace/mt-run/out/text/support_escalation/challenge.jsonl` (sha256 fd93839891ee1ff3c552b990cef2a4fbc89c80e41eea476a510bdb606867797d)
- Manifest sha256: c8abb279a6d94e7c4d4ca2f15a16ed2fc97b32ac0beb51ffb3450926ae31611a
- Old arm: `recipes/support-escalation/data.jsonl`
- Base: meta-llama/Llama-3.2-3B-Instruct

## Step (a): paid base evaluation

1. Check the data and challenge hashes above.
2. Only after William approves, run the base model on HF Jobs twice: zero-shot and with support_policy_v2.yaml in the prompt. Estimated ceiling $1.05 (L4, 30 min). Offline cost estimate only: `uv run train jobs plan --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-run/out/text/support_escalation/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json`
3. Score saved predictions from /workspace/mt-jobs/repo with `uv run --offline python trial/20261230/jobs/scoring/score_challenge.py --task support-private --challenge /workspace/mt-run/out/text/support_escalation/challenge.jsonl --predictions <base_preds.json>`.
4. Pass line: base with spec in prompt reaches exact JSON >= 0.90 with 0 missed critical -> do not fund (b).

## Step (b): new-data fine-tune, only if (a) misses and William approves

- Offline plan ($1.05): `uv run train jobs plan --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-run/out/text/support_escalation/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json`
- William runs quote.
- Run: `uv run train jobs run --recipe support-escalation --budget 5.0 --preset llama-support-escalation-quick --dataset /workspace/mt-run/out/text/support_escalation/quick_matched.jsonl --model llama --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-support-quick-new-20261230-01`

## Step (c): old-data ablation

- `uv run finetune run support --model llama --tier quick`; offline ceiling $1.05.
- Pass line: (b) >= (a best) and >= (c) + 10 pts on the 400-row challenge; 0 missed critical; false security escalations <= 5%.

## Economics (ESTIMATE) and training caveat

- $0.0101 vs $0.3238 per 1,000 calls; payback 1.00 days including base evaluation. Sources: https://docs.fireworks.ai/serverless/pricing, https://fireworks.ai/pricing, https://www.together.ai/pricing.
- Keyword baselines solve about 98% of the combined train/eval data (2209/2250 = 98.2%) and 99.4% of training rows alone. Expect fast training convergence; it does not show generalization to the paraphrased challenge set.

## Stop conditions

- Base evaluation passes: do not train.
- Any missed critical case or more than 5% false security escalations.
- Data hash differs, or cost exceeds the approved ceiling: stop.
