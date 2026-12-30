"""Regenerate checked-in interfaces or verify them with --check."""

import json
import sys
from pathlib import Path

from model_training.catalog import ModelProfile
from model_training.core.models import JobPlan, PairedReport, RecipeSpec, RunRecord
from model_training.experiments import Experiment

for name, model in {
    "model": ModelProfile,
    "job_plan": JobPlan,
    "experiment": Experiment,
    "recipe": RecipeSpec,
    "receipt": RunRecord,
    "report": PairedReport,
}.items():
    path = Path("schemas") / (name + ".schema.json")
    content = json.dumps(model.model_json_schema(), indent=2) + "\n"
    if "--check" in sys.argv:
        if path.read_text() != content:
            raise SystemExit(f"Stale schema: {path}")
    else:
        path.write_text(content)
