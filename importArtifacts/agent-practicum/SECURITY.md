# Security and cost boundaries

- Prefer a dedicated project account and least-privilege credentials. Never submit unapproved data. Review the actual contents of your files. The validator's secret pattern catches only a few common formats.
- Course controllers and artifact-writing jobs receive the Hub secret. Evaluation-only course jobs mount weights read-only. The combined text pilot loads a token to download assets and upload results. It never executes generated code or live CRM actions. A private Hub repo may retain earlier commits. Manage retention at the provider.
- Inspect upstream code before using --sha. The launcher disables custom remote model code in the text pilot, uses safetensors and a fixed revision. Model inputs and dependencies still require review.
- Do not edit a running controller's checkpoint. Cancel controller first, then child jobs. If an ID was lost, reconcile jobs before submitting more work.
- Protect the runs directory and adapter reports. Uploaded examples and their public release copies are separate concerns. Publish only a fresh checkout after reviewing public-files.json, every kit and both HTML files.
- Report security concerns privately to the operator of your deployment. Never post tokens, private logs or data in public issues.
