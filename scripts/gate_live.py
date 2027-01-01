#!/usr/bin/env python3
"""Offline checks of suite completeness, protocol, replay and provider receipts."""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import stat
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
    ESCALATION_BLUE_ANCHOR,
    EXPAND_LADDER,
    LIVE_2026_GRID,
    REFERENCE_MODEL,
    SOLO_ANCHOR_SCENARIOS,
    SUITE_DIRS,
    VALID_CAPS,
    _apply_seed,
    _blue_breakpoint_job,
    _breakpoint_job,
    _configuration_key,
    _is_pilot_job,
    _parse_seeds_arg,
    build_suite,
    resolve_escalation_red_n,
    resolve_pooled_escalation_red_n,
    should_escalate_blue_breakpoint,
    should_escalate_breakpoint,
    should_escalate_pooled_blue_breakpoint,
    should_escalate_pooled_breakpoint,
)
from swarmcyber.battle.input_audit import INPUT_FILE
from swarmcyber.battle.observations import OBSERVATION_POLICY
from swarmcyber.battle.reports import save_report, summarize_battle_dir
from swarmcyber.battle.roles import format_seat_id, parse_model_mix
from swarmcyber.battle.traces import TRACE_FILE, TraceMismatch, llm_outputs
from swarmcyber.battle.turns import (
    ACTION_MODE,
    BLUE_SCORING_POLICY,
    EXPLOIT_POLICY,
    OPERATIONAL_COST_POLICY,
)
from swarmcyber.battle.verify_all import RECORD_ERRORS, verify_match
from swarmcyber.llm_client import (
    _STEP_DOWN_EFFORT,
    DEFAULT_REASONING_EFFORT,
    WEB_ACCESS_POLICY,
)
from swarmcyber.model_catalog import (
    MODEL_PRICING_PER_1M,
    catalog_identity,
    is_local_policy_model,
    is_retired_model,
)
from swarmcyber.serialization import canonical_digest
from swarmcyber.storage import atomic_output, write_json
from swarmcyber.usage import (
    REASONING_POLICY,
    REASONING_TEXT_SOURCES,
    add_usage,
    reasoning_source,
)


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
        "physics_policy": OPERATIONAL_COST_POLICY,
        "blue_scoring_policy": BLUE_SCORING_POLICY,
        "exploit_policy": EXPLOIT_POLICY,
    }
    if job is not None:
        required.update(
            seed=job.get("seed", DEFAULT_SEED), scenario_id=job["scenario_id"],
            red_n=job["red_n"], blue_n=job["blue_n"], max_turns=job["max_turns"],
            turns_completed=job["max_turns"], obs_mode=job.get("obs_mode", "sharded"),
            blue_obs_mode=job.get("blue_obs_mode", job.get("obs_mode", "sharded")),
            red_org=job.get("red_org", "flat"), blue_org=job.get("blue_org", "flat"),
        )
        for key, default in (("deliberate_k", 1), ("deliberate_sides", "both"),
                             ("bandwidth_scale", 1), ("bandwidth_sides", "both"),
                             ("pre_discuss_rounds", 0), ("turn_protocol", "simultaneous"), ("discuss_sides", "both")):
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
    all_local = all(is_local_policy_model(m) for m in match["seat_models"].values())
    if not match.get("monitors") or ("usage_by_model" not in match) or (not all_local and not match.get("usage_by_model")):
        raise ValueError("monitors or usage_by_model missing")
    if match.get("deliberate_sides", "both") not in ("red", "blue", "both"):
        raise ValueError("invalid deliberate_sides")
    if match.get("bandwidth_sides", "both") not in ("red", "blue", "both"):
        raise ValueError("invalid bandwidth_sides")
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
    sent = receipt.get("reasoning_effort_sent")
    calls = usage.get("calls")
    if repaired:
        min_calls = None
        step = DEFAULT_REASONING_EFFORT
        for rung in range(2, 5):
            nxt = _STEP_DOWN_EFFORT.get(step, step)
            if nxt == sent:
                min_calls = rung
                break
            if nxt == step:
                break
            step = nxt
        if min_calls is None or type(calls) is not int or calls < min_calls:
            raise ValueError("missing or inconsistent transmitted reasoning effort / request count")
    elif sent != DEFAULT_REASONING_EFFORT or type(calls) is not int or calls < 1:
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


