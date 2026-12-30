<div align="center">

<img src="assets/banner.zh-CN.svg" alt="NormClipScope · 两组梯度，一个缩放系数" width="100%">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/NormClipScope/actions/workflows/ci.yml)

</div>

**从梯度日志核查各参数组是否按全局范数同步裁剪，定位只符合分组裁剪的训练步。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

## 一分钟试跑

L1 上限为 4 时，两个参数组的范数 6 和 2 应按统一比例缩放到 3 和 1。若日志写着 4 和 2，结果更符合逐组裁剪。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python normclipscope.py examples/independent.json --json
```

[输入](examples/independent.json) → [完整报告](examples/independent.report.json)，`REVIEW`，退出码 `1`。

<details>
<summary>查看 JSON 示例</summary>

输入

```json
{"max_norm":4,"norm_type":1,"epsilon":0,"steps":[{"id":"s8","groups":[{"name":"backbone","pre":6,"post":4},{"name":"head","pre":2,"post":2}]}]}
```

报告中的 `summary`

```json
{"steps":1,"group_mismatches":2,"norm_type":1,"independent_only_steps":1}
```

</details>

<img src="assets/concept.zh-CN.svg" alt="s8 的 L1 范数从 8 降至 6，全局缩放系数 0.5 对应的应是 4。" width="100%">

> 先检查裁剪调用在优化器循环中的位置。日志符合分别限幅的结果，合并后仍然超过 4。

## 如何选择日志中的范数

将 `norm_type` 设为整数 `1`、整数 `2` 或字符串 `"inf"`，分别对各组范数求和、求平方和的平方根或取最大值。`pre` 与 `post` 都应使用同一种范数。全局系数为 `min(1, max_norm / (norm + epsilon))`，分母为零时取 1。各组绝对误差不超过 `tolerance × max(1, expected)` 即通过。`epsilon` 和 `tolerance` 默认均为 `1e-6`。

显式指定范数后，若某一步在全局判定中至少一组失败，但逐组判定全部通过，其编号会进入 `details.independent_only_ids`。本例为 `s8`。仅凭范数无法确认优化器实现或还原梯度方向。省略该字段时沿用原有 L2 报告。

## 为什么用 NormClipScope

- 各层独立裁剪。
- 某一组没有使用全局系数。
- 记录的范数来自另一步。

## 工作原理

由互不重叠的参数组范数合成全局范数（默认 L2），计入 `epsilon` 后求统一缩放系数，逐组核对裁剪结果。最终总范数看似合理时，仍可能存在逐组裁剪。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python normclipscope.py examples/clean.json
python -m pip install .
normclipscope examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
normclipscope examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="NormClipScope 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "steps": 1,
  "group_mismatches": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
normclipscope examples/clean.json --json > report.json
```

## 输入与输出

`max_norm` 为正数，`epsilon` 与 `tolerance` 非负。`steps` 的 `id` 必须唯一，每一步的 `groups` 至少包含一组且 `name` 互不重复。`pre` 和 `post` 都是非负有限数，须与所选范数类型一致。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `max_norm` | `2.5` | `2.5` |
| `epsilon` | `0` | `0` |
| `steps` | 数组 (1) | 数组 (1) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `steps` | `1` | `1` |
| `group_mismatches` | `0` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
normclipscope [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

需在解除缩放后，于同一次裁剪前后记录所有互不重叠的参数组。检查仅依赖范数日志，无法恢复梯度方向。

## 相关接口

[PyTorch 优化器工具](https://docs.pytorch.org/docs/stable/optim.html)提供训练时使用的相关接口。NormClipScope 读取裁剪前后的范数日志进行核对，不修改梯度。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
