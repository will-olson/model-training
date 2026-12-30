#!/usr/bin/env python3
"""N5 | KR1.3 — QUEUE-001 offline reproduction. Does not modify mt-run."""
import json, shlex, subprocess, tempfile
from pathlib import Path

ROOT = Path("/workspace/mt-run")

def load(p):
    return [json.loads(line) for line in Path(p).read_text().splitlines() if line.strip()]

def main():
    queue = json.loads(subprocess.check_output(
        ["git", "-C", str(ROOT), "show", "f1e2ac2:trial/20261230/queue.json"], text=True))
    with tempfile.TemporaryDirectory(prefix="queue001-") as td:
        tmp = Path(td)
        home = tmp / "home"
        home.mkdir()

        def run(label, cmd):
            sandbox = [
                "bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc",
                "--bind", str(tmp), str(tmp), "--tmpfs", str(ROOT / "runs"),
                "--unshare-net", "--die-with-parent", "--clearenv",
            ]
            env = {
                "PATH": f"{ROOT}/.venv/bin:/usr/bin:/bin",
                "HOME": str(home),
                "PYTHONDONTWRITEBYTECODE": "1",
                "HF_HUB_OFFLINE": "1",
                "TRANSFORMERS_OFFLINE": "1",
                "MODEL_TRAINING_ROOT": str(ROOT),
            }
            for k, v in env.items():
                sandbox += ["--setenv", k, v]
            p = subprocess.run(sandbox + ["--chdir", str(ROOT), "--"] + cmd,
                               capture_output=True, text=True, timeout=60)
            def compact(s):
                try:
                    obj = json.loads(s)
                    if isinstance(obj, dict):
                        obj.pop("by_id", None)
                    return obj
                except Exception:
                    return s.strip()
            print(json.dumps({"test": label, "exit": p.returncode,
                              "stdout": compact(p.stdout), "stderr": compact(p.stderr)}))

        for q in queue:
            original = q.get("commands", {}).get("step0_offline_score_cmd")
            if not original:
                continue
            name = q["id"].split("-")[0]
            rows = load(ROOT / q["challenge"])
            preds = tmp / f"{name}-preds.json"
            compact = tmp / f"{name}-compact-preds.json"
            preds.write_text(json.dumps({r["id"]: r["target"] if isinstance(r["target"], str)
                                         else json.dumps(r["target"]) for r in rows}))
            parsed = json.loads(preds.read_text())
            compact.write_text(json.dumps({
                k: json.dumps(json.loads(v), sort_keys=True, separators=(",", ":"))
                for k, v in parsed.items()
            }))
            args = shlex.split(original)[3:]
            args = [str(preds) if a == "<base_predictions.json>" else a for a in args]
            cmd = [str(ROOT / ".venv/bin/train")] + args
            print(json.dumps({"queue": q["id"], "rows": len(rows),
                              "splits": sorted({str(r.get("split")) for r in rows}),
                              "columns": sorted({k for r in rows for k in r})}))
            run(name + " queued", cmd)

            # Diagnostic copy only: relabel challenge rows as eval and add training rows.
            train = []
            for r in load(ROOT / q["dataset_full"]):
                if r.get("split") == "train":
                    train.append(r)
                    if len(train) == 20:
                        break
            diag = tmp / f"{name}-diagnostic.jsonl"
            diag_rows = train + [dict(r, split="eval") for r in rows]
            diag.write_text("".join(json.dumps(r) + "\n" for r in diag_rows))
            dcmd = list(cmd)
            dcmd[dcmd.index("--dataset") + 1] = str(diag)
            run(name + " diagnostic default", dcmd)
            run(name + " diagnostic --metric json", dcmd + ["--metric", "json"])
            ccmd = list(dcmd)
            ccmd[ccmd.index(str(preds))] = str(compact)
            run(name + " diagnostic compact default", ccmd)
            run(name + " diagnostic compact --metric json", ccmd + ["--metric", "json"])
            tcmd = list(dcmd)
            tcmd[3] = q["recipe"]
            run(name + " diagnostic task recipe", tcmd)
            if name == "Q1":
                run(name + " unsupported --override", cmd + ["--override", "json"])

        # If the current checkout contains the standalone replacement, verify it too.
        current = json.loads((ROOT / "trial/20261230/queue.json").read_text())
        for q in current:
            cmd_text = q.get("commands", {}).get("step0_offline_score_cmd", "")
            if "generators.base_eval" not in cmd_text:
                continue
            name = q["id"].split("-")[0]
            rows = load(ROOT / q["challenge"])
            good, equivalent, wrong = {}, {}, {}
            for row in rows:
                rid = str(row["id"])
                target = row["target"]
                good[rid] = target if isinstance(target, str) else json.dumps(target)
                obj = json.loads(target) if isinstance(target, str) else target
                equivalent[rid] = json.dumps(
                    dict(reversed(list(obj.items()))) if isinstance(obj, dict) else obj,
                    ensure_ascii=False, indent=2)
                wrong[rid] = "incorrect prediction"
            args = shlex.split(cmd_text)
            start = args.index("-m")
            for label, pred in [("oracle", good), ("equivalent", equivalent),
                                ("wrong", wrong), ("missing", {})]:
                path = tmp / f"{name}-new-{label}.json"
                path.write_text(json.dumps(pred))
                tail = [str(path) if a == "<base_predictions.json>" else a for a in args[start:]]
                run(name + " standalone " + label,
                    [str(ROOT / ".venv/bin/python")] + tail)

if __name__ == "__main__":
    main()
