"""Interactive numbered launcher over the same service used by the CLI and MCP."""

from __future__ import annotations

import shlex
import sys
from decimal import Decimal

import typer

from model_training.catalog import profiles
from model_training.core.auth import redact_secrets
from model_training.guided import filtered_recipes


def is_terminal():
    return sys.stdin.isatty() and sys.stdout.isatty()


def command(*args):
    typer.echo("$ " + shlex.join(("uv", "run", "train", *map(str, args))))


def choose(title, options):
    while True:
        typer.echo(f"\n{title}")
        for i, (label, _) in enumerate(options, 1):
            typer.echo(f"{i}  {label}")
        answer = typer.prompt("Number to select, b back, ? help, q quit").strip().lower()
        if answer == "q":
            raise typer.Exit()
        if answer == "b":
            return None
        if answer == "?":
            typer.echo("Enter a number to select; b goes back and q leaves running jobs alone.")
            continue
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return options[int(answer) - 1][1]
        typer.echo("Invalid selection.")


def _safe_error(svc, exc):
    text = str(exc)
    token, _ = svc.auth.resolve_token()
    if token:
        text = text.replace(token, "[redacted]")
    return redact_secrets(text)


def connect(svc):
    typer.echo("Session-only token (hidden). Save it only if you explicitly choose to.")
    typer.echo("Standalone equivalent (its memory token expires when that command exits):")
    command("auth", "set", "--stdin", "--persist", "memory")
    token = typer.prompt("Hugging Face token", hide_input=True)
    try:
        svc.auth_set(token, persist="memory", verify=True, compact=True)
    except Exception:
        typer.echo("Connection failed. Check the token and its Hugging Face permissions.")
        return
    typer.echo("Connected for this session.")
    if typer.confirm("Save this token locally for future sessions?", default=False):
        command("auth", "set", "--stdin", "--persist", "env")
        svc.auth_set(token, persist="env", verify=True, compact=True)
        typer.echo("Token saved locally.")
        typer.echo("A separate process can check its configured credentials with uv run train auth status --json.")
    else:
        typer.echo("This token is available only in this menu process. A separate auth status command cannot see it.")


def _jobs(svc):
    return [(spec, preset) for spec in filtered_recipes(svc, trainable_only=True)
            if spec.collection != "stanford"
            for preset in spec.presets]


def browse(svc, by_model):
    command("recipes", "list", "--trainable-only", "--json")
    jobs = _jobs(svc)
    models = profiles(svc.registry)
    groups = {}
    for spec, preset in jobs:
        model_id = preset.model_id or spec.default_model or spec.key
        label = f"{model_id} · {models[model_id].repo}" if by_model and model_id in models else (
            model_id if by_model else f"{spec.key} · {spec.name}"
        )
        groups.setdefault(label, []).append((spec, preset))
    while True:
        group = choose("Choose a model" if by_model else "Choose a workflow", list(groups.items()))
        if group is None:
            return
        while True:
            selected = choose("Choose a job", [(f"{p.id} · {p.name}", (s, p)) for s, p in group])
            if selected is None:
                break
            job_page(svc, *selected)


def job_page(svc, spec, preset):
    model_id = preset.model_id or spec.default_model or spec.key
    model = profiles(svc.registry).get(model_id)
    typer.echo(f"\n{preset.name} · {model.repo if model else spec.repo}")
    typer.echo(f"{preset.summary}\nMetric: {spec.metric} · Evidence: {spec.note}")
    if preset.kind == "course":
        typer.echo(f"Multi-stage course · admission budget: ${preset.budget_usd:g}; request a quote for hardware and time.")
    else:
        typer.echo(f"Hardware: {preset.flavor} · timeout: {preset.minutes}m · admission budget: ${preset.budget_usd:g}")
    try:
        if preset.kind == "adapter":
            quote = svc.provider.quote(None, preset.flavor, preset.minutes, Decimal(str(preset.budget_usd)))
            typer.echo(f"Offline maximum estimate: ${quote.estimated_max_usd} (not a live quote)")
            from model_training.eval.validator import iter_rows
            path = svc.registry.dataset_path(spec.key, method=preset.method, explicit=preset.dataset)
            rows = list(iter_rows(path))
            typer.echo(f"Dataset: {len(rows)} rows ({sum(r.get('split') == 'train' for r in rows)} train, "
                       f"{sum(r.get('split') == 'eval' for r in rows)} eval)")
            sample = next((r for r in rows if r.get("split") == "train"), None)
            if sample:
                typer.echo(f"Example prompt: {sample.get('prompt', '')}\nExample target: {sample.get('target', '')}")
    except Exception as exc:
        typer.echo(f"Job details unavailable: {_safe_error(svc, exc)}")
    while True:
        action = choose("Job actions", [("Validate", "validate"), ("Free smoke check", "smoke"),
                                       ("Get quote", "quote"), ("Run", "run")])
        if action is None:
            return
        try:
            if action == "validate":
                if preset.kind != "adapter":
                    typer.echo("This course uses its upstream dataset; no local dataset validation.")
                    continue
                dataset = svc.registry.dataset_path(spec.key, method=preset.method, explicit=preset.dataset)
                command("data", "validate", "--recipe", spec.key, "--dataset", dataset,
                        "--method", preset.method, "--json")
                result = svc.validate_dataset(spec.key, dataset_path=dataset, method=preset.method)
                typer.echo(result.model_dump_json(indent=2))
            elif action == "smoke":
                command("smoke", "--json")
                typer.echo(svc.run_smoke())
            else:
                command("jobs", "plan", "--preset", preset.id, "--json")
                plan = svc.plan_job(preset_id=preset.id)
                typer.echo(f"Model: {plan.model_repo} · {plan.flavor} · timeout: {plan.minutes}m")
                typer.echo(f"Maximum estimate: ${plan.quote.estimated_max_usd} "
                           f"({'live' if plan.quote.live else 'offline estimate'}) · plan: {plan.plan_id}")
                for warning in plan.warnings:
                    typer.echo(f"Warning: {warning}")
                if action == "run":
                    _submit(svc, preset, plan)
        except (typer.Exit, typer.Abort):
            raise
        except Exception as exc:
            typer.echo(f"Error: {_safe_error(svc, exc)}")
            typer.echo("Check authentication and model access, then request a fresh quote. "
                       "If submission was interrupted, check jobs list --sync before retrying.")


