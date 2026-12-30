# Dataset Card: Vespera Private Support Policy v2.0 (SYNTHETIC — High-ROI Private Knowledge)

- **Rule Spec:** generators/rule_specs/support_policy_v2.yaml
- **Provenance:** 100% SYNTHETIC / SAMPLE data.
- **Counts:** {"train": 2000, "selection": 200, "challenge": 300}

## Why Fine-Tune (Strategic & Economic Case)
Base models cannot know Vespera's private precedence rules (FED-* auth/bug->security, HIPAA export/CSV->data_exposure, PCI settlement switch->fraud_charge) without pasting a ~3,400-token policy on every call. Strictly split-disjoint phrasings prevent n-gram retrieval shortcuts (fixing NZChiefy BLOCKER-001).

## Rule Baseline Result
support_priority_rule accuracy on 300-row challenge = 19.0% (57/300); headroom = 76.0%.
