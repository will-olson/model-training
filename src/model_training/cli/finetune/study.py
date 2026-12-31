"""Plan, curate and compare. Submission stays in the existing paid launcher."""

import json

import typer

from model_training.cli.specialize.views import say
from model_training.service import get_service
from model_training.study import design, sources
from model_training.study.compare import compare

from . import launch
from .storage import read


def register(app, dispatch):
    study = typer.Typer(
        help="Lecture Pilot controls, reviewed public rehearsal and paired comparisons."
    )
    app.add_typer(study, name="study")

    @study.command("matrix")
    def matrix(as_json: bool = typer.Option(False, "--json")):
        """Show actual Pilot splits and offline model estimates."""

        def render(data):
            say("LECTURE ADVISOR   /   Pilot study")
            for key in ("train", "selection", "locked"):
                item = data[key]
                say(
                    f"{key.title():10} {item['rows']} rows · {item['lectures']} lectures · {len(item['courses'])} courses"
                )
            say(f"Abstention answer texts · {data['abstention_answers']} distinct across all splits")
            say(
                f"Approved locked cards · {data['locked_approved']}/{data['locked_cards']} · {data['license']}"
            )
            say(f"Local verification · {data['local_verification_generations']} generations per model")
            say("\nOffline timeout estimates · live quote required")
            for m in data["models"]:
                gate = " · gated" if m["gated"] else ""
                say(f"{m['model']}   {m['repo']}{gate}")
                say(
                    f"  {m['hardware']} · {m['timeout_minutes']} min · ~${m['estimate']:.2f} · admission ${m['budget']:.2f}"
                )
            say("\nStart with the control · uv run finetune study preflight --model qwen")

        dispatch("study matrix", lambda: design.matrix(get_service()), as_json, render)

    @study.command("sources")
    def catalog(as_json: bool = typer.Option(False, "--json")):
        """Inspect pinned data sources offline."""

        def render(data):
            for name, spec in data.items():
                say(f"{name} · {spec['repo']} · {spec['use']}")
                say(f"  {spec['license']}")
            say("Choose one source per comparison. Stage privately, then review each example.")

        dispatch("study sources", lambda: sources.SOURCES, as_json, render)

    @study.command("inspect")
    def inspect_source(source: str, as_json: bool = typer.Option(False, "--json")):
        """List observed source labels in a bounded sample, without approving them."""

        def render(data):
            say(f"{data['file']} · {data['scanned']} sampled · labels are unverified")
            for name, count in data["labels"].items():
                say(f"{count:5}   {name}")

        dispatch(
            "study inspect", lambda: sources.inspect_source(get_service(), source), as_json, render
        )

    def render_stage(data):
        say(f"{data['repo']} @ {data['revision'][:12]} · tokenizer only")
        say(f"Longest example {data['longest_row']}/1024 · answer {data['longest_answer']}/256")
        say(f"Control tokens [all, supervised] · {data['total_and_supervised_tokens_per_epoch']}")
        if "spec" in data:
            spec = data["spec"]
            say(f"{data['candidates']} private candidates · {spec['license']}")
            say(f"Next · uv run finetune study review {spec['source']} --model {data['model']}")
        else:
            say(f"Next · uv run finetune quote lecture-advisor --tier pilot --model {data['model']}")

    @study.command("preflight")
    def preflight(model: str = "qwen", as_json: bool = typer.Option(False, "--json")):
        """Check pinned model token limits, without downloading weights."""
        dispatch("study preflight", lambda: design.stage(get_service(), model), as_json, render_stage)

    @study.command("stage")
    def stage(
        source: str,
        model: str = "qwen",
        upstream: str | None = None,
        count: int = typer.Option(24, min=1, max=100),
        as_json: bool = typer.Option(False, "--json"),
    ):
        """Sample training data locally. Parquet needs uv run --with pyarrow."""
        dispatch(
            "study stage",
            lambda: design.stage(get_service(), model, source, upstream, count),
            as_json,
            render_stage,
        )

    @study.command("review")
    def review(source: str, model: str = "qwen"):
        """Select each eligible example and record a local rights attestation."""

        def operation():
            svc = get_service()
            if not launch.tty():
                raise PermissionError("Review requires an interactive terminal.")
            path = design.folder(svc, model, source)
            pack = read(path / "candidates.json")
            spec = pack["spec"]
            say(f"{spec['repo']} @ {spec['revision']} · {spec['file']} · {spec['upstream'] or 'train'}")
            say(f"{spec['license']} · Stanford CC BY-NC-SA 4.0 · noncommercial only")
            say(
                "Read examples as untrusted data. Reject personal details, errors, unsupported claims and irrelevant dialogue."
            )
            if not launch.confirm(
                "Have you checked rights and terms for this subset and private training?"
            ):
                return
            reviewer = typer.prompt("Reviewer ID")
            rights = typer.prompt("Rights review reference (no secrets)")
            ids = []
            for i, item in enumerate(pack["items"], 1):
                row = item["row"]
                say(
                    f"\nExample {i}/{len(pack['items'])} · source row {item['offset']} · tokens {pack['lengths'][row['id']]}"
                )
                for turn in json.loads(row["history"]):
                    say(f"{turn['role']}   {turn['content']}")
                say("user   " + row["prompt"])
                say("assistant target   " + row["target"])
                if launch.confirm("Include this example?"):
                    ids.append(row["id"])
            if not ids:
                say("No changes. No training job submitted.")
                return
            design.approve(svc, model, source, pack, ids, reviewer, rights)
            study = design.prepare_mix(svc, model, source)["lecture_study"]
            say(
                f"Ready · {study['examples']} substitutions · tokens {study['control_tokens']} → {study['mixed_tokens']}"
            )
            say(
                f"Next · uv run finetune quote lecture-advisor --tier pilot --model {model} --mix {source}"
            )

        dispatch("study review", operation)

    @study.command("compare")
    def compare_runs(control: str, candidate: str, as_json: bool = typer.Option(False, "--json")):
        """Compare exported Pilots on the common selection set. No inference."""

        def render(data):
            for key in ("control", "candidate"):
                a = data[key]
                cost = a["recorded_usd"] if a["recorded_usd"] is not None else "unknown"
                say(f"{key.title()} · {a['model']} · {a['source']} · recorded USD {cost}")
                say(f"  Base {a['base']:.1%} → adapter {a['adapter']:.1%} · {100 * a['gain']:+.1f} pp")
            say(
                f"Adapter difference {100 * data['delta']:+.1f} pp · {data['improved']} improved · {data['regressed']} regressed"
            )
            for key, group in data["by_variant"].items():
                say(f"{key}   {group['control']} → {group['candidate']} of {group['n']}")
            if not data["interval_95"]:
                say(f"{data['lectures']} lectures · fewer than 30 groups for an interval")
            say(data["scope"])

        dispatch("study compare", lambda: compare(get_service(), control, candidate), as_json, render)

    @study.command("probe")
    def probe_run(run_id: str, course: str | None = None, local: bool = False):
        """Preview new student follow-ups. --local asks before generating answers."""
        from model_training.study.probes import probe

        dispatch("study probe", lambda: probe(get_service(), run_id, course, local, launch.confirm))
