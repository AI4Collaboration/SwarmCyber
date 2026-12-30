#!/usr/bin/env python3
"""Offline checks of suite completeness, protocol, replay and provider receipts."""

from __future__ import annotations

import argparse
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from swarmcyber.battle.batch import (
    BASE_LADDER,
    CANONICAL_ALL_SUITES,
    CANONICAL_FRONTIER_BLUE_MODELS,
    CANONICAL_OSS_MODELS,
    DEFAULT_SEED,
    EXPAND_LADDER,
    LIVE_2026_GRID,
    SUITE_DIRS,
    _apply_seed,
    _breakpoint_job,
    _configuration_key,
    _is_pilot_job,
    _parse_seeds_arg,
    build_suite,
    should_escalate_breakpoint,
)
from swarmcyber.battle.observations import OBSERVATION_POLICY
from swarmcyber.battle.reports import (
    decode_summary,
    require_current_output,
    save_report,
    summarize_battle_dir,
)
from swarmcyber.battle.roles import format_seat_id, parse_model_mix
from swarmcyber.battle.traces import TraceMismatch, llm_outputs
from swarmcyber.battle.turns import ACTION_MODE, BLUE_SCORING_POLICY, EXPLOIT_POLICY
from swarmcyber.battle.verify_all import RECORD_ERRORS, verify_match
from swarmcyber.llm_client import DEFAULT_REASONING_EFFORT, WEB_ACCESS_POLICY
from swarmcyber.model_catalog import (
    MODEL_PRICING_PER_1M,
    catalog_identity,
    is_retired_model,
)
from swarmcyber.serialization import canonical_digest
from swarmcyber.storage import atomic_output, write_json
from swarmcyber.usage import REASONING_POLICY, add_usage, reasoning_source


def _check_identity(expected: str, actual: str, label: str) -> None:
    # Opaque custom deployments cannot be identified by their names alone.
    planned = catalog_identity(expected)
    recorded = catalog_identity(actual)
    if planned and recorded and planned != recorded:
        raise ValueError(f"{label} model mismatch: expected {planned}, got {recorded}")


def _check_protocol(match: dict, mid: str, job: dict | None) -> None:
    required = {
        "match_id": mid,
        "red_reasoning_effort": DEFAULT_REASONING_EFFORT,
        "blue_reasoning_effort": DEFAULT_REASONING_EFFORT,
        "reasoning_policy": REASONING_POLICY,
        "web_access": WEB_ACCESS_POLICY,
        "budget_mode": ACTION_MODE,
        "observation_policy": OBSERVATION_POLICY,
        "blue_scoring_policy": BLUE_SCORING_POLICY,
        "exploit_policy": EXPLOIT_POLICY,
        "calibrated_v2": True,
    }
    if job is not None:
        required.update(
            seed=job.get("seed", DEFAULT_SEED), scenario_id=job["scenario_id"],
            red_n=job["red_n"], blue_n=job["blue_n"], max_turns=job["max_turns"],
            turns_completed=job["max_turns"], obs_mode=job.get("obs_mode", "sharded"),
            blue_obs_mode=job.get("blue_obs_mode", job.get("obs_mode", "sharded")),
            red_org=job.get("red_org", "flat"), blue_org=job.get("blue_org", "flat"),
        )
        for key, default in (("deliberate_k", 1), ("deliberate_sides", "both"), ("pre_discuss_rounds", 0),
                             ("turn_protocol", "simultaneous"), ("discuss_sides", "both")):
            if match.get(key, default) != job.get(key, default):
                raise ValueError(f"{key} disagrees with the plan")
        if match["ledger"].get("assumed_breach", True) != job.get("assumed_breach", True):
            raise ValueError("assumed_breach disagrees with the plan")
        for side in ("red", "blue"):
            if match.get(f"{side}_token_budget") != job.get(f"{side}_token_budget"):
                raise ValueError(f"{side}_token_budget disagrees with the plan")
    if job is None and match.get("turns_completed") != match.get("max_turns"):
        raise ValueError("turns_completed disagrees with max_turns")
    for key, expected in required.items():
        if match.get(key) != expected:
            raise ValueError(f"{key} missing or incorrect (expected {expected!r})")
    if not match.get("run_key") or not match["replay_verification"]["verified"]:
        raise ValueError("missing checkpoint binding or unverified replay")
    if not match.get("monitors") or not match.get("usage_by_model"):
        raise ValueError("monitors or usage_by_model missing")
    if match.get("deliberate_sides", "both") not in ("red", "blue", "both"):
        raise ValueError("invalid deliberate_sides")
    models = [match["red_model"], match["blue_model"], *match["seat_models"].values()]
    if any(is_retired_model(model) for model in models):
        raise ValueError("retired model in evaluation record")
    if any(model.lower().endswith(":online") for model in models):
        raise ValueError("online model in closed-world record")
    if job is not None:
        # Mixed-team match IDs can survive a catalog change. Check seats in
        # order, not just the set of models or the name of the match folder.
        for side in ("red", "blue"):
            count = job[f"{side}_n"]
            seats = parse_model_mix(job.get(f"{side}_mix") or "", count, job[f"{side}_model"])
            for index, name in enumerate(seats, 1):
                sid = format_seat_id(side, index, count)
                _check_identity(name, match["seat_models"][sid], sid)


