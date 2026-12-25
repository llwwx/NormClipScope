import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from normclipscope import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"
GOOD = json.loads((ROOT / "clean.json").read_text(encoding="utf-8"))
BAD = json.loads((ROOT / "flagged.json").read_text(encoding="utf-8"))


class AcceptanceTest(unittest.TestCase):
    def test_positive(self):
        self.assertTrue(analyze(GOOD, ROOT)["ok"])

    def test_negative(self):
        self.assertFalse(analyze(BAD, ROOT)["ok"])

    def test_deterministic(self):
        self.assertEqual(analyze(GOOD, ROOT), analyze(GOOD, ROOT))

    def test_cli_positive_negative(self):
        for name, code in [("clean", 0), ("flagged", 1)]:
            with self.subTest(name=name):
                p = subprocess.run(
                    [sys.executable, "-m", "normclipscope", str(ROOT / (name + ".json")), "--json"],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, code, p.stderr)
                self.assertEqual(json.loads(p.stdout), analyze(GOOD if code == 0 else BAD, ROOT))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('{"x":1,"x":2}', encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-m", "normclipscope", str(p), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 2)
            self.assertIn("duplicate JSON key", r.stderr)

    def test_global_same_but_wrong_groups(self):
        r = analyze(BAD, ROOT)
        self.assertEqual(r["details"]["steps"][0]["post_norm"], 2.5)
        self.assertEqual(r["summary"]["group_mismatches"], 2)

    def test_zero(self):
        x = dict(GOOD, steps=[{"id": "z", "groups": [{"name": "zero", "pre": 0, "post": 0}]}])
        self.assertTrue(analyze(x, ROOT)["ok"])

    def test_bad_cap(self):
        with self.assertRaises(ValueError):
            analyze(dict(GOOD, max_norm=-1), ROOT)
