# Dataset Card: Synthetic Bank Statements PDF + Text + PNG (SYNTHETIC / Exploratory)

- **Provenance:** 100% SYNTHETIC / SAMPLE data generated deterministically via seeded Faker + ReportLab.
- **Status:** Exploratory (never modifies locked packs, manifests, or pins).
- **Summary:** 250 multi-transaction bank statements with running integer-cent balances, pdftotext extracts, 50 PNG pages, and paired JSON summary extraction rows.
- **Counts:** {"pdfs": 250, "pngs": 50, "train": 180, "selection": 35, "challenge": 35}

## Notes
Validates against doc-to-json (metric=json).
