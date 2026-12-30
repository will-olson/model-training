# Dataset Card: Synthetic 2-Page Quarterly Financial Reports (PDF + Embedded Chart + PNG + Table)

- **Provenance:** 100% SYNTHETIC / SAMPLE data.
- **Contents:** 150 2-page PDFs with embedded Matplotlib bar charts + page-2 ledger tables, pdftotext extracts, 120 PNG page renders, and 150 supervised JSON extraction rows.

## Why Fine-Tune
Multi-page reports mix narrative commentary on page 1 with tabular figures on page 2; small fine-tuned JSON extractors avoid multi-page VLM token costs at scale.