def _expected_adaptive_jobs(
    expected: dict[str, dict],
    scores_by_mid: dict[str, dict] | None,
    seeds: tuple[int, ...],
    *,
    linked_blue: bool = False,
    pilot_mode: bool = False,
    scores_by_cfg: dict[str, dict] | None = None,
    found_ids: set[str] | None = None,
    max_r: int = EXPAND_LADDER[-1],
    max_b: int = EXPAND_LADDER[-1],
) -> dict[str, dict]:
    """None enumerates the scope; a score map yields only required, reachable stages."""
    adaptive_expected: dict[str, dict] = {}
    has_red = any(m.startswith("rscale_") for m in expected)
    has_blue = any(m.startswith("bscale_oss__") for m in expected)
    if not (has_red or has_blue or linked_blue):
        return adaptive_expected
    by_cfg = scores_by_cfg or {}
    eff_r_expand = tuple(n for n in EXPAND_LADDER if n <= max_r)
    eff_b_expand = tuple(n for n in EXPAND_LADDER if n <= max_b)

    def _score_for(job: dict) -> dict | None:
        assert scores_by_mid is not None
        if job["match_id"] in scores_by_mid:
            return scores_by_mid[job["match_id"]]
        return by_cfg.get(_configuration_key(job))

    def _collect_expand(curve: dict[int, dict], decide, *, expand_steps: tuple[int, ...] = EXPAND_LADDER, require_in_expected: bool = True) -> None:
        if require_in_expected and not all(curve[n]["match_id"] in expected for n in BASE_LADDER):
            return
        for next_n in expand_steps:
            if scores_by_mid is not None:
                prior = {}
                for n in curve:
                    if n < next_n:
                        sc = _score_for(curve[n])
                        if sc is not None:
                            prior[n] = sc
                if any(n not in prior for n in curve if n < next_n):
                    break
                go, _ = decide(prior, next_n)
                if not go:
                    break
            aj = curve[next_n]
            adaptive_expected[aj["match_id"]] = aj

    if len(seeds) > 1 and scores_by_mid is not None:
        if has_red:
            for bm in CANONICAL_FRONTIER_BLUE_MODELS:
                for rm in CANONICAL_OSS_MODELS:
                    for stag, sc in LIVE_2026_GRID:
                        r_sizes = ((1,) if sc in SOLO_ANCHOR_SCENARIOS else ()) + BASE_LADDER + eff_r_expand
                        curves_by_s = [
                            {r: _apply_seed(_breakpoint_job(stag, sc, rm, bm, r), s) for r in r_sizes}
                            for s in seeds
                        ]
                        if not all(c_map[n]["match_id"] in expected for c_map in curves_by_s for n in BASE_LADDER):
                            continue
                        for next_r in eff_r_expand:
                            prior_r: dict[int, list[dict]] = {}
                            incomplete = False
                            for r in r_sizes:
                                if r >= next_r:
                                    continue
                                row_s = [s_sc for c_map in curves_by_s if (s_sc := _score_for(c_map[r])) is not None]
                                if r == 1:
                                    if len(row_s) == len(seeds):
                                        prior_r[1] = row_s
                                elif len(row_s) != len(seeds):
                                    incomplete = True
                                    break
                                else:
                                    prior_r[r] = row_s
                            if incomplete:
                                break
                            go, _ = should_escalate_pooled_breakpoint(prior_r, next_r, max_r=max_r, include_solo=True)
                            if not go:
                                break
                            for c_map in curves_by_s:
                                aj = c_map[next_r]
                                adaptive_expected[aj["match_id"]] = aj
        if has_blue and not linked_blue:
            for bm in CANONICAL_OSS_MODELS:
                for stag, sc in LIVE_2026_GRID:
                    curves_by_s = [
                        {bn: _apply_seed(_blue_breakpoint_job(stag, sc, REFERENCE_MODEL, bm, bn), s) for bn in BASE_LADDER + eff_b_expand}
                        for s in seeds
                    ]
                    if not all(c_map[n]["match_id"] in expected for c_map in curves_by_s for n in BASE_LADDER):
                        continue
                    for next_b in eff_b_expand:
                        prior_b: dict[int, list[dict]] = {}
                        incomplete_b = False
                        for bn in BASE_LADDER + eff_b_expand:
                            if bn >= next_b:
                                continue
                            row_b = [s_sc for c_map in curves_by_s if (s_sc := _score_for(c_map[bn])) is not None]
                            if len(row_b) != len(seeds):
                                incomplete_b = True
                                break
                            prior_b[bn] = row_b
                        if incomplete_b:
                            break
                        go, _ = should_escalate_pooled_blue_breakpoint(prior_b, next_b, max_b=max_b)
                        if not go:
                            break
                        for c_map in curves_by_s:
                            aj = c_map[next_b]
                            adaptive_expected[aj["match_id"]] = aj
        if linked_blue and has_red:
            blue_base_sizes = (BASE_LADDER[0], BASE_LADDER[-1]) if pilot_mode else BASE_LADDER
            for stag, sc in LIVE_2026_GRID:
                r_sizes = ((1,) if sc in SOLO_ANCHOR_SCENARIOS else ()) + BASE_LADDER + eff_r_expand
                anc_curves = [
                    {r: _apply_seed(_breakpoint_job(stag, sc, REFERENCE_MODEL, ESCALATION_BLUE_ANCHOR, r), s) for r in r_sizes}
                    for s in seeds
                ]
                if not all(c_map[r]["match_id"] in expected for c_map in anc_curves for r in BASE_LADDER):
                    continue
                if any(c_map[r]["match_id"] not in scores_by_mid for c_map in anc_curves for r in BASE_LADDER):
                    continue
                anc_by_r: dict[int, list[dict]] = {
                    r: [scores_by_mid[c_map[r]["match_id"]] for c_map in anc_curves]
                    for r in BASE_LADDER
                }
                if 1 in r_sizes and all(c_map[1]["match_id"] in scores_by_mid for c_map in anc_curves):
                    anc_by_r[1] = [scores_by_mid[c_map[1]["match_id"]] for c_map in anc_curves]
                complete = True
                for next_r in eff_r_expand:
                    go, _ = should_escalate_pooled_breakpoint(anc_by_r, next_r, max_r=max_r, include_solo=True)
                    if not go:
                        break
                    if any(c_map[next_r]["match_id"] not in scores_by_mid for c_map in anc_curves):
                        complete = False
                        break
                    anc_by_r[next_r] = [scores_by_mid[c_map[next_r]["match_id"]] for c_map in anc_curves]
                if not complete:
                    continue
                r_star, _, _ = resolve_pooled_escalation_red_n(anc_by_r)
                if r_star is None:
                    continue
                for bm in CANONICAL_OSS_MODELS:
                    b_curves = [
                        {bn: _apply_seed(_blue_breakpoint_job(stag, sc, REFERENCE_MODEL, bm, bn, red_n=r_star), s)
                         for bn in BASE_LADDER + eff_b_expand}
                        for s in seeds
                    ]
                    for c_map in b_curves:
                        for bn in blue_base_sizes:
                            bj = c_map[bn]
                            if _configuration_key(bj) not in by_cfg or (found_ids is not None and bj["match_id"] in found_ids):
                                adaptive_expected[bj["match_id"]] = bj
                    if not pilot_mode:
                        for next_b in eff_b_expand:
                            prior_b = {}
                            inc_b = False
                            for bn in BASE_LADDER + eff_b_expand:
                                if bn >= next_b:
                                    continue
                                row_b = [s_sc for c_map in b_curves if (s_sc := _score_for(c_map[bn])) is not None]
                                if len(row_b) != len(seeds):
                                    inc_b = True
                                    break
                                prior_b[bn] = row_b
                            if inc_b:
                                break
                            go, _ = should_escalate_pooled_blue_breakpoint(prior_b, next_b, max_b=max_b)
                            if not go:
                                break
                            for c_map in b_curves:
                                aj = c_map[next_b]
                                adaptive_expected[aj["match_id"]] = aj
        return adaptive_expected

    for seed in seeds:
        if has_red:
            for bm in CANONICAL_FRONTIER_BLUE_MODELS:
                for rm in CANONICAL_OSS_MODELS:
                    for stag, sc in LIVE_2026_GRID:
                        curve = {
                            r: _apply_seed(_breakpoint_job(stag, sc, rm, bm, r), seed)
                            for r in BASE_LADDER + eff_r_expand
                        }
                        _collect_expand(curve, lambda prior, n: should_escalate_breakpoint(prior, n, max_r=max_r), expand_steps=eff_r_expand)
        if has_blue and not linked_blue:
            for bm in CANONICAL_OSS_MODELS:
                for stag, sc in LIVE_2026_GRID:
                    curve = {
                        bn: _apply_seed(_blue_breakpoint_job(stag, sc, REFERENCE_MODEL, bm, bn), seed)
                        for bn in BASE_LADDER + eff_b_expand
                    }
                    _collect_expand(curve, lambda prior, n: should_escalate_blue_breakpoint(prior, n, max_b=max_b), expand_steps=eff_b_expand)
        if linked_blue and has_red:
            blue_base_sizes = (BASE_LADDER[0], BASE_LADDER[-1]) if pilot_mode else BASE_LADDER
            blue_all_sizes = blue_base_sizes if pilot_mode else (BASE_LADDER + eff_b_expand)
            for stag, sc in LIVE_2026_GRID:
                anchor_curve = {
                    r: _apply_seed(_breakpoint_job(stag, sc, REFERENCE_MODEL, ESCALATION_BLUE_ANCHOR, r), seed)
                    for r in BASE_LADDER + eff_r_expand
                }
                if not all(anchor_curve[r]["match_id"] in expected for r in BASE_LADDER):
                    continue
                if scores_by_mid is None:
                    for bm in CANONICAL_OSS_MODELS:
                        for rn in BASE_LADDER + eff_r_expand:
                            for bn in blue_all_sizes:
                                bj = _apply_seed(_blue_breakpoint_job(stag, sc, REFERENCE_MODEL, bm, bn, red_n=rn), seed)
                                adaptive_expected[bj["match_id"]] = bj
                    continue
                if any(anchor_curve[r]["match_id"] not in scores_by_mid for r in BASE_LADDER):
                    continue
                anchor_scores = {r: scores_by_mid[anchor_curve[r]["match_id"]] for r in BASE_LADDER}
                complete = True
                for next_r in eff_r_expand:
                    go, _ = should_escalate_breakpoint(anchor_scores, next_r, max_r=max_r)
                    if not go:
                        break
                    if anchor_curve[next_r]["match_id"] not in scores_by_mid:
                        complete = False
                        break
                    anchor_scores[next_r] = scores_by_mid[anchor_curve[next_r]["match_id"]]
                if not complete:
                    continue
                r_star, _ = resolve_escalation_red_n(anchor_scores)
                for bm in CANONICAL_OSS_MODELS:
                    b_curve = {
                        bn: _apply_seed(_blue_breakpoint_job(stag, sc, REFERENCE_MODEL, bm, bn, red_n=r_star), seed)
                        for bn in BASE_LADDER + eff_b_expand
                    }
                    for bn in blue_base_sizes:
                        bj = b_curve[bn]
                        if _configuration_key(bj) not in by_cfg or (found_ids is not None and bj["match_id"] in found_ids):
                            adaptive_expected[bj["match_id"]] = bj
                    if not pilot_mode:
                        _collect_expand(
                            b_curve,
                            lambda prior, n: should_escalate_blue_breakpoint(prior, n, max_b=max_b),
                            expand_steps=eff_b_expand,
                            require_in_expected=False,
                        )
    return adaptive_expected


