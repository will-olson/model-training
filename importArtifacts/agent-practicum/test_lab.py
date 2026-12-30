import unittest, os, inspect
from unittest.mock import patch
from types import SimpleNamespace as N
from course import HfApi, plan, drive, metrics, report, FILES


class Fake:
    def __init__(self):
        self.jobs = []
        self.stage = "COMPLETED"

    def record(self, method, *a, **kw):
        inspect.signature(method).bind(self, *a, **kw)
        self.jobs.append(kw)
        return N(id=str(len(self.jobs)))

    def run_job(self, **kw):
        return self.record(HfApi.run_job, **kw)

    def run_uv_job(self, *a, **kw):
        return self.record(HfApi.run_uv_job, *a, **kw)

    def inspect_job(self, job_id):
        return N(status=N(stage=self.stage))

    def fetch_job_logs(self, job_id):
        return ["[compare] async - base: +0.10 [+0.04, +0.16]"]


@patch.dict(os.environ, HF_TOKEN="test")
class Test(unittest.TestCase):
    def setUp(self):
        self.api = Fake()
        self.doc = dict(steps=plan("me/test"), prefix="me/test", sha="a" * 40)

    def runlab(self):
        drive(self.api, self.doc, lambda: None)

    def test_plan(self):
        self.assertEqual(len(plan("me/test", 1)), 2)
        self.assertNotIn("status.json", FILES)
        self.assertEqual(len(plan("me/test", 4)), 9)

    def test_full(self):
        self.runlab()
        self.assertEqual(len(self.api.jobs), 13)
        self.assertIn("+10.00", self.doc["steps"][-1]["results"][0])
        for step, j in zip(self.doc["steps"], self.api.jobs):
            self.assertEqual(bool(step["output"]), "secrets" in j)
            for v in j.get("volumes", []):
                self.assertTrue(v.read_only)
        self.runlab()
        self.assertEqual(len(self.api.jobs), 13)

    def test_failed(self):
        self.api.stage = "ERROR"
        for _ in range(2):
            with self.assertRaises(RuntimeError):
                self.runlab()
        self.assertEqual(len(self.api.jobs), 1)

    def test_uncertain(self):
        self.doc["steps"][0]["state"] = "submitting"
        with self.assertRaises(RuntimeError):
            self.runlab()
        self.assertFalse(self.api.jobs)

    def test_resume(self):
        self.doc["steps"][0].update(state="active", job="existing")
        self.runlab()
        self.assertEqual(len(self.api.jobs), 12)

    def test_missing(self):
        self.assertIn("Inspect", report([])[0])
        self.assertFalse(metrics(["unrelated text"]))
        self.assertIn("unproven", report(["async - base: +0.01 [-0.04, +0.05]"])[1])


if __name__ == "__main__":
    unittest.main()
