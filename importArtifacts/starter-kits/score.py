"""Compare prediction maps on the same eval rows. Works offline."""

from practicum.evaluation import *
import argparse


def main():
    p = argparse.ArgumentParser()
    p.add_argument("model")
    p.add_argument("predictions")
    p.add_argument("--baseline")
    p.add_argument("--dataset")
    p.add_argument("--metric", choices=["exact", "python", "json", "crm"])
    a = p.parse_args()
    folder = Path(__file__).resolve().parent / "kits" / a.model
    metric = a.metric or json.loads((folder / "profile.json").read_text())["metric"]
    rows = load_rows(a.dataset or folder / "data.jsonl", metric)

    def read(path):
        pred = json.loads(Path(path).read_text())
        if not isinstance(pred, dict):
            raise ValueError("Expected a JSON object mapping IDs to strings")
        return evaluate(rows, pred, metric)

    b = read(a.predictions)
    result = (
        paired(read(a.baseline), b)
        if a.baseline
        else dict(n=len(b), score=sum(b.values()) / len(b), by_id=b)
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