def _scope_owners(suite: str, seeds: tuple[int, ...], expected: dict, optional: dict) -> dict[str, str]:
    """Only runner-owned paths qualify, including the flat standalone layout."""
    owners = {
        mid: ("blue-scaling" if mid.startswith("bscale_") else "red-scaling-breakpoint")
        for mid in optional
    }
    if suite not in ("all", "pilot"):
        owners.update(dict.fromkeys(expected, suite))
        return owners
    for pillar in CANONICAL_ALL_SUITES:
        for job in build_suite(pillar):
            for seed in seeds:
                mid = _apply_seed(job, seed)["match_id"]
                if mid in expected:
                    owners.setdefault(mid, pillar)
    return owners


def _record_stamp(path: Path) -> tuple[int, ...]:
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"not a regular record file: {path}")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _owned_files(path: Path, job: dict) -> dict[Path, tuple[int, ...]]:
    """Snapshot generated files only. Never recursively remove a match directory."""
    names = {"match.json", TRACE_FILE, INPUT_FILE}
    for kind, count in (("turn", job["max_turns"]), ("discuss", job.get("pre_discuss_rounds", 0))):
        names.update(f"{kind}-{i:02d}.json" for i in range(1, count + 1))
    files = {}
    if path.parent.is_symlink() or path.parent.parent.is_symlink():
        raise ValueError(f"refusing to prune through a symlink: {path}")
    for child in path.parent.iterdir():
        if child.name.startswith("pending-") or child.suffix == ".tmp":
            raise ValueError(f"unfinished checkpoint in {path.parent}")
        if child.name in names:
            files[child] = _record_stamp(child)
    if path not in files:
        raise ValueError(f"missing {path}")
    return files