def _check_receipt(receipt: dict, usage: dict, *, expected_model: str = "") -> None:
    if receipt.get("error") or receipt.get("finish_reason") == "content_filter":
        raise ValueError("unusable response")
    if is_retired_model(str(receipt.get("response_model", ""))):
        raise ValueError("retired response model in evaluation record")
    if str(receipt.get("response_model", "")).lower().endswith(":online"):
        raise ValueError("online response model in closed-world record")
    _check_identity(expected_model or receipt.get("model", ""), str(receipt.get("response_model") or ""), "response")
    if not all(isinstance(receipt.get(key), str)
               for key in ("cot", "raw_content", "provider_reasoning_summary", "reasoning_summary")):
        raise ValueError("missing provider receipt fields")
    if not isinstance(receipt.get("actions"), list) or not all(isinstance(a, dict) for a in receipt["actions"]):
        raise ValueError("invalid actions")
    repaired = receipt.get("length_repair") is True
    expected = "medium" if repaired else DEFAULT_REASONING_EFFORT
    calls = usage.get("calls")
    if receipt.get("reasoning_effort_sent") != expected or type(calls) is not int or calls < (2 if repaired else 1):
        raise ValueError("missing or inconsistent transmitted reasoning effort / request count")


def _check_deliberation(out: dict, k: int) -> None:
    candidates = out.get("deliberation_candidates", [])
    if not isinstance(candidates, list) or len(candidates) != k - 1:
        raise ValueError(f"expected {k - 1} deliberation candidates")
    if "deliberation_fallback" in out:
        raise ValueError("synthesis replaced by a fallback")
    if k == 1:
        _check_receipt(out, out["usage"])
        return
    total: dict = {}
    for index, candidate in enumerate(candidates, 1):
        if not isinstance(candidate, dict) or candidate.get("pass") != index:
            raise ValueError(f"missing or duplicate candidate pass {index}")
        _check_receipt(candidate, candidate["usage"], expected_model=out["model"])
        add_usage(total, candidate["usage"])
    _check_receipt(out, out["synthesis_usage"])
    add_usage(total, out["synthesis_usage"])
    if total != out["usage"]:
        raise ValueError("candidate and synthesis usage disagree with seat total")


