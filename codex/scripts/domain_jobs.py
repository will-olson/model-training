"""Regenerate the small, deterministic domain datasets and model-specific presets."""

import json
from pathlib import Path

import yaml

# Each task shares one held-out set across models. IDs, entity combinations and
# phrasing differ between splits. These synthetic examples test contracts only.
TASKS = {
    "intent": (
        "Device commands",
        "Smart home",
        "Map voice commands to a device action code.",
        "exact",
        6,
        ["qwen-small", "liquid"],
    ),
    "dispatch": (
        "Dispatch a repair",
        "Field service",
        "Route equipment faults to the right trade.",
        "exact",
        8,
        ["llama", "qwen-small", "liquid"],
    ),
    "tools": (
        "Route a tool request",
        "Agent routing",
        "Choose a service from a travel assistant's tool menu.",
        "exact",
        8,
        ["orchestrator", "nemotron", "llama"],
    ),
    "orders": (
        "Create an order call",
        "Commerce",
        "Turn a stock request into a typed JSON function call.",
        "json",
        64,
        ["mistral", "orchestrator", "nemotron"],
    ),
    "invoice": (
        "Extract invoice fields",
        "Finance",
        "Normalize invoice references and totals into JSON.",
        "json",
        64,
        ["nemotron", "mistral", "qwen"],
    ),
    "python-maps": (
        "Generate Python transforms",
        "Data engineering",
        "Write a Python function that renames and selects a field.",
        "python",
        80,
        ["qwen", "mistral"],
    ),
    "unit-tests": (
        "Generate boundary tests",
        "Software QA",
        "Produce a Python assertion for a shipping rule boundary.",
        "python",
        64,
        ["qwen", "qwen-small"],
    ),
    "calendar": (
        "Parse calendar requests",
        "Scheduling",
        "Extract a local reminder as a structured action.",
        "json",
        64,
        ["liquid", "llama", "orchestrator"],
    ),
}
LABELS = {
    "intent": [
        ("ON", "switch on|power up|turn on|enable", "start up|activate"),
        ("OFF", "switch off|power down|turn off|disable", "shut down|deactivate"),
        (
            "UP",
            "raise the volume on|increase volume for|turn up|boost audio on",
            "make louder on|amplify the sound from",
        ),
        (
            "DOWN",
            "lower the volume on|reduce volume for|turn down|decrease audio on",
            "make quieter on|soften the sound from",
        ),
    ],
    "dispatch": [
        (
            "plumbing",
            "tap leaking|sink blocked|pipe burst|toilet overflowing",
            "drain clogged|faucet dripping",
        ),
        (
            "electrical",
            "breaker tripped|socket dead|lamp flickers|outlet sparks",
            "lights dimming|fuse blown",
        ),
        (
            "hvac",
            "no cooling|AC rattles|heater broken|thermostat blank",
            "air conditioner iced up|furnace stopped",
        ),
        ("locksmith", "key stuck|door jammed|lock broken|lost keys", "deadbolt jammed|key snapped"),
    ],
    "tools": [
        (
            "weather",
            "rain forecast|wind tomorrow|temperature|snow risk",
            "chance of showers|humidity outlook",
        ),
        (
            "maps",
            "walking directions|nearest metro|driving route|distance to airport",
            "way to downtown|cycle path",
        ),
        (
            "hotels",
            "room prices|available suites|where to stay|book lodging",
            "find accommodation|vacant rooms",
        ),
        ("flights", "airfare|departure times|direct flights|airline options", "plane tickets|arrivals board"),
    ],
}
PLACES = "Dallas Rome Milan Kyoto Lyon Austin Miami Seoul Lima London Madrid Berlin Cairo Tokyo Oslo Dublin Porto Paris Boston Denver Hanoi Prague Lagos Riga".split()


def example(key, i):
    held = i >= 64
    n = 1000 + (i * 79) % 997
    if key in LABELS:
        options = LABELS[key]
        answer, train, test = options[i % 4]
        verb = (test if held else train).split("|")[(i // 4) % (2 if held else 4)]
        entity = {"intent": f"speaker {n}", "dispatch": f"site {n}", "tools": PLACES[i // 4]}[key]
        query = f"{entity}: {verb}" if held else f"{verb} at {entity}"
        if key == "intent":
            query = f"Please {verb} the {entity}" if held else f"{verb} the {entity}"
        return f"Return only one label ({', '.join(x[0] for x in options)}). Request: {query}", answer
    if key == "orders":
        qty = (i * 7) % 19 + 1
        text = f"Restock {qty} units of G{n}" if held else f"Order SKU G{n}, quantity {qty}"
        return "Call order as JSON with tool, sku and integer qty. " + text, dict(
            tool="order", sku=f"G{n}", qty=qty
        )
    if key == "invoice":
        cents = 1000 + 133 * i
        amount = f"{cents / 100:.2f}"
        text = f"USD {amount} due on invoice A{n}" if held else f"Invoice A{n} total USD {amount}"
        return "Return JSON with invoice and integer total_cents. " + text, dict(
            invoice=f"A{n}", total_cents=cents
        )
    if key == "calendar":
        hour, minute = 8 + i % 12, (i // 12) * 5
        when = f"{hour:02d}:{minute:02d}"
        task = f"call site {n}"
        text = f"At {when} remind me to {task}" if held else f"Remind me to {task} at {when}"
        return "Return JSON with time (HH:MM) and task. " + text, dict(time=when, task=task)
    if key == "python-maps":
        src, dst = f"col_{n}", f"field_{i + 1}"
        text = (
            f"Rename {src} to {dst}, discarding other fields" if held else f"Keep only {src} under key {dst}"
        )
        return (
            f"{text}. Write def transform(row) returning a dict literal. Python only.",
            f"def transform(row):\n    return {{'{dst}': row['{src}']}}",
        )
    text = f"The cutoff for free shipping is {n} inclusive." if held else f"Shipping is free at {n} or more."
    return (
        text + " Write only assert free_shipping(x) for the minimum qualifying integer, using the literal.",
        f"assert free_shipping({n})",
    )


def build():
    for key, (name, domain, task, metric, limit, models) in TASKS.items():
        folder = Path("recipes") / key
        folder.mkdir(exist_ok=True)
        presets = []
        for model in models:
            big = model in {"nemotron", "orchestrator", "mistral"}
            presets.append(
                dict(
                    id=f"{model}-{key}",
                    model_id=model,
                    name=f"{name} · {model}",
                    summary=task,
                    flavor="a100-large" if big else "l4x1",
                    minutes=45 if big else 30,
                    epochs=2,
                    budget_usd=8.0 if big else 3.0,
                )
            )
        spec = dict(
            key=key,
            name=name,
            domain=domain,
            task=task,
            default_model=models[0],
            logo="task.svg",
            metric=metric,
            goal=f"Match the held-out reference using {metric} scoring.",
            note="Synthetic contract test. Validate on independent domain data before deployment.",
            generation_limit=limit,
            presets=presets,
        )
        (folder / "recipe.yaml").write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
        rows = []
        for i in range(96):
            prompt, target = example(key, i)
            rows.append(
                dict(
                    id=f"{key}-{i:03}",
                    split="train" if i < 64 else "eval",
                    prompt=prompt,
                    target=json.dumps(target, sort_keys=True) if isinstance(target, dict) else target,
                )
            )
        (folder / "data.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
        (folder / "oracle.json").write_text(
            json.dumps({r["id"]: r["target"] for r in rows[64:]}, indent=2) + "\n"
        )


if __name__ == "__main__":
    build()