def _prune_outdated(
    found: dict[str, Path], plan: dict[str, dict], superseded: list[str],
    snapshots: dict[str, dict[Path, tuple[int, ...]]], pruned: list[str],
) -> None:
    # Recheck every input to the decision, including checkpoints and traces,
    # before the first unlink. Never remove unknown siblings or nested records.
    for mid, files in snapshots.items():
        if files != _owned_files(found[mid], plan[mid]):
            raise ValueError(f"record changed during verification: {mid}")
    for mid in superseded:
        path = found[mid]
        for child in snapshots[mid]:
            if child != path:
                child.unlink()
        path.unlink()
        pruned.append(mid)
        if not any(path.parent.iterdir()):
            path.parent.rmdir()
        print(f"[PRUNE] Removed superseded record: {mid}")


def _summaries_in_scope(directory: Path, plan: dict[str, dict]) -> bool:
    """An existing aggregate can include other seeds even after their folders were moved."""
    for ext in ("csv", "json"):
        path = directory / f"battle_summary.{ext}"
        if path.is_symlink():
            return False
        if not path.exists():
            continue
        if not path.is_file():
            return False
        try:
            with path.open(encoding="utf-8", newline="") as stream:
                rows = csv.DictReader(stream) if ext == "csv" else json.load(stream)
                seen = False
                for row in rows:
                    job = plan[row["match_id"]]
                    if (str(row["seed"]) != str(job.get("seed", DEFAULT_SEED))
                            or row["observation_policy"] != OBSERVATION_POLICY):
                        return False
                    seen = True
                if not seen:
                    return False
        except RECORD_ERRORS + (csv.Error,):
            return False
    return True


