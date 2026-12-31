# Branch integration progress

Integration started from remote main `6afcb4b`. The original bot branches remain intact. The selected audit checkers, baseline functions and synthetic anchors originate at `bots/audit-20261230` `bd81a3d`. Five research generators and their shared utilities originate at `bots/data-run-20261230` `4c8e8e2`. The generators have not been cleared as training data. Their source branch reported held datasets and shortcut findings. Their separate requirements pin Faker.

The FineTune preview now displays the existing selection-set rules results for support and reconciliation. The support rules compare queue and escalation, not reason code. These numbers are not a model baseline, locked evaluation, deployment evidence or a paid-job restriction. Estimates and provider charges remain separate.

The remaining work includes clean independent review of generated data, governed dataset identity and hold enforcement, functional SDK selection and locked scoring, safe inclusion of compatible model profiles, and end-to-end vision-worker verification. No paid validation has been performed during this integration.

The reconciliation rules baseline also now emits the reference field `invoice_id` and gives missing values precedence over mismatches, matching the bundled task contract. Previously the baseline could count correct rules outputs as wrong. The integration worktree began from a clean `6afcb4b` checkout. Full main test verification requires the separately imported Stanford lecture corpus, which is not included in this checkout.

The default reconciliation offer points to structured invoice/payment comparison, although its prior menu title described evidence extraction. The preview now describes the actual default dataset. The originally unselectable `reconciliation-messy` offer is now exposed as the separate `reconcile-evidence` task. New reconciliation Pilot contracts now use a prompt matching the structured dataset. Older frozen contracts retain their original prompt and remain verifiable under their original comparison conditions. Their baseline selection should be interpreted in that context.

## Reproduction and source snapshot safeguards

The Stanford corpus was imported locally from the pinned source. Its two input SHA-256 values matched the repository's pins. It remains gitignored, and import does not establish rights or human review. Five held text families were regenerated with matching train, challenge, Quick and Pilot hashes. Kestrel reproduced only with its historical v3.0 spec from `87aba4b`. The source manifest names v3.1 even though its checked-in samples and the reproduced rows say v3.0. This metadata discrepancy remains significant.

The shared service now refuses 19 exact raw training-file hashes recorded as held in source manifests, including raw-only multimodal snapshots. Fifteen canonical row hashes cover the regenerated support, reconciliation, document and tool training variants, including reserialized files and in-memory uploads with the same row order. This is a specific snapshot registry, not a general detector for modified, subsetted or reordered datasets. Raw-only snapshots are not recognized after reserialization or upload. These holds are linked to the source bot audit; they do not apply to other similarly named datasets on main. Planning and submission share the same check because submission replans.

The SDK evaluator previously replaced its functional safety results with zero placeholders in one configured path. That path now remains inconclusive until functional baseline selection is implemented, and no AST-derived per-row flags are presented as functional results.

On the fetched `6afcb4b` baseline with the pinned Stanford corpus imported, the repository test suite completed with 474 passed and 8 skipped before the additional snapshot and SDK guard changes. The subsequently added focused checks passed separately. The audit and spec-pin checks are now included in `codex/scripts/verify.sh`. The file inventory at `codex/artifacts/branch-integration/inventory.json` records a disposition for 293 source-branch paths. Its byte comparison is not a line-by-line semantic review. The pinned source trees retain historical material and deferred research.

## Job and VLM review

The existing `finetune rollup` already covers task-level attempts and recorded costs, so a second bot-specific ledger was not introduced. Its status classification was corrected so running and scheduling jobs are not counted as failures. Rollup rows now include their dataset fingerprints, with canceled and unknown-bill counts.

The bot VLM branch is not yet safe to promote. Its plan fingerprints the JSONL but not the image bytes, allowing image contents to change after quoting. Its image-staging path and mounted dataset behavior need model- and provider-level verification, and the branch does not add Pillow to the remote worker requirements. The original branch remains intact for a separate implementation and review.

The `reconcile-evidence` task now exposes the existing messy remittance pack separately from `reconcile`, with distinct preset, dataset and verification prompt. Its safety gate reads the pack's `disposition` field and rejects observed false matches. The support safety gate now treats equivalent JSON objects consistently regardless of key order or whitespace. Portfolio Pilot quote checks now validate the evaluation pack before contacting the provider. New portfolio Pilot contracts now bind the evaluation manifest before training. Historical portfolio contracts remain readable, but results without the pre-training manifest pin are inconclusive and cannot support a qualifying new verification.

## Model scout

Four Qwen profile shapes were adapted from `bots/models-growth-20261230` at `3e0d2d0` with their training methods disabled until worker validation. A read-only Hub metadata check returned the following model revisions and Apache-2.0 license tags. These are observations, not immutable default revision pins or proof that the weights fit a particular GPU.

