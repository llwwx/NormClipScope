"""Regression cases for independent."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import normclipscope as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="independent"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class IndependentTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("independent.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "independent.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_single_factor(self):
        self.assertEqual(check()["details"]["independent_only_ids"], ["s8"])
        for kind, values in [(1, [3, 1]), ("inf", [4, 4 / 3])]:
            steps = load()["steps"]
            for g, b in zip(steps[0]["groups"], values, strict=True):
                g["post"] = b
            result = check(norm_type=kind, steps=steps)
            self.assertTrue(result["ok"])
            self.assertEqual(result["summary"]["independent_only_steps"], 0)

    def test_l2_and_unexplained_mismatch(self):
        clean = load("clean")
        self.assertTrue(check(**clean, norm_type=2)["ok"])
        self.assertEqual(
            check(**load("flagged"), norm_type=2)["details"]["independent_only_ids"], []
        )

    def test_exact_tolerance_and_overflow(self):
        self.assertTrue(check(tolerance=1)["ok"])
        self.assertEqual(tool._factor(1e308, 1e308, 1e308), 0.5)
        with self.assertRaises(ValueError):
            tool._norm([1.7e308, 1.7e308], 2)

    def test_invalid_order(self):
        for value in (True, 0, "1", "infinity", None, 2.0, []):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "norm_type"):
                check(norm_type=value)
