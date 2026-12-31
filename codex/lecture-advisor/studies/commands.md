# Run a lecture study from a terminal

Run each block from your local model-training checkout. Use the original checkout for prior runs because the local receipt, run database and export are gitignored. Never put a token in a chat message or shell argument. Use the normal private FineTune authentication prompt or a preconfigured account.

## 1 · Check the existing Qwen adapter first

```bash
git pull --ff-only origin main
uv run finetune study sources
uv run finetune lecture-audit
uv run finetune study matrix
```

If the pinned corpus is missing, first run `uv run train stanford import --json` and rerun the audit. Preserve any local reviews and reconcile mismatched pins before proceeding.

```bash
QWEN_QUICK=mt-lecture-advisor-4ecd53f5cd
uv run finetune export "$QWEN_QUICK"
uv run specialize cases "$QWEN_QUICK" --filter both-wrong
uv run finetune study probe "$QWEN_QUICK" --course cs229
```

The preview lists three questions. The next command prompts before loading the base model locally and producing six answers. Omit `--course cs229` for 27 questions and 54 generations. On a Mac this worker normally runs CPU FP32. Allow space for weights and dependencies. A 7B model can need over 28 GB of RAM including overhead.

```bash
uv run finetune study probe mt-lecture-advisor-4ecd53f5cd --course cs229 --local
```

The probe prints a private output directory. Give a reviewer only `packet.json` and `annotations.json`. Keep `key.json` and `evidence.json` private. Fill in a reviewer ID and use JSON booleans for applicable dimensions, leaving inapplicable ones null. For example, can each answer explain why a deterministic transition simplifies the expectation without inventing a discount factor? Compare both responses against the passage. Read the paired counts, especially unsupported claims, incorrect quotations and abstentions. Zero applicable judgments means no evidence even if all case IDs are present.

```bash
printf 'Probe directory: '
read -r PACKET
uv run finetune lecture-review-score "$PACKET" "$PACKET/annotations.json" --json
```

## 2 · Price one Qwen control

```bash
uv run finetune study preflight --model qwen
uv run finetune show lecture-advisor --tier pilot --model qwen
uv run finetune quote lecture-advisor --tier pilot --model qwen --seed 42 --budget 7
```

Preflight fetches the tokenizer and optional dependencies. The quote requires access to Hugging Face Jobs and submits nothing. The example USD 7 admission limit is a conservative operator choice above the current $6.30 offline estimate. It is separate from the $25 preset maximum and the actual provider invoice. An estimate above the chosen limit blocks launch. A 180-minute timeout is not an ETA. The previous 535-second Quick test had much less work.

**Only after reviewing the existing model and deciding the diagnostic is worth buying**, open one paid confirmation. The local readiness check may download the pinned base and generate one token. The following paid prompt defaults to no. Each `run` below is a separate possible purchase.

```bash
uv run finetune run lecture-advisor --tier pilot --model qwen --seed 42 --budget 7
```

Use a fresh base for the comparison. The CLI automatically monitors the provider and offers export after completion. Record the run ID as the control. Closing the terminal leaves the remote job running. After an uncertain submission, check the existing job before doing anything else.

```bash
uv run finetune runs --sync
printf 'Run ID: '
read -r RUN_ID
uv run finetune logs "$RUN_ID" --tail 30
uv run finetune watch "$RUN_ID"
```

Use `uv run finetune logs "$RUN_ID" --follow` for continuous logs or `uv run finetune cancel "$RUN_ID"` for a cancellation prompt. A reused plan may resume the original job. A new seed produces a different plan.

## 3 · Try one behavioral intervention

Choose UltraChat first only if student follow-ups remain weak. Staging writes private local files. Review each candidate for correctness, relevance, rights and personal information. The CLI asks for a reviewer ID and a local rights-review reference. Accept only material you can use. A selected row replaces one lecture training row, without increasing the number of steps. Re-staging may invalidate a previous approval.

```bash
uv run finetune study stage ultrachat --model qwen --count 24
uv run finetune study review ultrachat --model qwen
uv run finetune quote lecture-advisor --tier pilot --model qwen --seed 42 --mix ultrachat --budget 7
```

