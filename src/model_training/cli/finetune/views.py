"""One presentation for both menu and explicit task commands."""

from model_training.cli.specialize.views import say


def money(amount):
    return "unrecorded" if amount is None else f"${float(amount):,.2f}"


def catalog(cards):
    say("\nFINETUNE   /   1.2")
    say("What do you want the model to get right?\n")
    for i, c in enumerate(cards, 1):
        say(f"{i}   {c['title']}")
        if c["available"]:
            gate = " · access required" if c["gated"] else ""
            say(f"    {c['lab']} · ~{money(c['estimate'])}{gate}")
        else:
            say("    Unavailable · " + c["reason"])
        say()
    say("Quick estimates at timeout · live quote before approval")


def preview(card, full=True):
    say(f"\n{card['title']}   /   {card['lab']}")
    example = card["example"]
    say("\nTraining example")
    say(example["prompt"])
    say("Expected   " + example["target"])
    say("\n" + card["rubric"])
    say(f"{card['tier'].upper()} · {card['train']} train · {card['eval']} checks")
    say(
        f"~{money(card['estimate'])} offline · {card['hardware']} · {card['timeout_minutes']} min limit"
    )
    if full:
        say(card["repo"])
        say(card["source"])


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
    say(f"{v['improved']} improved · {v['regressed']} regressed")
    for name, g in v["groups"].items():
        say(f"  {name}   {g['before']} → {g['after']} of {g['n']}")
    say(f"{v['distinct_references']} distinct reference answers across {v['n']} cases")
    if "always_empty" in v:
        say(f"Empty-answer baseline {v['always_empty']:.1%}")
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
