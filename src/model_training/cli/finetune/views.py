"""One presentation for both menu and explicit task commands."""

from model_training.cli.specialize.views import say


def money(amount):
    return "unrecorded" if amount is None else f"${float(amount):,.2f}"


def catalog(cards):
    say("\nFINETUNE   /   1.3.1")
    say("What do you want the model to get right?\n")
    for i, c in enumerate(cards, 1):
        say(f"{i}   {c['title']}")
        if c["available"]:
            gate = " · access required" if c.get("gated") else ""
            capability = c.get("capability", "train")
            badge = "" if capability == "train" else f" · {capability} only"
            say(f"    {c['lab']} · ~{money(c.get('estimate'))}{gate}{badge}")
        else:
            say("    Unavailable · " + c["reason"])
        say()
    say("Quick estimates at timeout · live quote before approval")


def preview(card, full=True):
    capability = card.get("capability", "train")
    say(f"\n{card['title']}   /   {card['lab']}   [{capability}]")
    if card.get("model"):
        say(f"Model   {card['model']} · {card.get('repo', '')}")
    example = card["example"]
    if example.get("prompt"):
        say("\nTraining example")
        say(example["prompt"])
        say("Expected   " + example["target"])
    say("\n" + card["rubric"])
    if capability == "train":
        say(f"{card['tier'].upper()} · {card['train']} train · {card['eval']} checks")
        say(
            f"~{money(card['estimate'])} offline · {card['hardware']} · {card['timeout_minutes']} min limit"
        )
    else:
        say(card.get("reason", "Evaluation only · no training job."))
    baseline = card.get("baseline")
    if baseline:
        say(
            f"Selection rules   {baseline['correct']}/{baseline['n']} "
            f"({baseline['accuracy']:.1%}) · {baseline['baseline']}"
        )
        say(f"Checks {baseline['scope']} · no base-model or locked-test evidence")
        if baseline.get("suppress_paid"):
            say("Rules meet the selection target · review the business case before training")
    retrieval = card.get("retrieval_baseline")
    if retrieval:
        say(f"Selection retrieval   {retrieval['correct']}/{retrieval['n']} exact · {retrieval['baseline']}")
        if "selection_ticket_overlap" in retrieval:
            say(f"Repeated ticket texts   {retrieval['selection_ticket_overlap']}/{retrieval['n']} selection rows overlap {retrieval['unique_ticket_texts']} training texts")
        say("Selection set is saturated · use harder independent cases before funding a performance claim")
    if full:
        say(card.get("repo", ""))
        say(card.get("source", ""))
        if card.get("license"):
            say("License · " + card["license"])


def verification(v):
    if not v:
        return
    say(
        "\nLOCKED TEST   /   "
        + ("EXPLORATORY · reused pack" if v["exploratory"] else v["decision"].upper())
    )
    say(f"{v['n']} cases · {v['declared_groups']} groups · {v['prompt']} prompt")
    say(
        f"Base {v['baseline']:.1%} → adapter {v['candidate']:.1%} · {100 * v['gain']:+.1f} pp"
    )
    say(
        f"95% grouped interval   {100 * v['interval'][0]:+.1f} to {100 * v['interval'][1]:+.1f} pp"
    )
    if v.get("improved") is None or v.get("regressed") is None:
        say("Per-case functional results unavailable")
    else:
        say(f"{v['improved']} improved · {v['regressed']} regressed")
    groups = v["groups"]
    if isinstance(groups, dict):
        groups = [dict(name=k, **val) for k, val in groups.items()]
    for g in groups:
        label = g.get("name") or g.get("group_sha256", "group")
        if v.get("task") == "lecture-advisor":
            say(f"  {label}   {g['before']} → {g['after']} of {g['n']}")
        else:
            say(f"  {label}   {g['before']:.1%} → {g['after']:.1%} of {g['n']}")
    say(f"{v['distinct_references']} distinct reference answers across {v['n']} cases")
    if "always_empty" in v:
        say(f"Empty-answer baseline {v['always_empty']:.1%}")
    if v.get("legacy_unpinned_manifest"):
        say("Historical result · evaluation manifest was not pinned before training")
    if v.get("selection_quality_warning") and v.get("reason") != v["selection_quality_warning"]:
        say(v["selection_quality_warning"])
    if v["decision"] != "passed":
        say("No verified gain. Inspect errors before investing further.")
    elif not v["exploratory"]:
        say(
            "Benchmark passed. Record actual costs and test on representative business cases."
        )
    say(
        v.get(
            "reason",
            "Declared groups and benchmark gains do not establish real-world returns.",
        )
    )


