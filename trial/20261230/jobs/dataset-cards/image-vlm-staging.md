# Dataset card: vlm_staging (wave 3, SYNTHETIC / SAMPLE)

Recorded by Feldy from /workspace/mt-run (local branch bots/data-run-20261230, wave 3, generators/multimodal/wave3_mountain.py). All data SYNTHETIC / SAMPLE.

Requires a Vision-Language Model (VLM) recipe — NOT trainable in v1.3.1 text-only LoRA. MadiPeni owns VLM model/recipe growth (/workspace/mt-growth/MODEL_SCOUT.md). Contains 600 deterministic synthetic scanned-look page PNGs + scanned PDFs (rotation -2.2..+2.2 deg, contrast/brightness drift, photocopy blur & speckle) paired with exact integer-cent JSON targets.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/vlm_staging/ |
| Master seed | 20261230 |
| Recipe | vlm_vision_staged_not_in_v1.3.1 |
| manifest.json sha256 | 776257fd9df8418411a209ba0452fd636715e3e9c5d367c6e673ebdf9cd23c91 |
| vlm_pairs.jsonl | 600 rows, splits {"train": 480, "eval": 60, "challenge": 60}, sha256 47f423c3a3b2299313ba77222ad4f64e59d1cd8c31827d32f65d6e688f669284 |
| Files | 600 scanned-look PDFs, 600 scanned-look PNGs |
| Target keys | allowed_cents, billed_cents, bol_id, claim_id, claimed_cents, container_count, copay_cents, covered_cents, deductible_cents, department, doc_type, employee_id, eob_id, freight_cents, gross_cents, hazmat_count, incoterm, insurer_owed_cents, line_count, loss_type, net_cents, order_date, patient_account, pay_date, payable_cents, payment_terms, po_number, policy_id, provider_id, stub_id, subtotal_cents, tax_cents, total_cents, total_customs_cents, total_deductions_cents, total_weight_kg, vendor, vessel |
| Prompt | Inspect this scanned-look purchase_order page image and extract the exact JSON record. Return valid JSON only. |
| Prompt length | mean 113 chars, max 121 chars (chars/4 gives a rough token estimate) |

## Use

Watch-list input for future vision-language evaluation (G5, M2). Not trainable with the current text-only worker.

## Limitations

Images are derived from the five wave 3 text families and share their source documents. Do not treat them as independent evidence.

Leakage check (Feldy): no source PDF appears in two vlm_staging splits. However, all 60 eval and all 60 challenge images are derived from documents in the **training** split of the wave 3 text families. A model trained on the wave 3 text could have seen these documents. Re-split before using these images as a held-out test for such a model.