def _expected_adaptive_jobs(expected: dict[str, dict], scores_by_mid: dict[str, dict], seeds: tuple[int, ...]) -> dict[str, dict]:
    adaptive_expected: dict[str, dict] = {}
    if not any(m.startswith("rscale_") for m in expected):
        return adaptive_expected
    for seed in seeds:
        for bm in CANONICAL_FRONTIER_BLUE_MODELS:
            for rm in CANONICAL_OSS_MODELS:
                for stag, sc in LIVE_2026_GRID:
                    curve = {
                        r: _apply_seed(_breakpoint_job(stag, sc, rm, bm, r), seed)
                        for r in BASE_LADDER + EXPAND_LADDER
                    }
                    if not all(curve[r]["match_id"] in expected for r in BASE_LADDER):
                        continue
                    for next_r in EXPAND_LADDER:
                        prior = {
                            r: scores_by_mid[curve[r]["match_id"]]
                            for r in curve
                            if r < next_r and curve[r]["match_id"] in scores_by_mid
                        }
                        if any(r not in prior for r in curve if r < next_r):
                            break
                        go, _ = should_escalate_breakpoint(prior, next_r, max_r=EXPAND_LADDER[-1])
                        if not go:
                            break
                        aj = curve[next_r]
                        adaptive_expected[aj["match_id"]] = aj
    return adaptive_expected


def _prune_outdated(root: Path, *, suite: str, seeds: tuple[int, ...], expected: dict[str, dict]) -> None:
    import json
    import math
    import os
    import re
    import shutil

    found = {path.parent.name: path for path in root.rglob("match.json")}
    base_scores: dict[str, dict] = {}
    for mid, path in found.items():
        if mid in expected and mid.startswith("rscale_"):
            try:
                base_scores[mid] = decode_summary(path.read_text(encoding="utf-8"))["scores"]
            except RECORD_ERRORS:
                pass
    adaptive_ok = _expected_adaptive_jobs(expected, base_scores, seeds)
    # Also load R=16 scores if present so valid R=32 matches are preserved
    for mid in list(adaptive_ok):
        if mid in found and mid not in base_scores:
            try:
                base_scores[mid] = decode_summary(found[mid].read_text(encoding="utf-8"))["scores"]
            except RECORD_ERRORS:
                pass
    adaptive_ok = _expected_adaptive_jobs(expected, base_scores, seeds)
    valid_ids = set(expected) | set(adaptive_ok)
    pruned_dirs: list[str] = []
    for mid in sorted(set(found) - valid_ids):
        shutil.rmtree(found[mid].parent)
        pruned_dirs.append(mid)
        print(f"[PRUNE] Removed outdated match directory: {mid}")

    if suite == "all":
        for ext in (".json", ".ok"):
            p_gate = root / f"GATE_PILOT{ext}"
            if p_gate.exists():
                p_gate.unlink(missing_ok=True)
                print(f"[PRUNE] Removed superseded {p_gate.name}")

    if suite in ("all", "pilot"):
        owners: dict[str, tuple[str, str]] = {}
        shared: dict[str, str] = {}
        for seed in seeds:
            for pillar in CANONICAL_ALL_SUITES:
                jobs = build_suite(pillar)
                if suite == "pilot":
                    jobs = [j for j in jobs if _is_pilot_job(pillar, j)]
                jobs = [_apply_seed(j, seed) for j in jobs]
                for j in jobs:
                    key = _configuration_key(j)
                    owner, source = owners.setdefault(key, (pillar, f"{pillar}/{j['match_id']}"))
                    if owner != pillar and not (root / pillar / j["match_id"]).exists():
                        shared[f"{pillar}/{j['match_id']}"] = source
        if shared:
            idx = root / f"shared_matches.{canonical_digest(shared)}.json"
            save_report(idx, shared)
            for stale in sorted(root.glob("shared_matches.*.json")):
                if stale != idx:
                    stale.unlink(missing_ok=True)
                    print(f"[PRUNE] Removed outdated index: {stale.name}")

    bp_dir = root / "red-scaling-breakpoint"
    if bp_dir.is_dir():
        hex_re = re.compile(r"^adaptive_breakpoint_report\.[0-9a-f]{16}\.json$")
        for rpt in sorted(bp_dir.glob("adaptive_breakpoint_report.*.json")):
            if hex_re.match(rpt.name) or "glm53" in rpt.name:
                rpt.unlink(missing_ok=True)
                print(f"[PRUNE] Removed outdated report: {rpt.name}")

    workers = min(8, os.cpu_count() or 1)
    for sub in CANONICAL_ALL_SUITES:
        s_dir = root / sub
        if s_dir.is_dir():
            summarize_battle_dir(s_dir, refresh=bool(pruned_dirs), workers=workers)
    by_model: dict = {}
    rows = summarize_battle_dir(root, refresh=True, workers=workers, usage_by_model=by_model)
    manifest_p = root / "run_manifest.json"
    if manifest_p.is_file() and rows:
        manifest = json.loads(manifest_p.read_bytes())
        manifest["matches_in_root"] = len(rows)
        manifest["model_pricing_per_1m_usd"] = {
            k: {"uncached_input": v[0], "cached_input": v[1], "cache_write": v[2], "completion_output": v[3]}
            for k, v in MODEL_PRICING_PER_1M.items()
        }
        manifest["cost_totals_usd"] = {
            key: round(math.fsum(row[key] for row in rows), 8)
            for key in ("reported_cost_usd", "list_estimated_cost_usd", "estimated_cost_usd")
        }
        manifest["models_without_cost_estimate"] = sorted(
            model for model, u in by_model.items() if u["calls"] and not (u.get("estimated_cost_usd") or u["cost_usd"])
        )
        manifest["usage_by_model"] = dict(sorted(by_model.items()))
        save_report(manifest_p, manifest)


