<div align="center">

<img src="assets/banner.svg" alt="NormClipScope · Verify recorded global norm clipping with group-level witnesses." width="100%">

**Verify recorded global norm clipping with group-level witnesses.**

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/NormClipScope/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

## Why NormClipScope?

- Each layer clips independently.
- One group misses the global scale.
- A logged norm comes from the wrong step.

<img src="assets/concept.svg" alt="Compare clean and flagged examples · group_mismatches" width="100%">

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

<img src="assets/demo.svg" alt="NormClipScope terminal output for both fixtures, exit codes 0 and 1" width="100%">

## How it works

Compute global L2 norm from disjoint parameter-group norms and verify the expected uniform norm reduction, including epsilon. Detect per-group clipping masked by a plausible final total norm.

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

max_norm>0, epsilon>=0, tolerance>=0; steps with unique id and groups of unique name, pre and post nonnegative finite L2 norms.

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
