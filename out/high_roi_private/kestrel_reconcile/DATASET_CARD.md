# Dataset Card: Kestrel House-Rules Reconciliation v2.0 (SYNTHETIC — High-ROI Private Knowledge)

- **Rule Spec:** generators/rule_specs/reconcile_house_rules_v2.yaml
- **Provenance:** 100% SYNTHETIC / SAMPLE data.
- **Counts:** {"train": 1500, "selection": 150, "challenge": 200}

## Why Fine-Tune (Strategic & Economic Case)
Base models cannot know Kestrel's proprietary tolerance bands (USD <=50c non-VIP match, KCH-VIP zero tolerance, EUR SEPA <=100c match, GBP zero tolerance, SWIFT 1500/2500c fee review). Fine-tuning embeds house tolerance rules with zero false matches.

## Rule Baseline Result
Generic exact-match rules misclassify every USD/EUR tolerance auto-match AND every VIP/GBP zero-tolerance exception.
