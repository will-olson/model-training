"""First-run CLI. Keep interactive approval separate from non-interactive jobs run."""

from pathlib import Path
import sys

import typer

from model_training.guided import evidence, replay


def show_scores(report):
    lo, hi = report["interval"]
    typer.echo(
        f"{report['baseline']:.1%} → {report['candidate']:.1%} on {report['n']} held-out rows "
        f"({report['gain'] * 100:+.1f} pp, paired 95% interval {lo * 100:+.1f} to {hi * 100:+.1f} pp)"
    )
    typer.echo(f"{report['better']} improved, {report['tied']} tied, {report['worse']} regressed")
    for name, group in report.get("labels", {}).items():
        typer.echo(f"  {name}  {group['before']} → {group['after']} of {group['n']}")
    if report["n"] < 30:
        typer.echo("Small sample. Treat the comparison as inconclusive.")
    typer.echo("Related examples may narrow the interval. Check independent data before deployment.")


def demo(registry, as_json, emit):
    pilot = replay(registry)
    if as_json:
        emit(pilot, True)
        return
    typer.echo(f"{pilot['model']} · device commands · recorded CPU pilot · no new training")
    typer.echo("Exact action codes, 64 synthetic training examples. Both seeds use the same test set.")
    for trial in pilot["runs"]:
        typer.echo(f"Seed {trial['seed']}")
        show_scores(trial)
    typer.echo("Get a live quote with uv run train quick or open uv run train ui.")


def show_delivery(report):
    typer.echo(f"Run {report['run_id']} · {report['model']} · {report['metric']}")
    show_scores(report)
    regressions = [key for key, flags in report["by_id"].items() if flags == [1, 0]]
    if regressions:
        typer.echo(f"Regressed IDs (first 10)  {regressions[:10]!r}")
    typer.echo("Hub adapter  " + report["adapter_url"])
    typer.echo("Hub dataset  " + report["dataset_url"])
    if report.get("adapter_revision"):
        typer.echo("Adapter commit  " + report["adapter_revision"])


def is_terminal():
    return sys.stdin.isatty()


def interactive(
    svc, preset: str, dataset: Path | None, seed: int, budget: float | None, paid: bool, connect: bool
):
    _, job = svc.registry.find_preset(preset)
    if job.kind != "adapter" or not job.model_id or job.method != "lora":
        raise ValueError("Select a Quick LoRA preset or use train jobs plan for other jobs.")
    if paid and not is_terminal():
        raise ValueError(
            "Use an interactive terminal or train jobs run with an approved plan ID and retry key."
        )
    if connect or not svc.auth.resolve_token()[0]:
        if not is_terminal():
            raise ValueError("Configure a secret through the environment or open train ui.")
        try:
            svc.auth_set(
                typer.prompt("Hugging Face token (session only)", hide_input=True),
                persist="memory",
                verify=True,
                compact=True,
            )
        except ValueError:
            raise ValueError("Connection failed. Check your fine-grained token and permissions.") from None
    inputs = dict(preset_id=preset, dataset_path=dataset, seed=seed, budget_usd=budget)
    plan = svc.plan_job(**inputs)
    quote = plan.quote
    if not quote.live or not plan.manifest["revision"]:
        raise ValueError("A live quote and a pinned model commit are required.")
    typer.echo(f"@{plan.manifest['owner']} · {plan.model_repo} · {preset} · LoRA · seed {seed}")
    typer.echo(
        f"{dataset or 'Bundled synthetic data'} · {plan.train_rows} train / {plan.eval_rows} test · {plan.metric}"
    )
    typer.echo(
        f"{plan.flavor} · {plan.minutes} min timeout · USD {quote.estimated_max_usd:.4f} estimated compute "
        f"· USD {plan.budget_usd:.2f} admission budget"
    )
    typer.echo(
        "Timeout pricing is not a billing cap. The dataset and adapter go to private Hub repositories."
    )
    typer.echo(f"Plan {plan.plan_id}")
    if not quote.within_budget:
        raise ValueError("Estimate exceeds the admission budget. No job submitted.")
    if not paid:
        typer.echo("Quote only. Add --paid to review and confirm a run.")
        return
    if not typer.confirm("Submit this paid job or resume its existing run?", default=False):
        typer.echo("No job submitted.")
        return
    run = svc.submit_job(**inputs, plan_id=plan.plan_id, idempotency_key=plan.plan_id, paid=True)
    typer.echo(f"Tracking {run.run_id} · {run.job_url or run.job_id}")
    typer.echo(
        f"Closing this terminal leaves the job running. Cancel with uv run train jobs cancel {run.run_id} --yes"
    )
    done = svc.wait_for_run(run.run_id, poll_seconds=15)
    if done.stage != "COMPLETED":
        raise ValueError(f"{done.stage}. Inspect uv run train jobs logs {run.run_id}")
    exported = svc.export_run(run.run_id)
    show_delivery(evidence(svc, run.run_id))
    typer.echo(f"Local adapter and report  {exported.adapter_path}")
    typer.echo(f"Receipt  {exported.receipt_path}")
