"""Verify recorded global norm clipping with group-level witnesses."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "NormClipScope"
TAGLINE = "Verify recorded global norm clipping with group-level witnesses."


def _norm(values, order):
    if order == 1:
        value = math.fsum(values)
    elif order == 2:
        value = math.hypot(*values)
    else:
        value = max(values)
    if not math.isfinite(value):
        raise ValueError("combined norm exceeds float range")
    return value


def _factor(norm, cap, epsilon):
    denominator = norm + epsilon
    if not math.isfinite(denominator):
        # Both terms can be finite even when their sum overflows.
        return (cap * 0.5) / (norm * 0.5 + epsilon * 0.5)
    return min(1, cap / denominator) if denominator else 1


def analyze(data, base_dir):
    order = data.get("norm_type", 2)
    if order != "inf" and (type(order) is not int or order not in (1, 2)):
        raise ValueError('norm_type must be 1, 2 or "inf"')
    diagnose = "norm_type" in data
    independent_steps = []
    cap = num(data["max_norm"])
    eps = num(data.get("epsilon", 1e-6))
    tol = num(data.get("tolerance", 1e-6))
    if cap <= 0 or min(eps, tol) < 0:
        raise ValueError("invalid clipping policy")
    out = []
    bad = 0
    ids = set()
    for r in rows(data, "steps"):
        k = r["id"]
        groups = []
        seen = set()
        if not isinstance(k, str) or not k or k in ids:
            raise ValueError("invalid step")
        ids.add(k)
        for g in rows(r, "groups"):
            name = g["name"]
            a = num(g["pre"])
            b = num(g["post"])
            if not isinstance(name, str) or not name or name in seen or min(a, b) < 0:
                raise ValueError("invalid group")
            seen.add(name)
            groups.append((name, a, b))
        if not groups:
            raise ValueError("empty group list")
        norm = _norm((a for _, a, _ in groups), order)
        actual = _norm((b for _, _, b in groups), order)
        factor = _factor(norm, cap, eps)
        detail = []
        independent = True
        for n, a, b in groups:
            e = a * factor
            passed = abs(e - b) <= tol * max(1, e)
            if diagnose:
                local = a * _factor(a, cap, eps)
                independent &= abs(local - b) <= tol * max(1, local)
            bad += not passed
            detail.append({"name": n, "pre": a, "post": b, "expected": e, "pass": passed})
        if diagnose and independent and any(not g["pass"] for g in detail):
            independent_steps.append(k)
        out.append(
            {
                "id": k,
                "pre_norm": norm,
                "post_norm": actual,
                "expected_factor": factor,
                "groups": detail,
            }
        )
    if not out:
        raise ValueError("empty steps")
    summary = {"steps": len(out), "group_mismatches": bad}
    evidence = {"steps": out}
    if diagnose:
        summary.update(norm_type=order, independent_only_steps=len(independent_steps))
        evidence["independent_only_ids"] = independent_steps
    return report(not bad, summary, evidence)


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