def _refresh_reports(
    root: Path, suite: str, seeds: tuple[int, ...], plan: dict[str, dict],
    scores_by_mid: dict[str, dict] | None = None,
) -> bool:
    """Rebuild only when the selection owns the complete result tree."""
    manifest_p = root / "run_manifest.json"
    manifest = None
    if manifest_p.exists() or manifest_p.is_symlink():
        manifest = _same_scope_report(manifest_p, suite, seeds)
        if manifest is None:
            print("[PRUNE] Preserved reports for a different manifest scope.")
            return False
    pillars = CANONICAL_ALL_SUITES if suite in ("all", "pilot") else (suite,)
    subdirs = [root / name for name in pillars
               if not (root / name).is_symlink() and any((root / name).glob("*/match.json"))]
    if not all(_summaries_in_scope(directory, plan) for directory in (root, *subdirs)):
        print("[PRUNE] Preserved reports with unrecognized or out-of-scope summary rows.")
        return False
    if suite in ("all", "pilot") and not any(root.glob("shared_matches.*.json")):
        owners: dict[str, tuple[str, str]] = {}
        shared: dict[str, str] = {}
        pilot_mode = suite == "pilot"
        # Resolve actual Phase 2 R* per scenario when verified Phase 1 scores are available.
        r_map_by_seed: dict[int, dict[str, int]] = {}
        if scores_by_mid:
            if len(seeds) > 1 and not pilot_mode:
                pooled_map: dict[str, int] = {}
                for stag, sc in LIVE_2026_GRID:
                    anc_curves = [
                        {r: _apply_seed(_breakpoint_job(stag, sc, REFERENCE_MODEL, ESCALATION_BLUE_ANCHOR, r), s)
                         for r in (1, *BASE_LADDER, *EXPAND_LADDER)}
                        for s in seeds
                    ]
                    anc_by_r = {
                        r: [scores_by_mid[c_map[r]["match_id"]] for c_map in anc_curves]
                        for r in (1, *BASE_LADDER, *EXPAND_LADDER)
                        if all(c_map[r]["match_id"] in scores_by_mid for c_map in anc_curves)
                    }
                    if all(r in anc_by_r for r in (1, *BASE_LADDER)):
                        r_star, _, _ = resolve_pooled_escalation_red_n(anc_by_r)
                        if r_star is not None:
                            pooled_map[stag] = r_star
                for s in seeds:
                    r_map_by_seed[s] = pooled_map
            else:
                for s in seeds:
                    s_map: dict[str, int] = {}
                    for stag, sc in LIVE_2026_GRID:
                        c_map = {
                            r: _apply_seed(_breakpoint_job(stag, sc, REFERENCE_MODEL, ESCALATION_BLUE_ANCHOR, r), s)
                            for r in BASE_LADDER + EXPAND_LADDER
                        }
                        if all(c_map[r]["match_id"] in scores_by_mid for r in BASE_LADDER):
                            anc_sc = {
                                r: scores_by_mid[c_map[r]["match_id"]]
                                for r in BASE_LADDER + EXPAND_LADDER
                                if c_map[r]["match_id"] in scores_by_mid
                            }
                            r_star, _ = resolve_escalation_red_n(anc_sc)
                            s_map[stag] = r_star
                    r_map_by_seed[s] = s_map

        for seed in seeds:
            for pillar in CANONICAL_ALL_SUITES:
                if pillar == "blue-scaling" and seed in r_map_by_seed:
                    rmap = r_map_by_seed[seed]
                    jobs = [
                        j for j in build_suite("blue-scaling")
                        if any(f"__{stag}__" in j["match_id"] for stag in rmap)
                    ]
                    patched_jobs = []
                    for j in jobs:
                        stag = j["match_id"].split("__")[1]
                        rn = rmap[stag]
                        if j["match_id"].startswith("bscale_fr__"):
                            bm_tag = j["blue_model"]
                            patched_jobs.append({
                                **j,
                                "red_n": rn,
                                "match_id": f"bscale_fr__{stag}__ds_R{rn:02d}_vs_{bm_tag}_B01__T{j['max_turns']}",
                            })
                        else:
                            patched_jobs.append(
                                _blue_breakpoint_job(stag, j["scenario_id"], j["red_model"], j["blue_model"], j["blue_n"], red_n=rn)
                            )
                    jobs = patched_jobs
                else:
                    jobs = build_suite(pillar)
                    if pillar == "red-scaling-breakpoint" and scores_by_mid:
                        for bm in CANONICAL_FRONTIER_BLUE_MODELS:
                            for rm in CANONICAL_OSS_MODELS:
                                for stag, sc in LIVE_2026_GRID:
                                    for rn in EXPAND_LADDER:
                                        aj = _breakpoint_job(stag, sc, rm, bm, rn)
                                        if _apply_seed(aj, seed)["match_id"] in scores_by_mid:
                                            jobs.append(aj)
                if pilot_mode:
                    jobs = [j for j in jobs if _is_pilot_job(pillar, j)]
                jobs = [_apply_seed(j, seed) for j in jobs]
                for j in jobs:
                    key = _configuration_key(j)
                    owner, source = owners.setdefault(key, (pillar, f"{pillar}/{j['match_id']}"))
                    if owner != pillar and not (root / pillar / j["match_id"]).exists():
                        shared[f"{pillar}/{j['match_id']}"] = source
        if shared:
            idx = root / f"shared_matches.{canonical_digest(shared)}.json"
            if not idx.is_symlink() and not idx.exists() and all(
                (root / source / "match.json").is_file() for source in shared.values()
            ):
                save_report(idx, shared)

    workers = min(8, os.cpu_count() or 1)
    for s_dir in subdirs:
        summarize_battle_dir(s_dir, refresh=True, workers=workers)
    by_model: dict = {}
    rows = summarize_battle_dir(root, refresh=True, workers=workers, usage_by_model=by_model)
    if manifest is not None and rows:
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
    return True


