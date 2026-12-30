"""Regenerate all synthetic examples. Rendering the fifth kit requires inkscape."""

import json, subprocess, hashlib
from pathlib import Path

ROOT = Path(__file__).parent
profiles = [
    (
        "qwen",
        "Qwen3-1.7B",
        "Qwen/Qwen3-1.7B",
        "Python functions",
        "python",
        "Write a Python function",
        "Match a reference syntax tree",
        "Equivalent programs may differ. The course path also runs unit tests.",
    ),
    (
        "nemotron",
        "Nemotron Nano 4B",
        "nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1",
        "Sales operations",
        "crm",
        "Log a customer follow-up",
        "Match account and next action",
        "A fresh in-memory CRM grades each call. No live records change.",
    ),
    (
        "llama",
        "Llama 3.2 3B Instruct",
        "meta-llama/Llama-3.2-3B-Instruct",
        "Support routing",
        "exact",
        "Route incoming tickets",
        "Match a queue label",
        "Requires account access and acceptance of the applicable model terms.",
    ),
    (
        "liquid",
        "LFM2.5 1.2B",
        "LiquidAI/LFM2.5-1.2B-Instruct",
        "Local notes",
        "exact",
        "Extract an action item",
        "Match a concise action line",
        "Exact match is deliberately strict. Measure target-device latency separately.",
    ),
    (
        "inkling",
        "Inkling 2 Small",
        "thinkingmachines/Inkling-2-Small",
        "Chart extraction",
        "json",
        "Extract chart values",
        "Match all chart values",
        "Evaluation only. Use an external multimodal runtime to produce predictions.",
    ),
]


def example(k, i, folder):
    if k == "qwen":
        label, op = [
            ("add", "+"),
            ("multiply by", "*"),
            ("subtract", "-"),
            ("take the remainder modulo", "%"),
        ][i % 4]
        n = i // 4 + 2
        return (
            f"Return only a Python function named transform(x). Start with x, then {label} {n}. No markdown.",
            f"def transform(x):\n    return x {op} {n}",
        )
    if k == "nemotron":
        name = ["Alder", "Mesa", "Pine", "Delta", "Cove"][i % 5] + f" {i + 1}"
        key = f"A{100 + (i * 13) % 47}"
        action = ["send quote", "book demo", "share terms", "call back"][i % 4]
        accounts = [f"{name}={key}", f"Bay {i + 3}=B{i + 9}"]
        if i % 2:
            accounts.reverse()
        return (
            f"Return only JSON with tool log_note, account ID under account and next step under action. Directory: {'; '.join(accounts)}. Call with {name}. Next step: {action}.",
            json.dumps(dict(tool="log_note", account=key, action=action), separators=(",", ":")),
        )
    if k == "llama":
        issue, label = [
            ("Refund my duplicate invoice", "billing"),
            ("I cannot sign in", "access"),
            ("Page crashes on export", "bug"),
            ("Can I purchase more seats?", "sales"),
        ][i % 4]
        return (
            f"Return one queue label: access, bug, billing or sales. Ticket {i + 101}: {issue}",
            label,
        )
    if k == "liquid":
        who = ["Zoe", "Amir", "Dana", "Esme", "Jo"][i % 5]
        verb = ["check stock", "share notes", "book room", "test build"][i % 4]
        return (
            f'Return just owner and task as "Name - task". Day {i + 1}. Lunch moved. Action: {who} will {verb}.',
            f"{who} - {verb}",
        )
    data = dict(A=5 + i, B=24 - i)
    path = folder / "charts" / f"chart{i}.png"
    path.parent.mkdir(exist_ok=True)
    svg = '<svg width="400" height="250" xmlns="http://www.w3.org/2000/svg"><rect width="400" height="250" fill="white"/>'
    for j, (name, v) in enumerate(data.items()):
        x = 70 + j * 160
        y = 210 - v * 7
        svg += f'<rect x="{x}" y="{y}" width="90" height="{210 - y}" fill="#15785f"/><text x="{x + 38}" y="240" font-size="22">{name}</text><text x="{x + 34}" y="{y - 8}" font-size="22">{v}</text>'
    subprocess.run(
        ["inkscape", "--pipe", "-o", str(path)],
        input=(svg + "</svg>").encode(),
        check=True,
        stderr=subprocess.DEVNULL,
    )
    return (
        "Read the two bars. Return a JSON object with keys A and B and numeric values.",
        json.dumps(data),
    )


for k, name, repo, domain, metric, task, goal, note in profiles:
    folder = ROOT / k
    folder.mkdir(exist_ok=True)
    rows = []
    for i in range(12 if k == "inkling" else 40):
        prompt, target = example(k, i, folder)
        row = dict(
            id=f"{k}-{i:02}",
            split="train" if i < (8 if k == "inkling" else 32) else "eval",
            prompt=prompt,
            target=target,
        )
        if k == "inkling":
            row["image"] = f"charts/chart{i}.png"
        rows.append(row)
    profile = dict(
        key=k,
        name=name,
        repo=repo,
        domain=domain,
        metric=metric,
        task=task,
        goal=goal,
        note=note,
        mode="External evaluation" if k == "inkling" else "LoRA pilot",
        flavor="a100-large" if k == "nemotron" else "l4x1",
    )
    (folder / "profile.json").write_text(json.dumps(profile, indent=2) + "\n")
    (folder / "data.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    refs = {r["id"]: r["target"] for r in rows if r["split"] == "eval"}
    (folder / "oracle.json").write_text(json.dumps(refs, indent=2))
    (folder / "README.md").write_text(
        f"# {name}\n\n{domain} · {task}. {goal}. {note}\n\n[Model card](https://huggingface.co/{repo})\n\nSynthetic schema examples only. Rows share templates across splits. Replace with independently reviewed cases before measuring generalization. The oracle is a grading fixture. Keep it out of training.\n\nRun from the package root\n\n```sh\npython3 score.py {k} kits/{k}/oracle.json\n```\n"
    )
for k, *_ in profiles[:4]:
    folder = ROOT / k
    rows = [json.loads(x) for x in (folder / "data.jsonl").read_text().splitlines()]
    for i, r in enumerate(rows):
        if r["split"] == "train":
            r["rejected"] = rows[(i + 1) % 32]["target"]
    (folder / "preferences.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
