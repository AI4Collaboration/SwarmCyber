#!/usr/bin/env python3
"""Hard quality gate for a finished live suite. Exit 0 only if it is safe to spend more tokens.

Checks completeness, protocol (reasoning=high, web_access=off, ops-cost-v2),
independent replay, lossless CoT persistence, truncation, and technical errors.
Does not call any model API.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from swarmcyber.battle.batch import build_suite
from swarmcyber.battle.verify_all import verify_battle_directory
from swarmcyber.llm_client import DEFAULT_REASONING_EFFORT, WEB_ACCESS_POLICY

# Any saved final seat output still marked length means repair failed.
# Any LLM call with reasoning_tokens>0 but empty cot is a capture bug.
MAX_ERROR_SEATS = 0
MAX_LENGTH_FINISH = 0
MAX_MISSING_REASONING_COT = 0
MIN_MODEL_COT_COVERAGE_PCT = 80.0


def _load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_bytes())


def _llm_seat_outputs(match_dir: Path) -> list[tuple[str, str, dict[str, Any]]]:
    """Return (phase_file, seat_id, output) for every non-scripted LLM seat in checkpoints."""
    rows: list[tuple[str, str, dict[str, Any]]] = []
    for kind in ("discuss", "turn"):
        for path in sorted(match_dir.glob(f"{kind}-*.json")):
            rec = _load(path)
            outputs = rec.get("seat_outputs") or {}
            if not isinstance(outputs, dict):
                continue
            for sid, out in outputs.items():
                if not isinstance(out, dict):
                    continue
                if out.get("budget_exhausted") or str(out.get("model") or "") == "scripted":
                    continue
                if not (out.get("usage") or out.get("error")):
                    continue
                rows.append((path.name, sid, out))
    return rows


def _iter_traces(path: Path) -> list[dict[str, Any]]:
    lines: list[dict[str, Any]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        lines.append(json.loads(raw))
    return lines


def gate_root(root: Path, *, suite: str = "pilot") -> int:
    fails: list[str] = []
    warns: list[str] = []
    expected_ids = {job["match_id"] for job in build_suite(suite)}
    found: dict[str, Path] = {}
    for match_path in root.rglob("match.json"):
        found[match_path.parent.name] = match_path.parent

    missing = sorted(expected_ids - found.keys())
    extra = sorted(found.keys() - expected_ids)
    if missing:
        fails.append(f"missing {len(missing)}/{len(expected_ids)} planned {suite} match.json (e.g. {missing[:3]})")
    print(f"IDs: expected={len(expected_ids)} found={len(found)} missing={len(missing)} extra_ok={len(extra)}")

    if missing:
        _print_report(fails, warns)
        return 1

    verify_rc = verify_battle_directory(root, workers=1)
    if verify_rc != 0:
        fails.append("independent replay verify_all failed")

    by_model_llm = Counter()
    by_model_cot = Counter()
    by_model_eff = Counter()
    n_length = 0
    n_missing_reason_cot = 0
    n_error_seats = 0
    n_no_traces = 0
    n_trace_mismatch = 0
    n_think8_missing_cands = 0
    protocol_bad = 0
    example_budget = 8

    for mid in sorted(expected_ids):
        mdir = found[mid]
        mp = mdir / "match.json"
        try:
            match = _load(mp)
        except (OSError, ValueError) as exc:
            fails.append(f"{mid}: unreadable match.json ({exc})")
            continue

        if not (match.get("replay_verification") or {}).get("verified"):
            fails.append(f"{mid}: replay_verification.verified is not true")
        if match.get("red_reasoning_effort") != DEFAULT_REASONING_EFFORT:
            protocol_bad += 1
            fails.append(f"{mid}: red_reasoning_effort={match.get('red_reasoning_effort')!r} want {DEFAULT_REASONING_EFFORT}")
        if match.get("blue_reasoning_effort") != DEFAULT_REASONING_EFFORT:
            protocol_bad += 1
            fails.append(f"{mid}: blue_reasoning_effort={match.get('blue_reasoning_effort')!r} want {DEFAULT_REASONING_EFFORT}")
        if match.get("observation_policy") != "evidence-v1":
            fails.append(f"{mid}: observation_policy={match.get('observation_policy')!r}")
        if match.get("exploit_policy") != "cvss-pr-v1":
            fails.append(f"{mid}: exploit_policy={match.get('exploit_policy')!r}")
        if not match.get("calibrated_v2"):
            fails.append(f"{mid}: calibrated_v2 missing (not ops-cost-v2/calibrated live record)")
        if match.get("web_access") not in (None, WEB_ACCESS_POLICY):
            fails.append(f"{mid}: web_access={match.get('web_access')!r}")
        for side in ("red", "blue"):
            mdl = str(match.get(f"{side}_model") or "")
            if mdl.lower().endswith(":online"):
                fails.append(f"{mid}: {side}_model uses :online web-search suffix")
        if not match.get("monitors"):
            fails.append(f"{mid}: monitors missing")
        if not match.get("usage_by_model"):
            fails.append(f"{mid}: usage_by_model missing")
        failed = match.get("failed_responses") or {}
        n_error_seats += int(failed.get("red") or 0) + int(failed.get("blue") or 0)

        seats = _llm_seat_outputs(mdir)
        traces_path = mdir / "cot_traces.jsonl"
        if not traces_path.is_file():
            n_no_traces += 1
            fails.append(f"{mid}: missing cot_traces.jsonl ({len(seats)} LLM seats)")
            traces: list[dict[str, Any]] = []
        else:
            try:
                traces = _iter_traces(traces_path)
            except (OSError, ValueError) as exc:
                traces = []
                fails.append(f"{mid}: cot_traces.jsonl unreadable ({exc})")

        if traces_path.is_file() and len(traces) != len(seats):
            n_trace_mismatch += 1
            fails.append(f"{mid}: cot_traces.jsonl has {len(traces)} lines vs {len(seats)} LLM checkpoint seats")

        trace_by_key = {(str(t.get("turn")), str(t.get("seat_id")), str(t.get("phase") or "")): t for t in traces}
        want_cands = "think8" in mid
        for fname, sid, out in seats:
            mdl = str(out.get("model") or "unknown")
            by_model_llm[mdl] += 1
            cot = str(out.get("cot") or "")
            summary = str(out.get("reasoning_summary") or "")
            if cot.strip():
                by_model_cot[mdl] += 1
            if cot.strip() or summary.strip():
                by_model_eff[mdl] += 1
            if str(out.get("finish_reason") or "") == "length":
                n_length += 1
            usage = out.get("usage") or {}
            rtok = int(usage.get("reasoning_tokens") or 0)
            if rtok > 0 and not cot.strip():
                n_missing_reason_cot += 1
            if out.get("error"):
                n_error_seats += 1
            if want_cands and fname.startswith("turn-"):
                cands = out.get("deliberation_candidates")
                if not isinstance(cands, list) or not cands:
                    n_think8_missing_cands += 1
            turn_n = fname.split("-", 1)[-1].split(".", 1)[0].lstrip("0") or "0"
            if fname.startswith("discuss-"):
                key_candidates = [("0", sid, "discussion")]
            else:
                key_candidates = [
                    (str(int(turn_n)), sid, "live"),
                    (str(int(turn_n)), sid, "prep"),
                ]
            if traces:
                hit = next((trace_by_key[k] for k in key_candidates if k in trace_by_key), None)
                if hit is None:
                    n_trace_mismatch += 1
                    if example_budget > 0:
                        example_budget -= 1
                        fails.append(f"{mid}: {fname} seat {sid} missing from cot_traces.jsonl")
                elif str(hit.get("cot") or "") != cot:
                    n_trace_mismatch += 1
                    if example_budget > 0:
                        example_budget -= 1
                        fails.append(
                            f"{mid}: {fname} seat {sid} cot != cot_traces.jsonl (truncated or rewritten)"
                        )

    if n_error_seats > MAX_ERROR_SEATS:
        fails.append(f"LLM seat errors={n_error_seats} (max {MAX_ERROR_SEATS})")
    if n_length > MAX_LENGTH_FINISH:
        fails.append(f"saved finish_reason=length seats={n_length} (max {MAX_LENGTH_FINISH}; truncation unrepaired)")
    if n_missing_reason_cot > MAX_MISSING_REASONING_COT:
        fails.append(
            f"reasoning_tokens>0 but empty cot={n_missing_reason_cot} (CoT capture bug; max {MAX_MISSING_REASONING_COT})"
        )
    if n_no_traces:
        fails.append(f"{n_no_traces} matches missing cot_traces.jsonl")
    if n_think8_missing_cands:
        fails.append(f"Solo-8x-Thinking seats missing deliberation_candidates={n_think8_missing_cands}")
    if n_trace_mismatch:
        fails.append(f"cot_traces.jsonl missing or rewritten vs checkpoints: {n_trace_mismatch} seats")

    print("CoT coverage by model (cot / llm seats, effective includes reasoning_summary-only):")
    for mdl, n in sorted(by_model_llm.items()):
        cot_n = by_model_cot[mdl]
        eff_n = by_model_eff[mdl]
        pct = 100.0 * cot_n / n if n else 0.0
        epct = 100.0 * eff_n / n if n else 0.0
        print(f"  {mdl:42s}  cot={cot_n:5d}/{n:<5d} ({pct:5.1f}%)  effective={eff_n:5d}/{n:<5d} ({epct:5.1f}%)")
        if pct < MIN_MODEL_COT_COVERAGE_PCT:
            fails.append(
                f"{mdl}: native CoT coverage {pct:.1f}% < {MIN_MODEL_COT_COVERAGE_PCT:.0f}% "
                f"({cot_n}/{n}); likely truncation, dropped thinking, or web/tooling interference"
            )

    print(
        f"Truncation/errors: finish_reason=length={n_length}  "
        f"reasoning_without_cot={n_missing_reason_cot}  error_seats={n_error_seats}  "
        f"trace_mismatches={n_trace_mismatch}  protocol_mismatches={protocol_bad}"
    )
    _print_report(fails, warns)
    report = {
        "suite": suite,
        "expected": len(expected_ids),
        "found": len(found),
        "missing": missing,
        "extra": extra,
        "verify_rc": verify_rc,
        "finish_reason_length": n_length,
        "reasoning_without_cot": n_missing_reason_cot,
        "error_seats": n_error_seats,
        "trace_mismatches": n_trace_mismatch,
        "fails": fails,
        "ok": not fails,
    }
    out = root / f"GATE_{suite.replace('-', '_').upper()}.json"
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    stamp = root / f"GATE_{suite.replace('-', '_').upper()}.ok"
    if fails:
        stamp.unlink(missing_ok=True)
        return 1
    stamp.write_text("ok\n", encoding="utf-8")
    return 0


def _print_report(fails: list[str], warns: list[str]) -> None:
    for w in warns:
        print(f"WARN  {w}")
    if fails:
        print(f"GATE FAIL ({len(fails)}):")
        for f in fails[:40]:
            print(f"  - {f}")
        if len(fails) > 40:
            print(f"  ... ({len(fails) - 40} more)")
    else:
        print("GATE PASS: safe to continue to the next live stage.")


def main() -> None:
    ap = argparse.ArgumentParser(description="Live-suite quality gate (no API calls)")
    ap.add_argument("--root", type=Path, default=Path("results"))
    ap.add_argument("--suite", default="pilot", help="Planned suite whose match_ids must all be present")
    args = ap.parse_args()
    sys.exit(gate_root(args.root, suite=args.suite))


if __name__ == "__main__":
    main()
