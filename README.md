# NormClipScope

**Verify recorded global norm clipping with group-level witnesses.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Compute global L2 norm from disjoint parameter-group norms and verify the expected uniform norm reduction, including epsilon. Detect per-group clipping masked by a plausible final total norm.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
normclipscope examples/clean.json
normclipscope examples/flagged.json --json
```

Or run without installing: `python normclipscope.py examples/clean.json`.

## Input contract

max_norm>0, epsilon>=0, tolerance>=0; steps with unique id and groups of unique name, pre and post nonnegative finite L2 norms. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from normclipscope import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
steps: 1
group_mismatches: 0
exit: 0
```
### Flagged fixture

```text
steps: 1
group_mismatches: 2
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Telemetry only. Groups must be disjoint and collectively exhaustive, measured around the same clip operation after unscaling. Norm checks cannot detect arbitrary directional changes.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.

## Related API

[PyTorch optimizer utilities](https://docs.pytorch.org/docs/stable/optim.html). This package is a telemetry verifier rather than an operation that mutates gradients.
