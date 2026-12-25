import math
import unittest
from pathlib import Path

from normclipscope import analyze


class RegressionStep(unittest.TestCase):
    def test_actual_vector_clip(self):
        grads = [[3.0, 4.0], [0.0, 12.0]]
        cap = 6.5
        correct = [
            x * cap / math.sqrt(sum(v * v for g in grads for v in g)) for g in grads for x in g
        ]
        clipped = [correct[:2], correct[2:]]
        wrong = [[x * min(1, cap / math.hypot(*g)) for x in g] for g in grads]
        for post, ok in [(clipped, True), (wrong, False)]:
            result = analyze(
                {
                    "max_norm": cap,
                    "epsilon": 0,
                    "steps": [
                        {
                            "id": "clip",
                            "groups": [
                                {"name": str(i), "pre": math.hypot(*g), "post": math.hypot(*p)}
                                for i, (g, p) in enumerate(zip(grads, post, strict=True))
                            ],
                        }
                    ],
                },
                Path("."),
            )
            self.assertEqual(result["ok"], ok)
