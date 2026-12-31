# Dataset card: PDF family: 2-page quarterly financial reports -> doc-to-json rows

Recorded by Feldy from /workspace/mt-run (local branch bots/data-run-20261230, wave 2 commit e32018c, 04:49 PT). All data SYNTHETIC / SAMPLE.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/multimodal/quarterly_reports/ |
| Master seed | 20261230 |
| Generator git SHA | d8773e77f1a055380f04c40a20bad3597ce20b71 |
| Contract source | v1.3.1-doc-to-json |
| Manifest counts | {"challenge": 20, "pdfs": 150, "pngs": 120, "selection": 20, "train": 110} |
| Files | 150 2-page PDFs with embedded charts and page-2 ledger tables, 150 pdftotext extracts, 120 PNG renders, 150 embedded chart images |
| manifest.json sha256 | 014f583cbcde23f651414f227ba79ab8f14f890c90f3e331f79adc92dd3a78b7 |
| train_eval.jsonl | 130 rows, splits {"train": 110, "eval": 20}, sha256 9e2934d0fc5e6d3cd575fcfd08b193c967b31c5a254e351dd69458e73a73b238 |
| challenge.jsonl | 20 rows, splits {"eval": 20}, sha256 9f06fe1731c85c8e9b77584074932f98d5bb9fbb5eac18cc36728c8504b6db1b |
| quick_matched.jsonl | 84 rows, splits {"train": 64, "eval": 20}, sha256 4dfff1019fae86626648fd9b97092a6a4a7ffa5186fcd9420f9e0bc052cec1df |
| Row schema | prompt: "Extract financial report metrics from this 2-page SYNTHETIC PDF text into JSON with keys report_id, currency, total_rev_minor, total_net_minor, best_quarter, worst_quarter (integer minor units)." + text. target: JSON with those keys. |
| gold_anchor_60.jsonl | 60 rows, sha256 d637fe927b7e3f3f0dfc043df315c912a7d16b7a5bfbfdcf7f03af310e86428b |

## Use

Multi-page document extraction on text extracts; PNG renders for a future image eval.

## Limitations

Keys are in the prompt; totals are stated in the executive summary. best/worst quarter use FY_Qn labels. Challenge 20 rows, so one row is 5 points.

Leakage check (Feldy): exact prompt overlap between train and challenge rows is 0.