| Repository | Observed revision | Architecture |
|---|---|---|
| Qwen/Qwen3-4B | `1cfa9a7208912126459214e8b04321603b3df60c` | Qwen3ForCausalLM |
| Qwen/Qwen3-8B | `b968826d9c46dd6066d109eabc6255188de91218` | Qwen3ForCausalLM |
| Qwen/Qwen3-14B | `40c069824f4251a91eefaf281ebe4c544efd3e18` | Qwen3ForCausalLM |
| Qwen/Qwen2.5-Coder-7B-Instruct | `c03e6d358207e414f1eca0bb1891e29f1db0e242` | Qwen2ForCausalLM |

These candidates remain unavailable for training until their tokenizer, templates, PEFT target modules, hardware requirements and actual training/export path are checked. The multimodal Muse Glimmer profile is not installed as a causal model. Check each model card and license at the revision used before any job.

## Selection-set retrieval checks on current main packs

An exact word-trigram nearest-neighbor baseline was run using only the training split as the retrieval corpus and the separate Pilot selection split for scoring. On `recipes/support-escalation/pilot.jsonl` (raw SHA-256 `b3d9c722e15769c550f9ea145b84bfe62562da5698194a9694e69ef74f016f73`), it matched the complete target on 160/160 selection rows. On `recipes/reconciliation-messy/pilot.jsonl` (raw SHA-256 `1aa60990cb1ac8e869812a7c0ff8683fdd9de1700d8e839193e3866e7eba7d47`), it also matched 160/160. These are selection results, not locked-test or customer-data results. They do not establish that the same retrieval approach generalizes to real tickets or remittances. The saturated selection sets cannot discriminate performance at the ceiling. The CLI displays these recorded results only when the canonical row hash matches the audited Pilot inputs.

Reproduce each with `uv run python -m generators.audit_independent.retrieval_baseline recipes/TASK/pilot.jsonl recipes/TASK/pilot.jsonl --exact --train-only`, replacing TASK with `support-escalation` or `reconciliation-messy`. `api-snippets` obtained 0/160 exact matches under the same retrieval procedure, but its generated function names and resource identifiers vary per case. This does not establish coding difficulty or functional correctness.

## Public support benchmark investigation

A public BANKING77 training-only selection experiment produced a 62/160 exact train-only trigram retrieval score, compared with 160/160 on the bundled synthetic support selection. This is a promising source for further benchmark design, not model or business validation. The licensed source, attribution, hashes, deterministic split, limitations and reproduction instructions are recorded in `codex/artifacts/branch-integration/banking77-research.md`. The public test split was not downloaded or evaluated.

The bot's offline eval-only JSON scorer was adapted as a research tool. It now refuses duplicate dataset IDs, duplicate prediction keys and unknown prediction IDs. Its model name is supplied by the operator and it does not establish prediction provenance. Its dry-run target-as-prediction mode checks scoring wiring only.

## Regression and local hardware record

The later full pytest run completed with 492 passed, 8 skipped and 2 failed. The failures were API/CLI catalog tests that still expected seven tasks after `reconcile-evidence` was added. Their expected task sets were updated in `fe86925`; `pytest --last-failed -q` then passed both. A separate post-fix set of 24 audit, data, SDK, snapshot and profile tests passed. The full suite was not rerun a third time after the test update and subsequent documentation changes. Schema checks, JavaScript syntax checks and a wheel build also passed earlier in this integration.

The integration environment had no NVIDIA GPU and approximately 2.2 GiB free workspace disk when checked. No production-weight model loading, GPU training, VLM job or paid job was run here. The original bot VLM branch passed 11 focused tests after installing Pillow in an isolated environment, but model/provider behavior and image-byte binding remain unverified.

A portable train/selection overlap diagnostic was adapted from the bot's workspace-specific audit approach. It reports normalized exact matches, shared IDs and word-trigram Jaccard matches without printing prompts. On the current support Pilot it found 0 exact and 160/160 near matches at 0.70, heavily influenced by a shared policy instruction. On the BANKING77 research subset it found 0 exact and 1/160 near matches. These are diagnostics, not proof of semantic independence or directly comparable scores.

## Support ticket text overlap

A subsequent format-aware check removed the shared policy and generated family/case markers from the current support Pilot. The 1,200 training rows contain 16 unique ticket texts. All 160 selection rows repeat those training ticket texts and their associated reference JSON. This is stronger evidence of selection leakage than the earlier trigram result. The finding applies to the Pilot file with raw SHA-256 `b3d9c722e15769c550f9ea145b84bfe62562da5698194a9694e69ef74f016f73`; it does not inspect or make a claim about the locked file or a customer's data. Reproduce with `uv run python codex/scripts/audit_support_selection.py recipes/support-escalation/pilot.jsonl`. The Pilot preview reports the count for the matching canonical dataset hash. A representative, independently authored selection and locked set is needed for a meaningful support validation.
