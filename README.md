<div align="center">

<img src="assets/banner.svg" alt="NormClipScope · One scale factor, two groups" width="100%">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/NormClipScope/actions/workflows/ci.yml)

</div>

**Check gradient logs for layers clipped separately when a single global norm should govern every group.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

## One-minute demo

With an L1 cap of 4, group norms 6 and 2 should become 3 and 1. A log showing 4 and 2 instead is consistent with clipping each group separately.

From the checkout with Python 3.11 or later

```bash
python normclipscope.py examples/independent.json --json
```

[Input](examples/independent.json) → [Full report](examples/independent.report.json) · `REVIEW` · exit `1`.

<details>
<summary>Inspect the JSON example</summary>

Input

```json
{"max_norm":4,"norm_type":1,"epsilon":0,"steps":[{"id":"s8","groups":[{"name":"backbone","pre":6,"post":4},{"name":"head","pre":2,"post":2}]}]}
```

Reported `summary`

```json
{"steps":1,"group_mismatches":2,"norm_type":1,"independent_only_steps":1}
```

</details>

<img src="assets/concept.svg" alt="At step s8 the L1 norm fell from 8 to 6. A shared factor of 0.5 would have reduced it to 4." width="100%">

> Check where the clip call sits in your optimizer loop. The log matches two independent caps, even though the combined norm is still above 4.

## Choosing a norm for the log

Set `norm_type` to integer `1` for a sum, integer `2` for the Euclidean norm or string `"inf"` for the maximum. Use that same norm for every recorded `pre` and `post`. The shared factor is `min(1, max_norm / (norm + epsilon))`, with 1 for a zero denominator. A group passes when its absolute error is at most `tolerance × max(1, expected)`. Both `epsilon` and `tolerance` default to `1e-6`.

With an explicit norm, `details.independent_only_ids` lists steps where at least one global comparison fails and all independent comparisons pass. Here it contains `s8`. These scalar checks cannot identify a particular optimizer or recover a gradient direction. Omit the field to keep the original L2 report.

## Why NormClipScope?

- Each layer clips independently.
- One group misses the global scale.
- A logged norm comes from the wrong step.

## How it works

By default, compute a global L2 norm from disjoint parameter-group norms and verify the expected uniform norm reduction, including epsilon. Detect per-group clipping masked by a plausible final total norm.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python normclipscope.py examples/clean.json
python -m pip install .
normclipscope examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
normclipscope examples/flagged.json
```

<img src="assets/demo.svg" alt="NormClipScope terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from normclipscope import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["steps"][0]["groups"][0]["post"] = 2.5
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "steps": 1,
  "group_mismatches": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
normclipscope examples/clean.json --json > report.json
```

## Input and output

max_norm>0, epsilon>=0, tolerance>=0; steps with unique id and groups of unique name, pre and post nonnegative finite norms of the selected type (L2 by default).

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `max_norm` | `2.5` | `2.5` |
| `epsilon` | `0` | `0` |
| `steps` | array (1) | array (1) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `steps` | `1` | `1` |
| `group_mismatches` | `0` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
normclipscope [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Telemetry only. Groups must be disjoint and collectively exhaustive, measured around the same clip operation after unscaling. Norm checks cannot detect arbitrary directional changes.

## Related API

[PyTorch optimizer utilities](https://docs.pytorch.org/docs/stable/optim.html). This package is a telemetry verifier rather than an operation that mutates gradients.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