def report(data):
    say(f"\nPRIVATE ADAPTER   /   {data['model']}")
    say(data["run_id"])
    say("Quick workflow check" if data["tier"] == "quick" else "Pilot selection set")
    say(
        f"Base {data['before']}/{data['n']} → adapter {data['after']}/{data['n']} · {100 * data['gain']:+.1f} pp"
    )
    say(" · ".join(f"{n} {k}" for k, n in data["counts"].items()))
    lo, hi = data["interval"]
    say(f"95% row interval   {100 * lo:+.1f} to {100 * hi:+.1f} pp")
    for name, g in data["groups"].items():
        say(f"  {name}   {g['before']} → {g['after']} of {g['n']}")
    if data["task"] == "clauses" and "absent" in data["groups"]:
        say(
            f"Always returning [] scores {data['groups']['absent']['n']}/{data['n']}. Check present clauses."
        )
    if data["task"] == "tools":
        say(
            "Repeated request patterns. Run a separate challenge before relying on new IDs or tools."
        )
    say("These rows alone cannot verify incremental value.")
    say(f"Quoted at timeout   {money(data['quote_usd'])}")
    say(data["adapter_url"])
    if data["verification"]:
        verification(data["verification"])
    elif data["tier"] == "pilot":
        say(f"Next   uv run finetune verify {data['run_id']}")
    else:
        say("Next   Inspect losses before considering a Pilot.")


def history(data):
    say(
        "\nMY RUNS    /    "
        + money(data["recorded_investment_usd"])
        + " recorded investment"
    )
    say(f"{data['missing_bills']} runs without bills")
    if data["reconciled_runs"]:
        say(
            f"Reported net {money(data['reconciled_net_usd'])} across {data['reconciled_runs']} runs with cost and benefit recorded"
        )
    for i, row in enumerate(data["runs"], 1):
        say(f"\n{i}  {row['task']} · {row['tier']} · {row['stage']}")
        say(f"   {row['run_id']}")
        say(f"   Quote {money(row['quote_usd'])} · billed {money(row['billed_usd'])}")


def investment(info):
    say("\nINVESTMENT    /    " + info["run_id"])
    say(f"Timeout estimate   {money(info['quote_usd'])}")
    say(f"Recorded cost      {money(info['investment_usd'])}")
    say(f"Reported net       {money(info['reported_net_usd'])}")
    if info["reported_roi_pct"] is not None:
        say(f"Reported ROI       {info['reported_roi_pct']:.1f}%")
    if info["inputs"].get("realized") is not None and not info["benefit_context_complete"]:
        say("Benefit context    Add --period-start, --period-end and --baseline")
    say(info["status"])
    if info["forecast"]:
        f = info["forecast"]
        say(f"Scenario · {f['additional_correct']} additional correct cases")
        say(f"Forecast net   {money(f['net_usd'])}")
        if f["net_interval_usd"] is not None:
            say(
                "Net at gain interval endpoints   "
                + " to ".join(map(money, f["net_interval_usd"]))
            )
            say(
                "Projected cost per additional correct case   "
                + money(f["cost_per_additional_correct_usd"])
            )
        say(
            f"Break-even     {f['break_even_cases'] if f['break_even_cases'] is not None else 'unavailable'} cases"
        )
    say("Inputs are self-reported. Estimates and forecasts are not billing records.")


def examples(data):
    say(
        f"Locked Pilot · showing {len(data['examples'])} of {data['total']} matching cases"
    )
    for row in data["examples"]:
        say(f"\n{row['id']} · {row['change']}")
        for key in ("prompt", "reference", "baseline", "adapter"):
            say(key.upper())
            say(row[key])
