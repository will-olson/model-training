# Branch integration progress

Integration started from remote main `6afcb4b`. The original bot branches remain intact. The selected audit checkers, baseline functions and synthetic anchors originate at `bots/audit-20261230` `bd81a3d`. Five research generators and their shared utilities originate at `bots/data-run-20261230` `4c8e8e2`. The generators have not been cleared as training data. Their source branch reported held datasets and shortcut findings. Their separate requirements pin Faker.

The FineTune preview now displays the existing selection-set rules results for support and reconciliation. The support rules compare queue and escalation, not reason code. These numbers are not a model baseline, locked evaluation, deployment evidence or a paid-job restriction. Estimates and provider charges remain separate.

The remaining work includes clean independent review of generated data, governed dataset identity and hold enforcement, functional SDK selection and locked scoring, safe inclusion of compatible model profiles, and end-to-end vision-worker verification. No paid validation has been performed during this integration.

The reconciliation rules baseline also now emits the reference field `invoice_id` and gives missing values precedence over mismatches, matching the bundled task contract. Previously the baseline could count correct rules outputs as wrong. The integration worktree began from a clean `6afcb4b` checkout. Full main test verification requires the separately imported Stanford lecture corpus, which is not included in this checkout.

The default reconciliation offer points to structured invoice/payment comparison, although its prior menu title described evidence extraction. The preview now describes the actual default dataset. Its alternate `reconciliation-messy` offers share a model and tier with the default but cannot be independently selected through the current model-only chooser. New reconciliation Pilot contracts now use a prompt matching the structured dataset. Older frozen contracts retain their original prompt and remain verifiable under their original comparison conditions. Their baseline selection should be interpreted in that context.

## Reproduction and source snapshot safeguards

The Stanford corpus was imported locally from the pinned source. Its two input SHA-256 values matched the repository's pins. It remains gitignored, and import does not establish rights or human review. Four held text families were regenerated from bot source `4c8e8e2`; their train, challenge, Quick and Pilot file hashes all matched the corresponding source manifests. Regeneration of `kestrel_reconcile` did not reproduce its recorded hashes, so its canonical row identities remain unverified.

The shared service now refuses 19 exact raw training-file hashes recorded as held in source manifests, including the unreproduced snapshots. Twelve additional canonical row hashes cover the regenerated support, document and tool training variants, including reserialized files and in-memory uploads with the same row order. This is a specific snapshot registry, not a general detector for modified, subsetted or reordered datasets. Raw-only snapshots are not recognized after reserialization or upload. These holds are linked to the source bot audit; they do not apply to other similarly named datasets on main. Planning and submission share the same check because submission replans.

The SDK evaluator previously replaced its functional safety results with zero placeholders in one configured path. That path now remains inconclusive until functional baseline selection is implemented, and no AST-derived per-row flags are presented as functional results.

On the fetched `6afcb4b` baseline with the pinned Stanford corpus imported, the repository test suite completed with 474 passed and 8 skipped before the additional snapshot and SDK guard changes. The subsequently added focused checks passed separately. The audit and spec-pin checks are now included in `codex/scripts/verify.sh`. The file inventory at `codex/artifacts/branch-integration/inventory.json` is a byte comparison, not a completed semantic review. It records 293 source-branch paths, including 237 not yet integrated, 12 needing comparison, and 44 identical at integration commit `e6daef1`.

## Job and VLM review

The existing `finetune rollup` already covers task-level attempts and recorded costs, so a second bot-specific ledger was not introduced. Its status classification was corrected so running and scheduling jobs are not counted as failures. Rollup rows now include their dataset fingerprints, with canceled and unknown-bill counts.

The bot VLM branch is not yet safe to promote. Its plan fingerprints the JSONL but not the image bytes, allowing image contents to change after quoting. Its image-staging path and mounted dataset behavior need model- and provider-level verification, and the branch does not add Pillow to the remote worker requirements. The original branch remains intact for a separate implementation and review.
