# Reconciliation evidence (messy)

Versioned companion to the deterministic `reconciliation` control pack.
Extracts grounded invoice references, minor-unit amounts, currency, and
verbatim evidence spans from remittance notes. Deterministic code checks
totals; ambiguity requires review. No money movement or ledger writes.

Quick: 64 train / 32 eval. Pilot: 1,200 train / 160 selection / 200 locked
across 40 held-out families.