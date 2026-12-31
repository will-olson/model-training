"""Reproduce audited synthetic bot snapshots into a new local directory.

Research only. Matching bytes do not clear a held dataset for training.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from generators.gold_core.migrated_private import migrate_kestrel_reconcile, migrate_vespera_doc, migrate_vespera_tools
from generators.gold_core.migrated_support import migrate_support_family


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", choices=("vespera-support", "support-escalation", "vespera-doc", "vespera-tools", "kestrel"))
    parser.add_argument("--out", type=Path, required=True, help="New output directory")
    args = parser.parse_args()
    if args.out.exists() or args.out.is_symlink():
        parser.error("Output path already exists. Choose a new directory.")
    if args.family == "vespera-support":
        result = migrate_support_family("vespera_support", args.out, 20261230)
    elif args.family == "support-escalation":
        result = migrate_support_family("support_escalation", args.out, 20261247)
    elif args.family == "kestrel":
        historical = Path(__file__).resolve().parents[2] / "generators/rule_specs/historical/reconcile_house_rules_v3_0.yaml"
        result = migrate_kestrel_reconcile(20261230, args.out, spec_path=historical)
    else:
        generator = {"vespera-doc": migrate_vespera_doc, "vespera-tools": migrate_vespera_tools}[args.family]
        result = generator(20261230, args.out)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
