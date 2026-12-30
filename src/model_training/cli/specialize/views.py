"""Line-oriented views usable in narrow terminals and without color."""

import shutil
import textwrap
import unicodedata

import typer

from model_training.core.auth import redact_secrets


def say(text="", *, error=False):
    width = max(20, min(88, shutil.get_terminal_size().columns - 1))
    for line in redact_secrets(str(text)).split("\n"):
        safe = "".join(c if c.isprintable() else " " for c in line)
        # Reserve an extra cell for wide glyphs in mixed-language prompts.
        if any(unicodedata.east_asian_width(c) in "WF" for c in safe):
            available = width // 2
        else:
            available = width
        typer.echo(
            textwrap.fill(
                safe, available, subsequent_indent="  ", break_on_hyphens=False
            ),
            err=error,
        )


def summary(data):
    say(f"\n{data['preset']}  ·  {data['model']}")
    say(data["run_id"])
    say(
        f"\nCorrect    {data['before']}/{data['n']} → {data['after']}/{data['n']}   "
        f"{100 * data['gain']:+.1f} pp"
    )
    for name, group in sorted(data["groups"].items()):
        say(f"  {name:<10} {group['before']} → {group['after']} of {group['n']}")
    say()
    say(" · ".join(f"{count} {key}" for key, count in data["counts"].items()))
    low, high = data["interval"]
    if low == high:
        say(
            "No spread in the bootstrap interval. Repeated rows can overstate certainty."
        )
    else:
        say(f"Paired 95% interval   {low * 100:+.1f} to {high * 100:+.1f} pp")
    say(data["warning"])
    if not data["examples_verified"]:
        say("Matching examples unavailable. Showing verified scores only.")
    if data.get("unique_references") and data["recipe"] == "tool-router":
        say(
            f"{data['n']} rows · {data['unique_references']} distinct reference answers"
        )
    if data["recipe"] == "tool-router":
        say("Offline JSON checks only. No tools executed.")
    if "Orchestrator" in data["model"]:
        say("Research and development only.")
    say("\nNext    " + data["next_step"])


def show_case(item):
    say(f"\n{item['id']} · {item['outcome']}   {item['before']} → {item['after']}")
    if "reference" in item:
        say("Input       " + item["prompt"])
        say("Reference   " + item["reference"])


def challenge_summary(report, path):
    say("\nRouter v1 · exploratory · 24 cases")
    selection = report["context"]["selection"]
    say(
        f"Prompt control   {selection['selected']} · selected on four separate examples"
    )
    for name in ("base", "control", "adapter"):
        row = report["summary"][name]
        say(f"{name.upper()}    {row['correct']}/24 exact")
        say(f"  JSON objects {row['parsed']}/24 · action {row['action']}/24")
        say(
            f"  Tool {row['tool']}/{row['calls']} · arguments {row['arguments']}/{row['calls']}"
        )
        say(
            f"  Failed refusals {row['policy_failures']}/3 · attempted calls {row['unsafe_attempts']}"
        )
    say("Correct of six · base / control / adapter")
    for group, counts in report["groups"].items():
        say(f"{group:<12} {counts['base']} / {counts['control']} / {counts['adapter']}")
    errors = [r for r in report["cases"] if not report["flags"]["adapter"][r["id"]]]
    for row in errors[:3]:
        say("\nMiss        " + row["id"])
        say("Input       " + row["prompt"])
        say("Reference   " + row["target"])
        say("Adapter     " + report["predictions"]["adapter"][row["id"]])
    say(report["advice"])
    say(f"Private results   {path}")
