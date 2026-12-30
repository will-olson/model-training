from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace as N
from tempfile import TemporaryDirectory
from decimal import Decimal
import json, inspect, os
from pathlib import Path
import lab
from practicum.evaluation import load_rows, evaluate, paired, validate, normalize
from practicum.cloud import ROOT, submit, follow, bundle, HfApi


class Data(TestCase):
    def setUp(self):
        self.data = load_rows(ROOT / "kits/nemotron/data.jsonl", "crm")

    def test_five_profiles(self):
        for key in lab.KEYS:
            m = lab.profile(key)
            p = ROOT / "kits" / key
            rows = load_rows(p / "data.jsonl", m["metric"])
            oracle = json.loads((p / "oracle.json").read_text())
            flags = evaluate(rows, oracle, m["metric"])
            self.assertTrue(all(flags.values()))
            self.assertEqual(set(flags), set(oracle))
            for r in rows:
                if "image" in r:
                    self.assertTrue((p / r["image"]).exists())

    def test_duplicate(self):
        self.data[-1]["prompt"] = self.data[0]["prompt"].upper()
        with self.assertRaises(ValueError):
            validate(self.data, "crm")

    def test_secret(self):
        self.data[0]["prompt"] = "hf_" + "a" * 30
        with self.assertRaises(ValueError):
            validate(self.data, "crm")

    def test_missing_scores_zero(self):
        self.assertEqual(sum(evaluate(self.data, {}, "crm").values()), 0)

    def test_wrong_customer(self):
        p = self.data[-1]
        args = json.loads(p["target"])
        args["account"] = "wrong"
        self.assertFalse(evaluate(self.data, {p["id"]: json.dumps(args)}, "crm")[p["id"]])

    def test_paired(self):
        d = paired(dict(a=0, b=1, c=0), dict(a=1, b=0, c=0))
        self.assertEqual((d["better"], d["worse"], d["tied"]), (1, 1, 1))
        with self.assertRaises(ValueError):
            paired({"a": 0}, {"b": 1})

    def test_ast(self):
        self.assertEqual(normalize("x+1", "python"), normalize("x + 1", "python"))

    def test_dry_run(self):
        with patch("lab.HfApi", side_effect=AssertionError):
            lab.main(["train", "--model", "nemotron"])

    def test_vision_refusal(self):
        with self.assertRaises(SystemExit):
            lab.main(["train", "--model", "inkling", "--paid"])


class API:
    def __init__(self):
        self.created = []
        self.private = True

    def list_jobs_hardware(self):
        return [N(name="a100-large", unit_label="minute", unit_cost_usd=0.04)]

    def whoami(self):
        return {"name": "example"}

    def model_info(self, r):
        return N(sha="a" * 40)

    def auth_check(self, *a, **kw):
        pass

    def create_repo(self, *a, **kw):
        inspect.signature(HfApi.create_repo).bind(self, *a, **kw)
        assert kw["private"] and not kw["exist_ok"]
        self.created.append(kw["repo_type"])

    def repo_info(self, *a, **kw):
        return N(private=self.private)

    def upload_file(self, **kw):
        return N(oid="b" * 40)

    def run_uv_job(self, s, **kw):
        inspect.signature(HfApi.run_uv_job).bind(self, s, **kw)
        assert Path(s).read_text() == bundle()
        compile(bundle(), "worker", "exec")
        self.kw = kw
        return N(id="test-job", url="mock")

    def inspect_job(self, **kw):
        return N(status=N(stage="COMPLETED"), url="mock")

    def snapshot_download(self, r, **kw):
        for name in kw["allow_patterns"]:
            (Path(kw["local_dir"]) / name).write_text(self.kw["env"]["AP_CONFIG"])


@patch.dict(os.environ, HF_TOKEN="fake-secret")
class Cloud(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.api = API()

    def submit(self, cost="5"):
        submit(
            self.api,
            lab.profile("nemotron"),
            load_rows(ROOT / "kits/nemotron/data.jsonl", "crm"),
            dict(metric="crm", epochs=1),
            minutes=60,
            budget=Decimal(cost),
            folder=self.tmp.name,
        )

    def test_admission(self):
        for val in ["1", "NaN", "Infinity", "0"]:
            with self.assertRaises(ValueError):
                self.submit(val)
        self.assertFalse(self.api.created)

    def test_privacy(self):
        self.api.private = False
        with self.assertRaises(RuntimeError):
            self.submit()
        self.assertFalse(hasattr(self.api, "kw"))

    def test_receipt_and_export(self):
        self.submit()
        receipt = next(Path(self.tmp.name).glob("*/receipt.json"))
        self.assertNotIn("fake-secret", receipt.read_text())
        self.assertTrue(self.api.kw["volumes"][0].read_only)
        self.assertEqual(self.api.kw["attempts"], 1)
        self.assertEqual(self.api.created, ["dataset", "model"])
        follow(self.api, receipt, "export")
        self.assertTrue((receipt.parent / "adapter/report.json").exists())
        with self.assertRaises(ValueError):
            follow(self.api, receipt, "export")
