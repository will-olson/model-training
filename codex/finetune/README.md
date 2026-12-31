# FineTune · launch, verify, account for the investment

Run `uv run finetune` from this checkout. Start without a token and choose a task by number or key. **For two independent lab trials, try Meta SQL and Mistral clauses.** The examples are public or synthetic and the adapter and staged dataset are private. Check terms before using any data or weights commercially.

| Task | Model | Quick / Pilot offline timeout estimate | How success is scored |
|---|---|---|---|
| sql | [Meta Llama 3.2 3B Instruct](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct) | $1.05 / $6.30 | Query results match on bounded fixtures. Accept Meta terms for the connected account. |
| tools | [NVIDIA Llama 3.1 Nemotron Nano 4B v1.1](https://huggingface.co/nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1) | $6.30 / $33.60 | Exact JSON tool and arguments, clarification or refusal. No API calls execute. |
| clauses | [Mistral 7B Instruct v0.3](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3) | $6.30 / $33.60 | Exact quote list in a contract excerpt, including absent language. No legal conclusions. |
| support | Meta Llama 3.2 3B Instruct | $1.05 / $6.30 | Synthetic queue, escalation and reason-code JSON. Meta access required. |
| reconcile | Mistral 7B Instruct v0.3 | $6.30 / $33.60 | Synthetic structured invoice and payment comparisons. No payments execute. |
| reconcile-evidence | Mistral 7B Instruct v0.3 | $6.30 / $33.60 | Synthetic remittance-evidence JSON and review disposition. No payments execute. |
| sdk | Mistral 7B Instruct v0.3 | $6.30 / $33.60 | Synthetic Python request builders. Functional Pilot verification remains inconclusive until isolated functional baseline selection is supported. |
| lecture-advisor | Mistral 7B Instruct v0.3 by default | See live quote | Lecture-backed answers and citations. Source corpus and rights require review before use. |

Figures are fallback rates at the time of implementation. Check the live quote each time. The [SQL pack](../../recipes/sql-query/README.md) derives from b-mc2/sql-create-context. The [contract pack](../../recipes/clause-extract/README.md) uses CUAD-derived data. Follow the attribution and rights notes in the packs. The [tool pack](../../recipes/tool-router/recipe.yaml) uses generated templates with only four distinct locked target strings. For tools especially, check transfer with fresh cases using [Specialize](../specialize/usage.md).

## From example to private adapter

1. Use E to cycle through training examples and D to inspect source and limits. Quick uses 64 training and 32 evaluation rows. Pilot uses 1,200 training and 160 selection rows with 200 separate locked cases.
2. Choose a tier. The service checks configured credentials or asks for hidden session input. Never send tokens through chat, arguments or Git. Use a [fine-grained token](https://huggingface.co/docs/hub/en/security-tokens) with the necessary Jobs, private repository and model access. A live quote does not create repositories.
3. For Pilot, first approve a local readiness check. It may download many gigabytes of model weights and dependencies. It loads the pinned base and generates a token. CPU float32 can require over 32 GB with overhead. This checks the base and cannot guarantee the full verification will fit or finish quickly. Decline to stop without submitting a job.
4. Review account, revision, input fingerprints, GPU and rate. A timeout estimate is an admission check. Hugging Face determines the bill. Confirm a single paid launch explicitly. Inputs and price are checked again. Changed terms require fresh review.
5. Watch the provider status. Type L, D or C followed by Enter for logs, detach or cancellation. Closing the terminal leaves the remote job running. Only the provider can confirm termination. The CLI exports the adapter on completion. Inspect changed cases and record investment from the result menu.

### Direct commands

~~~bash
uv run finetune list --json
uv run finetune show sql
uv run finetune show clauses --tier pilot
uv run finetune quote sql --budget 2
uv run finetune quote clauses --tier pilot
~~~

Each of the following is an independent, interactive paid workflow. Choose only the task and tier you intend to run. Pilot does not require buying Quick first.

~~~bash
uv run finetune run sql
uv run finetune run clauses
uv run finetune run sql --tier pilot
uv run finetune run clauses --tier pilot
~~~

Use `--budget` to lower a preset's admission threshold. Rerunning the identical plan reuses the existing submission in the same registry. If delivery is uncertain use `runs --sync`, check the provider, and resolve outstanding jobs before changing a plan or switching checkouts.

~~~bash
uv run finetune runs --sync
uv run finetune watch RUN_ID
uv run finetune logs RUN_ID --tail 50
uv run finetune logs RUN_ID --follow
uv run finetune cancel RUN_ID
uv run finetune export RUN_ID
uv run finetune result RUN_ID --json
uv run finetune verify RUN_ID
uv run finetune examples RUN_ID --filter regressed --limit 5
~~~

List, show, quote, runs, export, result, examples and value accept `--json`. Keep JSON private since task examples and run locations may be included. Launch and cancel require a terminal and confirmation. Use `result` to read cached evidence without a provider request. Other task families remain accessible via `train jobs` and `specialize`.

## How to decide whether training helped

Quick results and Pilot selection scores are descriptive. Only Pilot runs launched with a frozen v1.2 contract qualify for verification. After delivery choose V or run `verify`. This performs **720 local generations** on the first verification. It never purchases another GPU job.

- Run the pinned base with two prompt variants on the 160 selection examples. Lock the higher-scoring prompt with a deterministic tie break. Record its digest and the held-out IDs before the paired inference.
- Use identical inputs, template and greedy decoding with the adapter disabled and enabled on 200 locked cases. Score using the existing bounded graders. Report wins, losses and a paired 95% interval from 1,000 resamples of declared groups.
- Require valid evidence, at least 40 declared groups, at least 10 percentage points of gain, a positive lower bound and no regression in tracked safety groups. Missing proof or an invalid export cannot qualify. Inspect failure rows even after a pass.
- On clauses, empty answers alone score 147/200. Require improvement on present clauses and a total score strictly above that shortcut. Check the absent subset separately. On SQL, execution equivalence applies only to supplied fixtures.
- Reopening a verification reads the original report. New verification of the same frozen pack in the same registry is exploratory. This local marker cannot detect reuse elsewhere. Public benchmarks and declared groups do not guarantee independence or transfer to customer data. Keep private test cases unseen until the final business decision.

Use X on a verified result for up to three paired examples with regressions first. The examples command accepts `--filter improved`, `regressed`, `unchanged` or `all`. These predictions are from the local locked comparison. Quick and selection reports retain only correctness flags.

The CLI stores the pre-training contract under `runs/finetune-plans/`. The original export remains intact. Selection metadata, locked predictions, flags and investment history live under `runs/RUN_ID/finetune/`. Local hashes detect accidental changes. They do not authenticate a machine against a malicious editor. Preserve these files and the registry together. Never commit them.

## Investment and value

Record **cumulative** USD for one run. The following amounts are hypothetical examples. Replace them with actual invoice data, evaluation costs and measured incremental benefits over the same operating period.

~~~bash
uv run finetune value RUN_ID --billed 4 --other-cost 6
uv run finetune value RUN_ID --volume 1000 --per-correct 0.50 --extra-per-case 0.01
uv run finetune value RUN_ID --realized 35
uv run finetune runs --json
~~~

- `--billed` is the operator-entered training invoice. `--other-cost` covers additional costs incurred. Omitted other cost defaults to zero. Unknown invoices remain missing. Corrections replace the specified totals and retain local history.
- `--realized` is independently measured gross incremental benefit, such as audited reductions in review minutes multiplied by a loaded labor rate. Include actual incremental operating costs in other costs for the same period. Reported net equals benefit minus recorded investment. ROI divides that net by positive investment. Neither metric verifies the underlying financial inputs.
- Forecasts require a first-use passing locked result. Expected extra correct cases equal volume times measured gain. Contribution per case equals gain times value per extra correct answer minus incremental serving cost. Forecast net subtracts recorded investment. Break-even rounds investment divided by positive contribution up to a whole case. Avoid counting the same expense twice. Endpoints use only gain uncertainty and assume unchanged case mix and prices.
- `runs` lists compatible presets across the registry, including failed attempts. Its cost sum includes entries with a recorded bill. Its net subtotal includes only runs with both recorded cost and benefit. Do not infer profitability from incomplete entries.

If the test fails, examine paired mistakes before changing data or funding another attempt. If the prompted base already performs well, use the prompt. A benchmark pass with negative net benefit warrants an economic review before deployment.

### Research datasets and rules checks

The task preview displays the available selection-set rules checks for support and reconciliation. Support checks queue and escalation only. These are free comparisons, and they do not measure a model or establish performance on locked or customer data. The experimental generators and independent checks under [generators](../../generators/README.md) come from the bot audit and data branches. Their synthetic examples are research fixtures. Known shortcut findings remain open, and generated datasets require independent review before being used to justify a paid job.

### Remittance evidence research job

The `reconcile` task compares structured invoice and payment records. The separately selectable `reconcile-evidence` task uses the existing synthetic `reconciliation-messy` pack and Mistral 7B to extract remittance evidence for human review. It scores the reference JSON, including its disposition, on synthetic cases. No money or ledger entries are changed. Preview with `uv run finetune show reconcile-evidence` and request a live quote with `uv run finetune quote reconcile-evidence`. A quote is not a paid launch. These demonstrations are not independently reviewed customer data.

The current bundled support and remittance-evidence Pilot selection sets both scored 160/160 under train-only exact trigram retrieval. The Pilot previews show this finding when the audited dataset hash matches. These selection sets provide limited room to compare approaches, so use more independent examples before funding a performance claim. See [the integration notes](../updates/branch-integration.md) for the reproduction command and scope.

For the currently bundled support Pilot, the selection problem is stronger than high trigram similarity. After removing the policy and generated family/case markers, all 160 selection tickets repeat one of 16 training ticket texts with the same target. Run `uv run python codex/scripts/audit_support_selection.py recipes/support-escalation/pilot.jsonl` to reproduce this finding. It does not inspect the locked set.
