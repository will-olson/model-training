"""Advisory only. This local mirror must never stand in for NZChiefy's tools
and must never weaken them. A local pass here is not an NZChiefy clearance.

Mirror of NZChiefy's three train-only lookups and sentence-leak metric.

Implements:
- train_exact: exact sentence lookup from train + spec priority tie-break
- train_fuzzy_nn: nearest-neighbor (no threshold) using 0.5 * IDF word cosine
  + 0.5 * char-4gram cosine + spec priority tie-break
- train_ngram: label-pure word 1..7-gram lookup (freq >= 5, weighted n^2)
  + spec priority tie-break
- sentence_leak: flags any challenge or anchor content sentence whose nearest
  training sentence has word 5-gram Jaccard >= 0.70 OR combined similarity
  (equal mean of IDF word cosine and char 4-gram cosine) >= 0.80.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

STOP = set(
    """a an the and or of to in on for with from by at as is are was were be been being
    our we us they their them this that these those it its it's has have had do does did
    not no can cannot could would will still before after into out over via who what where
    when why how someone any all more than also very please need needs want wants wanted
    like just now since while if then there here some""".split()
)

OVERRIDE = r"(?P<ov>\(Initial auto-triage guessed.*?supersedes that\.\))"
P1_PATTERNS = [
    ("email", re.compile(r"^Support Email from (?P<person>.+?) \((?P<org>.*), Account (?P<acct>[A-Z]+-\d+)\): ?(?:" + OVERRIDE + r" ?)?(?P<issue>.*)$", re.S)),
    ("chat", re.compile(r"^(?P<kind>Live chat|Case intake) \[(?P<acct>[A-Z]+-\d+) / (?P<org>.*)\] (?P<person>.+?): (?P<issue>.*)$", re.S)),
    ("semi", re.compile(r"^Account=(?P<acct>[A-Z]+-\d+) \| Org=(?P<org>.*?) \| Contact=(?P<person>.*?) \| Issue=(?P<issue>.*)$", re.S)),
    ("table", re.compile(r"^Incoming Triage Ticket ?(?:" + OVERRIDE + r")?\n- Account: (?P<acct>[A-Z]+-\d+) \((?P<org>.*)\)\n- Reporter: (?P<person>.*?)\n- Summary: (?P<issue>.*)$", re.S)),
    ("handoff", re.compile(r"^Escalation handoff for (?P<org>.*?) under account (?P<acct>[A-Z]+-\d+): ?(?:" + OVERRIDE + r" ?)?(?P<person>.*?) reported that (?P<issue>.*)$", re.S)),
]

FOOTER_PREFIXES = (
    "Classify and route under ",
    "Adjudicate under ",
    "Decide under ",
    "Triage under ",
)


def canon(target: Any) -> str:
    if isinstance(target, str):
        target = json.loads(target)
    return json.dumps(target, sort_keys=True, separators=(",", ":"))


def label_priority(label_json: str) -> tuple[int, int, str]:
    obj = json.loads(label_json)
    prio = str(obj.get("priority", "P9"))
    p_num = int(prio[1:]) if len(prio) >= 2 and prio[1:].isdigit() else 9
    sec = 0 if obj.get("category") == "security" else 1
    return (p_num, sec, label_json)


def mask_text(s: str) -> str:
    s = re.sub(r"\b([A-Z]{2,})-\d+\b", lambda m: m.group(1) + "-<ID>", s)
    s = re.sub(r"\S+@\S+", "<EMAIL>", s)
    s = re.sub(r"\d+(?:[.,]\d+)*", "<NUM>", s)
    return s.lower()


def tokens(s: str) -> list[str]:
    return re.findall(r"<[a-z]+>|[a-z0-9]+(?:-[a-z0-9]+)*", s.lower())


def stem(w: str) -> str:
    if len(w) > 5 and w.endswith("ing"):
        return w[:-3]
    if len(w) > 4 and w.endswith("ed"):
        return w[:-2]
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def content_tokens(s: str) -> list[str]:
    return [stem(w) for w in s.split() if w not in STOP and not w.startswith("<")]


def strip_footer(prompt: str) -> str:
    lines = prompt.splitlines()
    while lines and any(lines[-1].strip().startswith(p) for p in FOOTER_PREFIXES):
        lines.pop()
    return "\n".join(lines).strip()


def strip_p1_boilerplate(issue: str) -> str:
    issue = re.sub(r"prior closed ticket tkt-<id> was unrelated\.?", " ", issue, flags=re.I)
    issue = re.sub(r"\(initial auto-triage guessed low-priority general queue, but customer detail below supersedes that\.\)", " ", issue, flags=re.I)
    issue = re.sub(r"the earlier note does not control if a higher-priority clause is present\.?", " ", issue, flags=re.I)
    issue = re.sub(r"an earlier note on the same ticket said:", ".", issue, flags=re.I)
    return issue


def split_sentences(s: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n|\s+\|\s+", s)
    out = []
    for p in parts:
        norm = " ".join(tokens(p))
        if norm:
            out.append(norm)
    return out


def extract_clauses(prompt: str) -> list[str]:
    body = strip_footer(prompt)
    for _, pat in P1_PATTERNS:
        m = pat.match(body)
        if m:
            issue = mask_text(m.groupdict()["issue"])
            return split_sentences(strip_p1_boilerplate(issue))
    return split_sentences(mask_text(body))


def ngrams(ts: list[str], n: int) -> list[str]:
    return [" ".join(ts[i : i + n]) for i in range(len(ts) - n + 1)]


class _SimIndex:
    """Exact inverted-index scorer for IDF word cosine, char-4gram cosine, and word 5-gram Jaccard."""

    def __init__(self, sentences: list[str], labels: list[str] | None = None) -> None:
        self.sentences = sentences
        self.labels = labels
        self.n_docs = len(sentences)
        self.df: Counter[str] = Counter()
        for s in sentences:
            self.df.update(set(content_tokens(s)))
        self.w_inv: dict[str, list[tuple[int, float]]] = defaultdict(list)
        self.c_inv: dict[str, list[tuple[int, float]]] = defaultdict(list)
        self.g5_inv: dict[str, list[int]] = defaultdict(list)
        self.g5_len: list[int] = []
        for idx, s in enumerate(sentences):
            wu, cu, g5 = self._encode(s)
            for k, v in wu.items():
                self.w_inv[k].append((idx, v))
            for k, v in cu.items():
                self.c_inv[k].append((idx, v))
            for g in g5:
                self.g5_inv[g].append(idx)
            self.g5_len.append(len(g5))

    def _encode(self, s: str) -> tuple[dict[str, float], dict[str, float], set[str]]:
        ct = content_tokens(s)
        w_raw = {tok: 1.0 + math.log((1.0 + self.n_docs) / (1.0 + self.df[tok])) for tok in set(ct)}
        wn = math.sqrt(sum(v * v for v in w_raw.values()))
        wu = {k: v / wn for k, v in w_raw.items()} if wn else {}
        cs = " " + " ".join(ct) + " "
        c_raw = Counter(cs[i : i + 4] for i in range(max(0, len(cs) - 3)))
        cn = math.sqrt(sum(v * v for v in c_raw.values()))
        cu = {k: v / cn for k, v in c_raw.items()} if cn else {}
        g5 = set(ngrams(s.split(), 5))
        return wu, cu, g5

    def best_label(self, query: str) -> tuple[float, str]:
        assert self.labels is not None
        wu, cu, _ = self._encode(query)
        w_dot: dict[int, float] = defaultdict(float)
        for tok, qw in wu.items():
            for idx, tw in self.w_inv.get(tok, ()):
                w_dot[idx] += qw * tw
        c_dot: dict[int, float] = defaultdict(float)
        for g, qc in cu.items():
            for idx, tc in self.c_inv.get(g, ()):
                c_dot[idx] += qc * tc
        scores: dict[str, float] = {}
        for idx in set(w_dot.keys()) | set(c_dot.keys()):
            sc = 0.5 * w_dot.get(idx, 0.0) + 0.5 * c_dot.get(idx, 0.0)
            lab = self.labels[idx]
            if sc > scores.get(lab, -1.0):
                scores[lab] = sc
        if not scores:
            return (0.0, self.labels[0])
        best_lab = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        return (scores[best_lab], best_lab)

    def max_leak(self, query: str) -> tuple[float, float, str]:
        wu, cu, g5 = self._encode(query)
        w_dot: dict[int, float] = defaultdict(float)
        for tok, qw in wu.items():
            for idx, tw in self.w_inv.get(tok, ()):
                w_dot[idx] += qw * tw
        c_dot: dict[int, float] = defaultdict(float)
        for g, qc in cu.items():
            for idx, tc in self.c_inv.get(g, ()):
                c_dot[idx] += qc * tc
        g5_inter: dict[int, int] = defaultdict(int)
        for g in g5:
            for idx in self.g5_inv.get(g, ()):
                g5_inter[idx] += 1

        best_sim = 0.0
        best_src = ""
        for idx in set(w_dot.keys()) | set(c_dot.keys()):
            sc = 0.5 * w_dot.get(idx, 0.0) + 0.5 * c_dot.get(idx, 0.0)
            if sc > best_sim:
                best_sim = sc
                best_src = self.sentences[idx]

        best_j5 = 0.0
        q_len = len(g5)
        if q_len:
            for idx, inter in g5_inter.items():
                j5 = inter / (q_len + self.g5_len[idx] - inter)
                if j5 > best_j5:
                    best_j5 = j5
                    if best_j5 >= 0.70 and best_sim < 0.80:
                        best_src = self.sentences[idx]
        return best_j5, best_sim, best_src


class TrainIndex:
    def __init__(self, train_rows: list[dict[str, Any]]) -> None:
        self.n_train = len(train_rows)
        sent_counts: dict[str, Counter[str]] = defaultdict(Counter)
        gram_counts: dict[int, dict[str, Counter[str]]] = {n: defaultdict(Counter) for n in range(1, 8)}
        label_counts: Counter[str] = Counter()

        for row in train_rows:
            lab = canon(row["target"])
            label_counts[lab] += 1
            cls = extract_clauses(row["prompt"])
            for cl in cls:
                sent_counts[cl][lab] += 1
            for n in range(1, 8):
                seen = set()
                for cl in cls:
                    for g in ngrams(cl.split(), n):
                        seen.add(g)
                for g in seen:
                    gram_counts[n][g][lab] += 1

        self.majority = sorted(label_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        self.all_train_sentences = sorted(sent_counts.keys())

        self.pure_bank: dict[str, str] = {
            s: next(iter(ctr.keys()))
            for s, ctr in sorted(sent_counts.items())
            if len(ctr) == 1
        }
        self.maj_bank: dict[str, str] = {
            s: sorted(ctr.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
            for s, ctr in sorted(sent_counts.items())
        }

        self.grams: dict[int, dict[str, str]] = {}
        for n in range(1, 8):
            self.grams[n] = {
                g: next(iter(ctr.keys()))
                for g, ctr in gram_counts[n].items()
                if sum(ctr.values()) >= 5 and len(ctr) == 1
            }

        active_bank = self.pure_bank if self.pure_bank else self.maj_bank
        self.active_bank = active_bank
        sents = list(active_bank.keys())
        labs = [active_bank[s] for s in sents]
        self._fuzzy_idx = _SimIndex(sents, labs)

    def _solve(self, hits: list[tuple[float, str]]) -> str:
        if not hits:
            return self.majority
        return sorted(hits, key=lambda x: (label_priority(x[1]), -x[0]))[0][1]

    def predict_exact(self, prompt: str) -> str:
        hits = []
        for cl in extract_clauses(prompt):
            if cl in self.pure_bank:
                hits.append((1.0, self.pure_bank[cl]))
        return self._solve(hits)

    def predict_ngram(self, prompt: str) -> str:
        hits = []
        for cl in extract_clauses(prompt):
            ts = cl.split()
            votes: Counter[str] = Counter()
            for n in range(1, 8):
                for g in set(ngrams(ts, n)):
                    if g in self.grams[n]:
                        if n == 1 and (g in STOP or len(g) < 3 or g.startswith("<")):
                            continue
                        votes[self.grams[n][g]] += n * n
            if votes:
                lab, sc = sorted(votes.items(), key=lambda kv: (-kv[1], kv[0]))[0]
                hits.append((float(sc), lab))
        return self._solve(hits)

    def predict_fuzzy_nn(self, prompt: str, cache: dict[str, tuple[float, str]] | None = None) -> str:
        if cache is None:
            cache = {}
        hits = []
        for cl in extract_clauses(prompt):
            if cl not in cache:
                if cl in self.pure_bank:
                    cache[cl] = (2.0, self.pure_bank[cl])
                else:
                    cache[cl] = self._fuzzy_idx.best_label(cl)
            hits.append(cache[cl])
        return self._solve(hits)

    def sentence_leaks(self, rows: list[dict[str, Any]], extra_train_sentences: list[str] | None = None) -> dict[str, Any]:
        pool = sorted(set(self.all_train_sentences) | set(extra_train_sentences or ()))
        sim_idx = _SimIndex(pool)
        uniq_test = sorted({cl for r in rows for cl in extract_clauses(r["prompt"])})
        leaked_sents: list[dict[str, Any]] = []
        max_j5_overall = 0.0
        max_sim_overall = 0.0
        for cl in uniq_test:
            best_j5, best_sim, best_src = sim_idx.max_leak(cl)
            if best_j5 > max_j5_overall:
                max_j5_overall = best_j5
            if best_sim > max_sim_overall:
                max_sim_overall = best_sim
            if best_j5 >= 0.70 or best_sim >= 0.80:
                leaked_sents.append({
                    "sentence": cl,
                    "max_j5": round(best_j5, 4),
                    "max_sim": round(best_sim, 4),
                    "nearest_train": best_src,
                })
        return {
            "unique_test_sentences": len(uniq_test),
            "leaked_unique_sentences": len(leaked_sents),
            "max_j5": round(max_j5_overall, 4),
            "max_sim": round(max_sim_overall, 4),
            "examples": leaked_sents[:5],
        }


def audit_family(
    family: str,
    fdir: Path,
    extra_train_sentences: list[str] | None = None,
) -> dict[str, Any]:
    def load(name: str) -> list[dict[str, Any]]:
        p = fdir / name
        if not p.exists():
            return []
        return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]

    te = load("train_eval.jsonl")
    train = [r for r in te if r.get("split") == "train"]
    ch = load("challenge.jsonl")
    anchors = load("gold_anchor_60.jsonl")

    idx = TrainIndex(train)
    out: dict[str, Any] = {
        "family": family,
        "n_train": len(train),
        "n_pure_train_sentences": len(idx.pure_bank),
        "n_all_train_sentences": len(idx.all_train_sentences),
    }
    for split_name, rows in (("challenge", ch), ("anchors", anchors)):
        if not rows:
            continue
        f_cache: dict[str, tuple[float, str]] = {}
        ex_ok = sum(1 for r in rows if idx.predict_exact(r["prompt"]) == canon(r["target"]))
        fz_ok = sum(1 for r in rows if idx.predict_fuzzy_nn(r["prompt"], f_cache) == canon(r["target"]))
        ng_ok = sum(1 for r in rows if idx.predict_ngram(r["prompt"]) == canon(r["target"]))
        leaks = idx.sentence_leaks(rows, extra_train_sentences=extra_train_sentences)
        n = len(rows)
        out[split_name] = {
            "n": n,
            "exact": round(ex_ok / n, 4),
            "fuzzy_nn": round(fz_ok / n, 4),
            "ngram": round(ng_ok / n, 4),
            "leaked_sentences": leaks["leaked_unique_sentences"],
            "unique_sentences": leaks["unique_test_sentences"],
            "max_j5": leaks["max_j5"],
            "max_sim": leaks["max_sim"],
            "leak_examples": leaks["examples"],
            "passes_bar": (ex_ok / n < 0.70 and fz_ok / n < 0.70 and ng_ok / n < 0.70 and leaks["leaked_unique_sentences"] == 0),
        }
    return out


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="/workspace/mt-run")
    args = ap.parse_args()
    root = Path(args.root)
    fams = [
        ("vespera_support", root / "out/high_roi_private/vespera_support"),
        ("vespera_support_v3", root / "out/high_roi_private/vespera_support_v3"),
        ("kestrel_refund_adjudication", root / "out/policy_judgment/kestrel_refund_adjudication"),
        ("vespera_access_approval", root / "out/policy_judgment/vespera_access_approval"),
        ("insurance_claim_triage", root / "out/policy_judgment/insurance_claim_triage"),
    ]
    p1_te = root / "out/high_roi_private/vespera_support/train_eval.jsonl"
    p1_train_sents: list[str] = []
    if p1_te.exists():
        p1_rows = [json.loads(l) for l in p1_te.read_text(encoding="utf-8").splitlines() if l.strip()]
        p1_train_sents = sorted({cl for r in p1_rows if r.get("split") == "train" for cl in extract_clauses(r["prompt"])})

    results = []
    for name, d in fams:
        if not (d / "challenge.jsonl").exists():
            continue
        extra = None if name == "vespera_support" else p1_train_sents
        results.append(audit_family(name, d, extra_train_sentences=extra))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
