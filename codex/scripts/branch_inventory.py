"""Record file-level dispositions for the pinned overnight branch snapshots."""
import json
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    "audit": "bd81a3d",
    "data-run": "4c8e8e2",
    "jobs": "687daa4",
    "models-growth": "3e0d2d0",
    "roadmap": "bbc33db",
    "vlm-support": "9b23cf3",
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True, stderr=subprocess.DEVNULL).strip()


def inventory():
    integration = git("rev-parse", "HEAD")
    main_base = "6afcb4b"
    current_tree = {line.split("\t", 1)[1]: line.split()[2] for line in git("ls-tree", "-r", integration).splitlines()}
    result = []
    for name, source in SOURCES.items():
        source_sha = git("rev-parse", source)
        ancestor = git("merge-base", main_base, source_sha)
        paths = git("diff", "--name-only", ancestor, source_sha).splitlines()
        source_tree = {line.split("\t", 1)[1]: line.split()[2] for line in git("ls-tree", "-r", source_sha).splitlines()}
        for path in paths:
            source_blob, current_blob = source_tree.get(path), current_tree.get(path)
            if source_blob and source_blob == current_blob:
                decision, reason = "integrated-identical", "Source bytes match the integration tree."
            elif name == "vlm-support":
                decision, reason = "deferred-vision", "Needs image-content plan binding and end-to-end worker/provider validation."
            elif current_blob and source_blob:
                decision, reason = "integrated-or-overlapping", "Current tree has different content at this path; see branch review for adaptations and remaining checks."
            elif path.startswith("out/") or path.startswith("trial/") or path.startswith("proposals/") or name == "roadmap":
                decision, reason = "retained-on-source", "Historical generated data, runbook, proposal or report remains on the pinned source branch."
            else:
                decision, reason = "deferred-research", "Not promoted; requires portable inputs, dependency checks and task-specific validation."
            result.append({"branch": name, "source_commit": source_sha, "path": path, "source_blob": source_blob,
                           "integration_blob": current_blob, "disposition": decision, "reason": reason})
    return {"main_baseline": main_base, "integration_head": integration,
            "note": "Byte identity and disposition inventory. Differing paths are not a line-by-line semantic audit.",
            "counts": dict(Counter(row["disposition"] for row in result)), "files": result}


if __name__ == "__main__":
    output = ROOT / "codex/artifacts/branch-integration/inventory.json"
    output.write_text(json.dumps(inventory(), indent=2) + "\n", encoding="utf-8")