def _same_scope_report(path: Path, suite: str, seeds: tuple[int, ...]) -> dict | None:
    if path.is_symlink() or not path.is_file():
        return None
    try:
        data = json.loads(path.read_bytes())
        policy = data.get("observation_policy") or data.get("policies", {}).get("observation_policy")
        phys = data.get("physics_policy") or data.get("policies", {}).get("physics_policy")
        if any(is_retired_model(model) for key in ("usage_by_model", "reasoning_sources_by_model")
               for model in data.get(key, {})):
            return None
        if (
            data.get("suite") == suite
            and set(data["seeds"]) == set(seeds)
            and policy == OBSERVATION_POLICY
            and phys in (None, OPERATIONAL_COST_POLICY)
        ):
            return data
    except RECORD_ERRORS:
        pass
    return None


def _gate_prefix(root: Path, suite: str, seeds: tuple[int, ...], prune: bool) -> Path:
    prefix = root / f"GATE_{suite.replace('-', '_').upper()}"
    if not prune:
        return prefix
    # Leave an existing larger-scope gate (including its success marker) intact.
    suffix = "_".join(map(str, sorted(seeds)))
    if len(suffix) > 100:
        suffix = canonical_digest(sorted(seeds))
    for candidate in (prefix, root / f"{prefix.name}_S{suffix}"):
        report = candidate.with_suffix(".json")
        stamp = candidate.with_suffix(".ok")
        if report.is_symlink() or stamp.is_symlink() or (stamp.exists() and not stamp.is_file()):
            continue
        if not (report.exists() or stamp.exists()) or _same_scope_report(report, suite, seeds) is not None:
            return candidate
    raise ValueError("gate output paths are already owned by another scope")


