# Runbook: P2-vespera-doc-private-schema-qwen06b

**HOLD: BLOCKER-003.** NZChiefy BLOCKER-003 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then. Do not run any paid step.

**ON HOLD.** BLOCKER-003 (NZChiefy, open): vespera_doc_to_json uses a rigid pipe-delimited template; a regex parser with the rule spec solves it without a model (NZChiefy reports 100%, 500/500). The spec also omits the rounding rule. Do not fund (b) until the prompts are varied across splits and the spec is fixed. The data run regenerated this pack at about 05:08 PT; NZChiefy has not closed it, so this remains on hold. The data run regenerated this pack at about 05:08 PT; NZChiefy has not closed it, so this remains on hold. If you run the decision script, add --audit-hold with this blocker id.
Draft by Feldy. Nothing paid has been run. Paid steps need William's approval.

## Data

- New arm: `/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl` (sha256 939286cef90fce70e350a4fec34b78a48f2d8e703c787ef898493daf3b7c3d31; 64 train / 32 eval)
- Challenge: `/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl` (sha256 46434fad2246c3b78d22d8f3de2b203db45d83a1ced4c58a935cac42dc20a402)
- Rule spec: `/workspace/mt-run/generators/rule_specs/doc_schema_v2.yaml`
- Old arm: `recipes/doc-to-json/data.jsonl (64/32)`
- Base: Qwen/Qwen3-0.6B; preset `qwen-small-doc-to-json-quick`

## Step (a): base eval, go/no-go

1. Check data: `sha256sum /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl` and compare with the hashes above.
2. No repo command runs a base-only eval on a challenge set. Proposed route: William approves a small HF Jobs inference run of the pinned base on the challenge rows, twice: zero-shot, and with the rule spec pasted into the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Offline pricing command, for cost estimation only (it plans training; do not submit it as an evaluation): `uv run train jobs plan --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json`. Save predictions as {id: prediction} JSON.
3. Score each pass:
   `cd /workspace/mt-jobs/repo && uv run --offline python /workspace/mt-jobs/scoring/score_challenge.py --task doc-to-json --challenge /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl --predictions <base_preds.json>`
4. Decision: base with schema in prompt reaches exact JSON match >= 0.90 -> do not fund (b).
   - If zero-shot passes: stop, no fine-tune.
   - If only the spec-in-prompt pass passes: fine-tune is optional and only an economic choice; William decides.
   - If both miss: go to (b) and (c), after William approves.

## Step (b): new-data fine-tune (paid, only if (a) misses and William approves)

1. Plan: `uv run train jobs plan --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --json`. Record plan_id. Offline ceiling $1.05, <= 30 min timeout.
2. William runs quote.
3. Run: `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-doc-quick-new-20261230-01`
   Idempotency key: `datarun-vespera-doc-quick-new-20261230-01`

## Step (c): old-data ablation (paid, same approval)

- `uv run train jobs run --recipe doc-to-json --budget 5.0 --preset qwen-small-doc-to-json-quick --dataset recipes/doc-to-json/data.jsonl --model qwen-small --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-doc-quick-old-20261230-01`
  Idempotency key: `datarun-vespera-doc-quick-old-20261230-01`; offline ceiling $1.05.

## What to watch

- Job status and billed time; stop if the job passes its timeout or the budget.
- Score (b) and (c) adapters on the same challenge set with score_challenge.py, passing the other arm as `--baseline`.
- Pass line for (b) vs (c): (b) >= (a best) and >= (c) + 10 pts exact JSON match on the 300-row challenge.

## Stop conditions

- Current audit blocker remains open: stop before any paid step.

- (a) meets the pass line: stop, do not train.
- Any safety failure: invalid JSON or wrong canonical fields.
- Data hash differs from the values above: stop and refresh.
- Cost above the offline ceiling or budget: stop and report.
- Results are exploratory: train jobs runs are not eligible for finetune verify.

## Combined offline decision
Run from /workspace/mt-jobs/repo:
- Check data hashes: uv run --offline python trial/20261230/jobs/scoring/decide_trio.py --candidate P2-vespera-doc-private-schema-qwen06b --task doc-to-json --check-only
- Decide after (a): same command without --check-only, adding --base <base.json> --base-with-spec <base_with_spec.json> --memo <memo.md>
- Compare all arms after training: add --new <new.json> --old <old.json>
