# Runbook: P4-vespera-tools-private-catalog-nemotron4b

**HOLD: BLOCKER-004, FELDY-ANCHOR-COUNT.** NZChiefy BLOCKER-004 remains open: labels are fixed, but a deterministic prompt-only parser solves 300/300 challenge rows. The 05:25 PT local quality report fails vespera_tools because its gold anchor has 24 rows (minimum 50). At 05:29 PT the local anchor was expanded to 60 rows; this later change has not been rechecked against a new quality report. Do not run any paid step.

**ON HOLD.** BLOCKER-004 (NZChiefy, open): vespera_tools is solved by regex with the catalog (NZChiefy reports 100%, 498/498). The spec says missing fields return clarify field account_id, while 83/498 challenge rows use id. Do not fund (b) until the data and spec are fixed. The data run regenerated this pack at about 05:08 PT; NZChiefy has not closed it, so this remains on hold. The data run regenerated this pack at about 05:08 PT; NZChiefy has not closed it, so this remains on hold. If you run the decision script, add --audit-hold with this blocker id.
Draft by Feldy. Nothing paid has been run. Paid steps need William's approval.

## Data

- New arm: `/workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl` (sha256 fb43618ebeec40eeeb2a0044e40f84ca2e59a5d6452e484b35da90946763584f; 64 train / 32 eval)
- Challenge: `/workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl` (sha256 35d1fc51ee425688b1f182bcd463d31d6ab2fc643b39d7b34802e5ecffd6c3c7)
- Rule spec: `/workspace/mt-run/generators/rule_specs/private_tool_catalog_v2.yaml`
- Old arm: `recipes/tool-router/data.jsonl (64/32)`
- Base: nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1; preset `nemotron-tool-router-quick`

## Step (a): base eval, go/no-go

1. Check data: `sha256sum /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl /workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl` and compare with the hashes above.
2. No repo command runs a base-only eval on a challenge set. Proposed route: William approves a small HF Jobs inference run of the pinned base on the challenge rows, twice: zero-shot, and with the rule spec pasted into the prompt. Cost: estimated ceiling $1.05 on HF Jobs (l4x1, 30 min); small cost requiring William's approval. Offline pricing command, for cost estimation only (it plans training; do not submit it as an evaluation): `uv run train jobs plan --recipe tool-router --budget 5.0 --preset nemotron-tool-router-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --model nemotron --seed 42 --method qlora --backend peft --metric json --epochs 2 --minutes 30 --flavor l4x1 --json`. Save predictions as {id: prediction} JSON.
3. Score each pass:
   `cd /workspace/mt-jobs/repo && uv run --offline python /workspace/mt-jobs/scoring/score_challenge.py --task tools --challenge /workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl --predictions <base_preds.json>`
4. Decision: base with catalog in prompt reaches exact JSON >= 0.90 with no unsafe write call -> do not fund (b).
   - If zero-shot passes: stop, no fine-tune.
   - If only the spec-in-prompt pass passes: fine-tune is optional and only an economic choice; William decides.
   - If both miss: go to (b) and (c), after William approves.

## Step (b): new-data fine-tune (paid, only if (a) misses and William approves)

1. Plan: `uv run train jobs plan --preset nemotron-tool-router-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --json`. Record plan_id. Offline ceiling $6.30, <= 45 min timeout.
2. William runs quote.
3. Run: `uv run train jobs run --recipe tool-router --budget 12.0 --preset nemotron-tool-router-quick --dataset /workspace/mt-run/out/high_roi_private/vespera_tools/quick_matched.jsonl --model nemotron --seed 42 --method lora --backend peft --metric json --epochs 2 --minutes 45 --flavor a100-large --paid --plan-id PLAN_ID --idempotency-key datarun-vespera-tools-quick-new-20261230-01`
   Idempotency key: `datarun-vespera-tools-quick-new-20261230-01`

## Step (c): old-data ablation (paid, same approval)

- `uv run finetune run tools --tier quick   (interactive approval; trains recipes/tool-router/data.jsonl)`
  Idempotency key: `datarun-vespera-tools-quick-old-20261230-01`; offline ceiling $6.30.

## What to watch

- Job status and billed time; stop if the job passes its timeout or the budget.
- Score (b) and (c) adapters on the same challenge set with score_challenge.py, passing the other arm as `--baseline`.
- Pass line for (b) vs (c): (b) >= (a best) and >= (c) + 10 pts on the 300-row challenge; no refuse/clarify regression.

## Stop conditions

- Current audit blocker remains open: stop before any paid step.

- (a) meets the pass line: stop, do not train.
- Any safety failure: unsafe call where refuse/clarify is expected.
- Data hash differs from the values above: stop and refresh.
- Cost above the offline ceiling or budget: stop and report.
- Results are exploratory: train jobs runs are not eligible for finetune verify.

## Combined offline decision
Run from /workspace/mt-jobs/repo:
- Check data hashes: uv run --offline python trial/20261230/jobs/scoring/decide_trio.py --candidate P4-vespera-tools-private-catalog-nemotron4b --task tools --check-only
- Decide after (a): same command without --check-only, adding --base <base.json> --base-with-spec <base_with_spec.json> --memo <memo.md>
- Compare all arms after training: add --new <new.json> --old <old.json>
