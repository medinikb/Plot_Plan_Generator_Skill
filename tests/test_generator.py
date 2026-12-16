"""Check the generator through the same command a project user runs."""

import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path
from uuid import uuid4
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "generate.py"
DEMO = ROOT / "examples" / "demo.json"
SVG = "{http://www.w3.org/2000/svg}"


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        work = ROOT / "out" / str(uuid4())
        work.mkdir(parents=True)
        self.input = work / "test.json"
        self.out = work / "results"
        self.addCleanup(self.clean_work, work)
        self.plan = json.loads(DEMO.read_text(encoding="utf-8"))

    def clean_work(self, work):
        if self.out.is_dir():
            for name in ("plot-plan.svg", "review.csv"):
                (self.out / name).unlink(missing_ok=True)
            self.out.rmdir()
        self.input.unlink(missing_ok=True)
        work.rmdir()

    def run_plan(self):
        self.input.write_text(json.dumps(self.plan), encoding="utf-8")
        return subprocess.run(
            [sys.executable, SCRIPT, self.input, "--schematic-only", "--out", self.out],
            capture_output=True, text=True, check=False,
        )

    def read_rows(self):
        with (self.out / "review.csv").open(encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))

    def test_example_scale_and_clearance_results(self):
        result = self.run_plan()
        self.assertEqual(result.returncode, 0, result.stderr)
        svg = ElementTree.parse(self.out / "plot-plan.svg").getroot()
        self.assertEqual((svg.get("width"), svg.get("height")), ("420mm", "297mm"))
        tank = svg.find(f"{SVG}circle")
        self.assertAlmostEqual(float(tank.get("r")) * 2, 36)
        rows = {r["check_id"]: r for r in self.read_rows() if r["check_type"] == "criterion"}
        for ident, actual, status in (
            ("DEMO-01", 27, "PASS"), ("DEMO-02", 33, "PASS"),
            ("DEMO-03", 23, "FAIL"), ("DEMO-04", 44, "HOLD"),
        ):
            with self.subTest(ident=ident):
                self.assertEqual(rows[ident]["status"], status)
                self.assertEqual(float(rows[ident]["actual_m"]), actual)

    def test_rejects_unprintable_requested_scale(self):
        self.plan["sheet"]["scale"] = 500
        result = self.run_plan()
        self.assertEqual(result.returncode, 2)
        self.assertIn("does not fit", result.stderr)
        self.assertFalse(self.out.exists())

    def test_flags_overlap_overrun_and_unplaced_facility(self):
        self.plan["facilities"][0]["geometry"]["x_m"] = 12
        self.plan["facilities"][1]["geometry"]["x_m"] = 20
        self.plan["facilities"][2]["geometry"] = None
        result = self.run_plan()
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = self.read_rows()
        self.assertTrue(any(r["check_type"] == "overlap" and r["status"] == "FAIL" for r in rows))
        by_id = {r["from"]: r for r in rows if r["check_type"] == "containment"}
        self.assertEqual(by_id["T-101"]["actual_m"], "-6.0")
        self.assertEqual(by_id["PH-01"]["status"], "HOLD")

    def test_rejects_numeric_strings_and_duplicate_ids(self):
        self.plan["facilities"][0]["geometry"]["diameter_m"] = "36"
        self.assertIn("must be a finite number", self.run_plan().stderr)
        self.plan["facilities"][0]["geometry"]["diameter_m"] = 36
        self.plan["facilities"][0]["id"] = self.plan["facilities"][1]["id"]
        self.assertIn("duplicate facility ID", self.run_plan().stderr)

    def test_near_threshold_fails_without_rounding(self):
        self.plan["facilities"][1]["geometry"]["x_m"] = 112.999999
        result = self.run_plan()
        self.assertEqual(result.returncode, 0, result.stderr)
        row = next(r for r in self.read_rows() if r["check_id"] == "DEMO-01")
        self.assertEqual(row["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()