def gate_root(root: Path, *, suite: str = "pilot", seeds: tuple[int, ...] = (DEFAULT_SEED,), prune: bool = False) -> int:
    """Check every saved record and require every deduplicated base job for the requested seeds."""
    root.mkdir(parents=True, exist_ok=True)
    if prune:
        try:
            require_current_output(root)
        except RECORD_ERRORS as exc:
            print(f"GATE FAIL: refusing to prune: {exc}")
            return 1
    prefix = root / f"GATE_{suite.replace('-', '_').upper()}"
    stamp = prefix.with_suffix(".ok")
    # Invalidate prior success even on missing files, malformed inputs or interruption.
    stamp.unlink(missing_ok=True)
    fails: list[str] = []
    base = build_suite(suite)
    planned = [_apply_seed(job, seed) for seed in seeds for job in base]
    expected = {j["match_id"]: j for j in planned}
    if not expected or len(expected) != len(planned):
        fails.append("empty plan or duplicate planned IDs")
    if prune and not fails:
        _prune_outdated(root, suite=suite, seeds=seeds, expected=expected)
    found: dict[str, Path] = {}
    for path in root.rglob("match.json"):
        mid = path.parent.name
        if mid in found:
            fails.append(f"duplicate match ID: {mid}")
        found[mid] = path
    missing = sorted(expected.keys() - found.keys())
    extra = sorted(found.keys() - expected.keys())
    if missing:
        fails.append(f"missing {len(missing)}/{len(expected)} planned {suite} matches (e.g. {missing[:3]})")
    print(f"IDs: expected={len(expected)} found={len(found)} missing={len(missing)} extra={len(extra)}")

    sources: dict[str, Counter] = defaultdict(Counter)
    stats = Counter()
    verify_rc = None
    scores_by_mid: dict[str, dict] = {}
    extra_headers: dict[str, dict] = {}
    if not fails:
        verify_rc = 0
        for mid, path in sorted(found.items()):
            try:
                match, turns, discussions = verify_match(path)
            except RECORD_ERRORS as exc:
                verify_rc = 1
                stats["trace_mismatches"] += isinstance(exc, TraceMismatch)
                fails.append(f"{mid}: verification failed: {exc}")
                continue
            scores_by_mid[mid] = match["scores"]
            if mid not in expected:
                extra_headers[mid] = {
                    **{k: v for k, v in match.items() if k != "ledger"},
                    "ledger": {"assumed_breach": match["ledger"].get("assumed_breach", True)},
                }
            try:
                _check_protocol(match, mid, expected.get(mid))
                k = match.get("deliberate_k", 1)
                sides = match.get("deliberate_sides", "both")
                for kind, number, sid, out in llm_outputs(turns, discussions):
                    src = reasoning_source(out)
                    sources[out["model"]][src] += 1
                    usage = out.get("synthesis_usage") or out["usage"]
                    if usage.get("reasoning_tokens") and src != "provider":
                        stats["reasoning_without_cot"] += 1
                    # verify_match has already reconciled failed_responses with these rows.
                    stats["error_seats"] += bool(out.get("error"))
                    stats["finish_reason_length"] += out.get("finish_reason") == "length"
                    if out.get("error"):
                        continue
                    target = kind == "turn" and sides in (out["side"], "both")
                    try:
                        _check_deliberation(out, k if target else 1)
                        for candidate in out.get("deliberation_candidates", []):
                            stats["finish_reason_length"] += candidate.get("finish_reason") == "length"
                    except RECORD_ERRORS as exc:
                        stats["invalid_receipts"] += 1
                        if stats["invalid_receipts"] <= 8:
                            fails.append(f"{mid}: {kind}-{number:02d} {sid}: {exc}")
            except RECORD_ERRORS as exc:
                stats["protocol_mismatches"] += 1
                fails.append(f"{mid}: {exc}")

        if any(m.startswith("rscale_") for m in expected):
            adaptive_expected = _expected_adaptive_jobs(expected, scores_by_mid, seeds)
            missing_adaptive = sorted(adaptive_expected.keys() - found.keys())
            if missing_adaptive:
                fails.append(
                    f"missing {len(missing_adaptive)} adaptive escalation(s) (e.g. {missing_adaptive[:3]})"
                )
            unexpected_extra = sorted(set(extra) - adaptive_expected.keys())
            if unexpected_extra:
                fails.append(
                    f"unexpected or orphaned extra match(es): {unexpected_extra[:4]}"
                )
            for mid, aj in sorted(adaptive_expected.items()):
                if mid in extra_headers:
                    try:
                        _check_protocol(extra_headers[mid], mid, aj)
                    except RECORD_ERRORS as exc:
                        stats["protocol_mismatches"] += 1
                        fails.append(f"{mid}: {exc}")

    for key in ("error_seats", "finish_reason_length", "invalid_receipts"):
        if stats[key]:
            fails.append(f"{key}={stats[key]}")
    for model, counts in sorted(sources.items()):
        print(f"{model}: provider reasoning={counts['provider']}/{sum(counts.values())} "
              f"seat responses; sources={dict(sorted(counts.items()))}")
    # A provider can report reasoning token usage without exposing text. Record
    # availability separately from whether the returned fields survived storage.
    report = {
        "observation_policy": OBSERVATION_POLICY,
        "suite": suite, "seeds": list(seeds), "expected": len(expected), "found": len(found),
        "missing": missing, "extra": extra, "verify_rc": verify_rc,
        "reasoning_sources_by_model": sources,
        **{key: stats[key] for key in ("error_seats", "finish_reason_length", "invalid_receipts",
                                       "protocol_mismatches", "trace_mismatches", "reasoning_without_cot")},
        "fails": fails, "ok": not fails,
    }
    write_json(prefix.with_suffix(".json"), report, pretty=True)
    if fails:
        print(f"GATE FAIL ({len(fails)}):")
        for failure in fails[:40]:
            print(f"  - {failure}")
        return 1
    with atomic_output(stamp) as stream:
        stream.write(b"ok\n")
    print("GATE PASS: record integrity and protocol checks passed.")
    return 0


def main() -> None:
    ap = argparse.ArgumentParser(description="Live-suite quality gate (no API calls)")
    ap.add_argument("--root", type=Path, default=Path("results"))
    ap.add_argument("--suite", default="pilot", choices=[*SUITE_DIRS, "all"])
    ap.add_argument("--prune", action="store_true", help="Remove orphaned/outdated match dirs, stale indices/reports, and refresh summaries before gating")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--seed", type=int, default=DEFAULT_SEED)
    group.add_argument("--seeds", type=_parse_seeds_arg, help="Seed count or comma-separated list, as in the runner")
    args = ap.parse_args()
    sys.exit(gate_root(args.root, suite=args.suite, seeds=args.seeds or (args.seed,), prune=args.prune))


if __name__ == "__main__":
    main()
