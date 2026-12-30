# Gold anchor datasets

Author: MadiPeni (Growth). Written 2026-12-30 PT. Public datasets proposed as external anchors to calibrate the synthetic families that pass the gold gate (`proposals/GOLD_GATE_MODEL_MAP.md`). Nothing was imported into the repo. Metadata was read from public Hugging Face and official pages on 2026-12-30; no dataset was downloaded except the small BFCL category files used to count rows.

An anchor is used for evaluation and calibration only. It does not replace the synthetic challenge sets, and it is not mixed into training unless separately reviewed.

## 1. CORD v2: receipt image to JSON (doc-to-JSON / forms)

- **Repo:** [naver-clova-ix/cord-v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2), revision `7f0115a4b758a71d6473b8d085751692da2fef98`, ungated.
- **License:** CC BY 4.0. The dataset card lists `license: cc-by-4.0` ([card](https://huggingface.co/datasets/naver-clova-ix/cord-v2/raw/main/README.md)); the official repository says "This work is licensed under a Creative Commons Attribution 4.0 International License" ([github.com/clovaai/cord](https://github.com/clovaai/cord)). Commercial use is allowed; attribution is required. No share-alike clause.
- **Size and splits:** 1,000 receipts: train 800, validation 100, test 100 ([datasets-server info](https://datasets-server.huggingface.co/info?dataset=naver-clova-ix/cord-v2); [official README table](https://github.com/clovaai/cord/blob/master/README.md)). Features: `image`, `ground_truth`. The official README says the released sample has `store_info`, `payment_info` and `etc` removed "due to Indonesian legal issues".
- **Fits:** vespera_doc_to_json, which passes the gold gate. mm_invoices and mm_bank_statements are similar doc-to-JSON families, but the gold-gate report does not cover them yet. CORD is receipt images, so image use waits for a VLM path.
- **Calibration:**
  - Metric: field-level exact match and JSON validity on the 100-row test split, compared with the same metric on `vespera_doc_to_json/challenge.jsonl`.
  - Slice: totals and line items (subtotal, tax, total) to compare against the synthetic integer-minor-unit fields.
  - Use: if a model scores well on synthetic invoices but poorly on CORD receipts, the synthetic set is easier than real documents. Report both; do not average them.
  - CORD is image-only input. For the current text-only worker, use the OCR text inside `ground_truth` if present, and label that as an OCR-text comparison.

## 2. Spider: text-to-SQL

- **Repo:** [xlangai/spider](https://huggingface.co/datasets/xlangai/spider), revision `0c350918f3f29ec754f1181c65cdce76cd6c133c`, ungated.
- **License:** CC BY-SA 4.0. The card lists `license: cc-by-sa-4.0` ([card](https://huggingface.co/datasets/xlangai/spider/raw/main/README.md)); the official site says the dataset is "distributed under the CC BY-SA 4.0 license" ([yale-lily.github.io/spider](https://yale-lily.github.io/spider)). Commercial use is allowed; attribution is required, and adapted material must be shared under the same license. Keep Spider separate from repo data so share-alike does not spread to synthetic sets.
- **Size and splits:** train 7,000, validation 1,034 ([datasets-server info](https://datasets-server.huggingface.co/info?dataset=xlangai/spider)). The hidden test set is not included. Features: db_id, query, question, token columns.
- **Fits:** sql_challenge, which the gold gate marks **FAIL** (schema_validate_failed) in `trial/20261230/QUALITY_REPORT.md` at `fe7abb5`. Use Spider only after that family passes, or as an external reference meanwhile.
- **Calibration:**
  - Metric: execution accuracy, the same idea as the repo `sql` metric, on the 1,034-row validation split, next to `sql_challenge/challenge.jsonl` (400 rows).
  - Slice: by SQL hardness if computed with Spider's evaluation script, and by database, since validation databases are unseen in training.
  - Use: compare base and tuned models on both. A gain on synthetic SQL that does not appear on Spider suggests the synthetic set rewards template learning.

## 3. Berkeley Function Calling Leaderboard (BFCL): tool calling

- **Repo:** [gorilla-llm/Berkeley-Function-Calling-Leaderboard](https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard), revision `61fc0608cfd831fcfbbaa676ebdfef0ed963eeda`, ungated.
- **License:** Apache 2.0 (`license: apache-2.0` on the [dataset card](https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard/raw/main/README.md)). Commercial use is allowed; Apache 2.0 requires keeping the license and NOTICE when redistributing.
- **Size:** evaluation categories stored as JSON files. Row counts measured by counting lines in the downloaded files: simple 400, multiple 200, parallel 200, parallel_multiple 200, irrelevance 240, live_simple 258, multi_turn_base 200, multi_turn_miss_func 200, multi_turn_miss_param 200, multi_turn_long_context 200, sql 100, rest 70. There are no train/validation/test splits; it is an evaluation set. Reference answers are in `possible_answer/` for most categories.
- **Fits:** tool_router and vespera_tools, which pass the gold gate. Workflows are not in the gold-gate report.
- **Calibration:**
  - Metric: AST match for single-turn categories, and correct refusal on irrelevance; for multi-turn, end-state or trajectory match using BFCL's own checker.
  - Slice: simple vs multiple (choosing among tools), irrelevance (should not call a tool), multi-turn.
  - Use: compare with `tool_router/challenge.jsonl` and the workflow suites. Note the audit's SOFT finding that typo noise corrupts tool names in tool_router.

## Checked and dropped

| Dataset | Reason |
|---|---|
| FUNSD ([nielsr/FUNSD](https://huggingface.co/datasets/nielsr/FUNSD)) | Dropped: non-commercial. Official terms: "Use of the FUNSD Dataset is solely for non-commercial, research and educational purposes." ([FUNSD license](https://guillaumejaume.github.io/FUNSD/work/)). The HF mirror has no license tag. |
| DocVQA | Not used: the HF copies carry different tags ([lmms-lab/DocVQA](https://huggingface.co/datasets/lmms-lab/DocVQA) apache-2.0, [vidore/docvqa_test_subsampled](https://huggingface.co/datasets/vidore/docvqa_test_subsampled) mit), and I could not confirm the original dataset license from [docvqa.org](https://www.docvqa.org/datasets/docvqa). Treat as unclear until the original terms are checked. |
| Salesforce/xlam-function-calling-60k | Not used: gated (auto) on HF, although tagged cc-by-4.0. |

## Suggested order

1. BFCL against tool_router and vespera_tools, text only.
2. CORD against vespera_doc_to_json.
3. Spider against sql_challenge only after sql_challenge passes the gold gate.