def _submit(svc, preset, plan):
    if (not plan.quote.live or not plan.quote.within_budget or plan.quote.estimated_max_usd is None
            or not plan.plan_id or not plan.manifest.get("owner")
            or (plan.kind == "adapter" and not plan.manifest.get("revision"))):
        typer.echo("A live, within-budget quote and pinned model are required. No job submitted.")
        return
    typer.echo("Timeout pricing is not a billing cap. Leaving this menu does not cancel jobs.")
    approval = typer.prompt(f"Type RUN {plan.plan_id} to approve this paid job")
    if approval != f"RUN {plan.plan_id}":
        typer.echo("No job submitted.")
        return
    command("jobs", "run", "--preset", preset.id, "--paid", "--plan-id", plan.plan_id,
            "--idempotency-key", plan.plan_id, "--json")
    run = svc.submit_job(preset_id=preset.id, plan_id=plan.plan_id,
                         idempotency_key=plan.plan_id, paid=True)
    typer.echo(f"Submitted {run.run_id}. Check: uv run train jobs status {run.run_id}")


def runs_and_results(svc):
    command("jobs", "list", "--json")
    runs = svc.list_runs()
    if not runs:
        typer.echo("No runs recorded.")
        return
    while True:
        run = choose("Runs", [(f"{item.run_id} · {item.stage} · {item.recipe}", item) for item in runs])
        if run is None:
            return
        while True:
            action = choose("Run actions", [("Status", "status"), ("Logs", "logs"),
                                            ("Export", "export"), ("Evidence", "evidence")])
            if action is None:
                break
            command("jobs", action, run.run_id, "--json")
            if action == "status":
                typer.echo(svc.get_run(run.run_id).model_dump_json(indent=2))
            elif action == "logs":
                import json
                typer.echo(json.dumps({"run_id": run.run_id, "lines": svc.get_logs(run.run_id)}, indent=2))
            elif action == "export":
                typer.echo(svc.export_run(run.run_id).model_dump_json(indent=2))
            else:
                import json
                from model_training.guided import evidence
                typer.echo(json.dumps(evidence(svc, run.run_id), indent=2))


def run(svc, launch_ui):
    if not is_terminal():
        raise ValueError("The menu requires a terminal. Use train --help for non-interactive commands.")
    while True:
        _, source = svc.auth.resolve_token()
        label = "configured" if source != "none" else "not connected"
        action = choose(f"Model Training · Hugging Face: {label}", [
            ("Connect Hugging Face", "connect"), ("Choose a job by model", "model"),
            ("Choose a job by workflow", "workflow"), ("Runs and results", "runs"),
            ("Free checks", "checks"), ("Open Studio", "ui"),
        ])
        if action is None:
            return
        try:
            if action == "connect":
                connect(svc)
            elif action in {"model", "workflow"}:
                browse(svc, action == "model")
            elif action == "runs":
                runs_and_results(svc)
            elif action == "checks":
                command("smoke", "--json")
                typer.echo(svc.run_smoke())
            elif action == "ui":
                command("ui")
                launch_ui()
        except (typer.Exit, typer.Abort):
            raise
        except Exception as exc:
            typer.echo(f"Error: {_safe_error(svc, exc)}")
