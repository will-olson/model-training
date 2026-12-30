#!/usr/bin/env python3
"""Reusable CLI entrypoint for NZChiefy's independent audit toolkit.

Usage:
  python3 generators/audit_independent/cli.py sweep
  python3 generators/audit_independent/cli.py labels
  python3 generators/audit_independent/cli.py multimodal
  python3 generators/audit_independent/cli.py specs
  python3 generators/audit_independent/cli.py planted
  python3 generators/audit_independent/cli.py all
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

COMMANDS = {
    "index": ["build_locked_index.py", "add_locked_groups.py"],
    "sweep": ["run_sweep.py"],
    "labels": ["label_and_spec_audit.py"],
    "multimodal": ["multimodal_and_workflow_audit.py"],
    "specs": ["spec_consistency_audit.py"],
    "planted": ["planted_error_test.py"],
}


def run_scripts(names):
    for s in names:
        p = HERE / s
        print(f"\n>>> Running {p.name} ...")
        r = subprocess.run([sys.executable, str(p)], check=False)
        if r.returncode != 0:
            sys.exit(r.returncode)


def main():
    parser = argparse.ArgumentParser(description="Independent audit CLI for model-training data runs.")
    parser.add_argument("stage", choices=[*COMMANDS.keys(), "all"], help="Audit stage to run.")
    args = parser.parse_args()
    if args.stage == "all":
        for stage in ("index", "sweep", "labels", "multimodal", "specs", "planted"):
            run_scripts(COMMANDS[stage])
    else:
        run_scripts(COMMANDS[args.stage])


if __name__ == "__main__":
    main()