Check the source, token totals and live estimate before proceeding. If over budget for tokens, select fewer or shorter examples. A mix is an exploratory research condition and does not qualify for commercial use.

```bash
uv run finetune run lecture-advisor --tier pilot --model qwen --seed 42 --mix ultrachat --budget 7
```

Other optional sources can be sampled independently. These examples only inspect or stage data. A source label is a filter, never a rights determination. The OpenHermes example label was observed in the pinned sample. Parquet may download a full shard. For Infinity-Instruct, first obtain access through the [Hub](https://huggingface.co/datasets/BAAI/Infinity-Instruct) and check applicable terms.

```bash
uv run finetune study inspect openhermes
uv run finetune study stage openhermes --model qwen --upstream airoboros2.2
uv run --with pyarrow finetune study stage alpaca --model qwen
```

```bash
uv run --with pyarrow finetune study inspect infinity
printf 'Eligible Infinity upstream label from inspect: '
read -r UPSTREAM
uv run --with pyarrow finetune study stage infinity --model qwen --upstream "$UPSTREAM"
```

If inspection cannot identify labeled conversations, stop that arm. For a supported alternative, substitute its exact short name for `ultrachat` in review, quote and run. Test one source per experiment. A changed base revision requires fresh staging and review.

## 4 · Compare a different lab

Use the lecture-only Qwen control against a lecture-only Meta model. Accept Meta model terms and make sure the account has access. The same Pilot also offers `liquid` on L4 and `mistral` on A100. Check the matrix before choosing. Mistral's offline timeout estimate is $25.20 with a $30 preset admission budget, so the example L4 budget would block it.

```bash
uv run finetune study preflight --model llama
uv run finetune quote lecture-advisor --tier pilot --model llama --seed 42 --budget 7
```

```bash
uv run finetune run lecture-advisor --tier pilot --model llama --seed 42 --budget 7
```

If Meta access or local memory blocks that test, the smaller Liquid alternative is available separately.

```bash
uv run finetune study preflight --model liquid
uv run finetune quote lecture-advisor --tier pilot --model liquid --seed 42 --budget 7
uv run finetune run lecture-advisor --tier pilot --model liquid --seed 42 --budget 7
```

## 5 · Measure before scaling

Enter two **Pilot** IDs. The first must be lecture-only. Choose either a same-model treatment or another lecture-only model as the second. Compare the exports without opening locked cases. Inspect the absolute score, change from each base, regressions by question type and recorded investment. Repeat the local student probes on each candidate. Repeat both arms with `--seed 43` and `--seed 44` only after a promising result.

```bash
printf 'Control Pilot ID: '
read -r CONTROL
printf 'Candidate Pilot ID: '
read -r CANDIDATE
uv run finetune export "$CONTROL"
uv run finetune export "$CANDIDATE"
uv run finetune study compare "$CONTROL" "$CANDIDATE"
uv run finetune study probe "$CONTROL" --local
uv run finetune study probe "$CANDIDATE" --local
uv run finetune rollup --task lecture-advisor --json
```

Enter real cumulative costs from an invoice or ledger, not a timeout quote. Missing costs remain unknown. Repeat for both arms.

```bash
printf 'Run ID: '
read -r RUN_ID
printf 'Actual GPU invoice USD: '
read -r BILL
printf 'Attributed review cost USD: '
read -r REVIEW
uv run finetune value "$RUN_ID" --billed "$BILL" --review-cost "$REVIEW" --json
```

**Reserve for the frozen evaluation decision.** Verification makes up to 1,350 local generations for this Pilot. The local exposure marker is consumed before sending locked prompts, even on interruption. It cannot coordinate multiple machines. A second exposure is exploratory. Human ratings are independent of the mechanical score.

```bash
uv run finetune verify "$CANDIDATE"
uv run finetune examples "$CANDIDATE" --filter regressed --limit 10
uv run finetune lecture-review-pack "$CANDIDATE"
```

The Pilot review packet uses the [eight-dimension rubric](../README.md#human-scorecard). Prepare a separate annotation file as documented there. Preserve the local plan and source pins with the run. Do not regenerate a contract after seeing outcomes.
