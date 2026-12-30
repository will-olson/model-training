# Dataset Card: Synthetic Invoices PDF + Text + PNG (SYNTHETIC / Exploratory)

- **Provenance:** 100% SYNTHETIC / SAMPLE data generated deterministically via seeded Faker + ReportLab.
- **Status:** Exploratory (never modifies locked packs, manifests, or pins).
- **Summary:** 300 multi-currency invoices rendered as PDF, pdftotext, 60 PNG pages, paired JSON ground truth, and doc-to-json supervised rows.
- **Counts:** {"pdfs": 300, "pngs": 60, "train": 220, "selection": 40, "challenge": 40}

## Notes
Validates against doc-to-json (metric=json). All totals computed in integer minor units.