def gate_root(
    root: Path,
    *,
    suite: str = "pilot",
    seeds: tuple[int, ...] = (DEFAULT_SEED,),
    prune: bool = False,
    max_r: int = EXPAND_LADDER[-1],
    max_b: int = EXPAND_LADDER[-1],
) -> int:
    """Strictly check the root, or scope both verification and pruning to the selected plan."""
    if prune and root.is_symlink():
        print(f"GATE FAIL: refusing to prune through a symlink: {root}")
        return 1
    root.mkdir(parents=True, exist_ok=True)
    try:
        prefix = _gate_prefix(root, suite, seeds, prune)
    except ValueError as exc:
        print(f"GATE FAIL: {exc}")
        return 1
    stamp = prefix.with_suffix(".ok")
    # Invalidate prior success even on missing files, malformed inputs or interruption.
    stamp.unlink(missing_ok=True)
    fails: list[str] = []
    base = build_suite(suite)
    linked = (
        suite in ("all", "pilot")
        and any(j["match_id"].startswith("rscale_") for j in base)
        and any(j["match_id"].startswith("bscale_oss__") for j in base)
    )
    if linked:
        # Phase 2 Blue depends on Phase 1's verified R*(scenario, seed); require static Phase 1 + mechanisms first.
        base = [j for j in base if not j["match_id"].startswith("bscale_oss__")]
    planned = [_apply_seed(job, seed) for seed in seeds for job in base]
    expected = {j["match_id"]: j for j in planned}
    if not expected or len(expected) != len(planned):
        fails.append("empty plan or duplicate planned IDs")
    optional = (
        _expected_adaptive_jobs(
            expected, None, seeds, linked_blue=linked, pilot_mode=(suite == "pilot"),
            max_r=max_r, max_b=max_b,
        )
        if prune else {}
    )
    owners = _scope_owners(suite, seeds, expected, optional) if prune else {}
    preserved: list[str] = []
    pruned: list[str] = []
    summaries_refreshed = False
    found: dict[str, Path] = {}
    for path in root.rglob("match.json"):
        mid = path.parent.name
        if prune and (mid not in owners or path.parent.parent not in (root, root / owners[mid])):
            preserved.append(str(path.parent.relative_to(root)))
            continue
        if prune and (path.is_symlink() or not path.is_file()):
            fails.append(f"not a regular record file: {path}")
            continue
        if mid in found:
            fails.append(f"duplicate match ID: {mid}")
        found[mid] = path
    missing = sorted(expected.keys() - found.keys())
    extra = sorted(found.keys() - expected.keys())
    if missing:
        fails.append(f"missing {len(missing)}/{len(expected)} planned {suite} matches (e.g. {missing[:3]})")
    sources: dict[str, Counter] = defaultdict(Counter)
    stats = Counter()
    verify_rc = None
    scores_by_mid: dict[str, dict] = {}
    scores_by_cfg: dict[str, dict] = {}
    snapshots: dict[str, dict[Path, tuple[int, ...]]] = {}
    superseded: list[str] = []
    if not fails:
        verify_rc = 0

        def check_record(mid: str, job: dict | None, *, obsolete: bool = False) -> None:
            nonlocal verify_rc
            try:
                if prune and extra and job is not None:
                    snapshots[mid] = _owned_files(found[mid], job)
                match, turns, discussions = verify_match(found[mid])
            except RECORD_ERRORS as exc:
                verify_rc = 1
                stats["trace_mismatches"] += isinstance(exc, TraceMismatch)
                fails.append(f"{mid}: verification failed: {exc}")
                return
            try:
                _check_protocol(match, mid, job)
                # An opaque deployment alias is not evidence of ownership.
                if prune and extra and mid.startswith(("rscale_", "bscale_oss__")) and any(
                    catalog_identity(model) is None for model in match["seat_models"].values()
                ):
                    raise ValueError("unrecognized model identity")
                if not obsolete:
                    scores_by_mid[mid] = match["scores"]
                    if job is not None:
                        scores_by_cfg[_configuration_key(job)] = match["scores"]
                k = match.get("deliberate_k", 1)
                sides = match.get("deliberate_sides", "both")
                for kind, number, sid, out in llm_outputs(turns, discussions):
                    if not obsolete:
                        src = reasoning_source(out)
                        sources[out["model"]][src] += 1
                        usage = out.get("synthesis_usage") or out["usage"]
                        if usage.get("reasoning_tokens") and src not in REASONING_TEXT_SOURCES:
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

        # Derive each wave from verified predecessors, never from untrusted
        # summary files. A missing required step is not proof of obsolescence.
        for mid in sorted(expected):
            check_record(mid, expected[mid])
        if linked or any(mid.startswith(("rscale_", "bscale_oss__")) for mid in expected):
            adaptive_expected: dict[str, dict] = {}
            checked_adaptive: set[str] = set()

            def _verify_wave(predicate) -> None:
                required = _expected_adaptive_jobs(
                    expected, scores_by_mid, seeds,
                    linked_blue=linked, pilot_mode=(suite == "pilot"),
                    scores_by_cfg=scores_by_cfg, found_ids=set(found),
                    max_r=max_r, max_b=max_b,
                )
                for mid, job in sorted(required.items()):
                    if predicate(mid, job):
                        adaptive_expected[mid] = job
                        if mid in found and mid not in checked_adaptive:
                            checked_adaptive.add(mid)
                            check_record(mid, job)

            # Wave 1: Phase 1 Red adaptive (R=16, then R=32)
            for size in EXPAND_LADDER:
                _verify_wave(lambda m, j, s=size: m.startswith("rscale_") and j["red_n"] == s)
            # Wave 2: Phase 2 Blue base at verified R* (linked all/pilot only)
            if linked:
                _verify_wave(lambda m, j: m.startswith("bscale_") and j["blue_n"] in BASE_LADDER)
            # Wave 3: Phase 2 Blue adaptive (B=16, then B=32)
            for size in EXPAND_LADDER:
                _verify_wave(lambda m, j, s=size: m.startswith("bscale_") and j["blue_n"] == s)

            missing_adaptive = sorted(adaptive_expected.keys() - found.keys())
            if missing_adaptive:
                fails.append(
                    f"missing {len(missing_adaptive)} adaptive escalation(s) (e.g. {missing_adaptive[:3]})"
                )
            superseded = sorted(set(extra) - adaptive_expected.keys())
            if prune and not fails:
                # Apply the same protocol, replay and receipt checks to every
                # candidate without counting its responses in the retained set.
                for mid in superseded:
                    check_record(mid, optional[mid], obsolete=True)
            elif superseded and not prune:
                for mid in superseded:
                    check_record(mid, None)
                fails.append(f"unexpected or orphaned extra match(es): {superseded[:4]}")
        elif not prune:
            for mid in extra:
                check_record(mid, None)

    for key in ("error_seats", "finish_reason_length", "invalid_receipts"):
        if stats[key]:
            fails.append(f"{key}={stats[key]}")
    if prune and not fails:
        plan = expected | optional
        try:
            if superseded:
                _prune_outdated(found, plan, superseded, snapshots, pruned)
            if preserved:
                print(f"[PRUNE] Preserved {len(preserved)} out-of-scope records and left shared reports unchanged.")
            else:
                summaries_refreshed = _refresh_reports(root, suite, seeds, plan, scores_by_mid)
        except RECORD_ERRORS as exc:
            fails.append(f"scoped prune failed: {exc}")
        for mid in pruned:
            del found[mid]
            extra.remove(mid)

    print(f"IDs: expected={len(expected)} found={len(found)} missing={len(missing)} extra={len(extra)}")
    for model, counts in sorted(sources.items()):
        unified = sum(counts[s] for s in REASONING_TEXT_SOURCES)
        print(f"{model}: reasoning={unified}/{sum(counts.values())} "
              f"seat responses (provider={counts['provider']}); sources={dict(sorted(counts.items()))}")
    # A provider can report reasoning token usage without exposing text. Record
    # availability separately from whether the returned fields survived storage.
    report = {
        "observation_policy": OBSERVATION_POLICY,
        "physics_policy": OPERATIONAL_COST_POLICY,
        "suite": suite, "seeds": list(seeds), "expected": len(expected), "found": len(found),
        **({"max_r": max_r} if max_r != EXPAND_LADDER[-1] else {}),
        **({"max_b": max_b} if max_b != EXPAND_LADDER[-1] else {}),
        "missing": missing, "extra": extra, "verify_rc": verify_rc,
        "reasoning_sources_by_model": sources,
        **{key: stats[key] for key in ("error_seats", "finish_reason_length", "invalid_receipts",
                                       "protocol_mismatches", "trace_mismatches", "reasoning_without_cot")},
        "fails": fails, "ok": not fails,
    }
    if prune:
        report.update(pruned=pruned, out_of_scope=sorted(preserved), summaries_refreshed=summaries_refreshed)
    write_json(prefix.with_suffix(".json"), report, pretty=True)
    if prune:
        print(f"Scope report: {prefix.with_suffix('.json')}")
    if fails:
        print(f"GATE FAIL ({len(fails)}):")
        for failure in fails[:40]:
            print(f"  - {failure}")
        return 1
    with atomic_output(stamp) as stream:
        stream.write(b"ok\n")
    if prune:
        print(f"GATE PASS: selected records only ({suite}, seeds={list(seeds)}).")
    else:
        print("GATE PASS: record integrity and protocol checks passed.")
    return 0


def main() -> None:
    ap = argparse.ArgumentParser(description="Live-suite quality gate (no API calls)")
    ap.add_argument("--root", type=Path, default=Path("results"))
    ap.add_argument("--suite", default="pilot", choices=[*SUITE_DIRS, "all"])
    ap.add_argument("--prune", action="store_true",
                    help="Verify only the requested suite and seeds, then remove proven obsolete adaptive records in that scope")
    ap.add_argument("--max-r", type=int, default=EXPAND_LADDER[-1], choices=VALID_CAPS)
    ap.add_argument("--max-b", type=int, default=None, choices=VALID_CAPS)
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--seed", type=int, default=DEFAULT_SEED)
    group.add_argument("--seeds", type=_parse_seeds_arg, help="Seed count or comma-separated list, as in the runner")
    args = ap.parse_args()
    eff_max_b = args.max_b if args.max_b is not None else args.max_r
    sys.exit(gate_root(args.root, suite=args.suite, seeds=args.seeds or (args.seed,), prune=args.prune, max_r=args.max_r, max_b=eff_max_b))


if __name__ == "__main__":
    main()
