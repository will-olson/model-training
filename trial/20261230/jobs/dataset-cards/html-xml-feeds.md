# Dataset card: HTML/XML/TSV family: noisy business feeds -> doc-to-json rows

Recorded by Feldy from /workspace/mt-run (local branch bots/data-run-20261230, wave 2 commit e32018c, 04:49 PT). All data SYNTHETIC / SAMPLE.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/multimodal/html_xml_feeds/ |
| Master seed | 20261230 |
| Generator git SHA | d8773e77f1a055380f04c40a20bad3597ce20b71 |
| Contract source | v1.3.1-doc-to-json |
| Manifest counts | {"challenge": 25, "html": 200, "selection": 25, "train": 150, "tsv": 200, "xml": 200} |
| Files | 200 HTML portal pages, 200 XML records, 200 TSV files |
| manifest.json sha256 | 19999b065ba15b2826ddbc8831bca9cde81508c8f903e3091a57d4b479a17297 |
| train_eval.jsonl | 175 rows, splits {"train": 150, "eval": 25}, sha256 d662641f1603ddac81d732c0caac1c43638b54c7048df46cf5f86d186d98eb32 |
| challenge.jsonl | 25 rows, splits {"eval": 25}, sha256 d51b6ffed9f610b231f5ca8f38ab1504a8b050a9e89a6d33ba2b48d2945c5a13 |
| quick_matched.jsonl | 89 rows, splits {"train": 64, "eval": 25}, sha256 9831f858f5f71b0a56982f4780f2c9c3fd76dcf5f47a5267b0fd496109f9f8b3 |
| Row schema | prompt: "Parse this noisy SYNTHETIC HTML order page into strict JSON with keys order_id, vendor, status, currency, subtotal_minor, shipping_minor, total_minor (integer cents)." + HTML. target: JSON with those keys. |

## Use

Closest landed family to a JSON/structured-feed extraction task. Supervised rows use the HTML rendering.

## Limitations

Schema keys are in the prompt and values are in the markup, so a parser or prompted model can likely do it. XML and TSV files are raw sources, not rows. Challenge 25 rows.

Leakage check (Feldy): exact prompt overlap between train and challenge rows is 0.
