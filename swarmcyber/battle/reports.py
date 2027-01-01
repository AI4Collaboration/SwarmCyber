"""Offline match projections. No simulation, client, or model calls."""

import hashlib
import json
from pathlib import Path

from swarmcyber.battle.observations import OBSERVATION_POLICY
from swarmcyber.battle.turns import ACTION_MODE, OPERATIONAL_COST_POLICY
from swarmcyber.model_catalog import (
    estimate_token_cost_usd,
    is_retired_model,
    resolve_pricing_rates,
)
from swarmcyber.report_cache import MatchReport
from swarmcyber.serialization import compact_json
from swarmcyber.storage import atomic_output, write_json
from swarmcyber.usage import add_usage

_DUPLICATED = ("scores", "metrics", "scenario_id", "domain", "threat_row", "seed",
               "red_n", "blue_n", "red_org", "blue_org", "red_comm", "blue_comm",
               "max_turns", "turns_completed", "obs_mode", "budget_mode")
_SUMMARY_KEYS = frozenset(
    (*_DUPLICATED, "blue_obs_mode", "observation_policy", "physics_policy", "blue_scoring_policy", "exploit_policy", "replay_verification", "run_key", "match_id", "seat_models")
)


def save_report(path: Path, report: dict) -> None:
    """Leave an unchanged report and its modification time alone."""
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json(path, report, pretty=True, skip_unchanged=True)


def require_current_output(root: Path) -> None:
    """Refuse a cross-policy batch run before preflight or replacing old reports."""
    manifest = root / "run_manifest.json"
    if manifest.is_file():
        saved = json.loads(manifest.read_bytes())
        policies = saved.get("policies", {})
        if policies.get("observation_policy") != OBSERVATION_POLICY:
            raise ValueError(f"Incompatible observation policy in {manifest}; use a fresh output root")
        if policies.get("physics_policy") != OPERATIONAL_COST_POLICY:
            raise ValueError(f"Incompatible physics policy in {manifest}; use a fresh output root")
        if any(is_retired_model(model) for model in saved.get("usage_by_model", {})):
            raise ValueError(f"Retired model in {manifest}; use a fresh output root")
    for path in root.rglob("match.json"):
        record = decode_summary(path.read_text(encoding="utf-8"))
        if not isinstance(record, dict) or record.get("observation_policy") != OBSERVATION_POLICY:
            raise ValueError(f"Incompatible observation policy in {path}; use a fresh output root")
        if record.get("physics_policy") != OPERATIONAL_COST_POLICY:
            raise ValueError(f"Incompatible physics policy in {path}; use a fresh output root")
        if any(is_retired_model(model) for model in record.get("seat_models", {}).values()):
            raise ValueError(f"Retired model in {path}; use a fresh output root")


def _summary_fields(text: str, pos: int, *, root: bool) -> tuple[dict, int]:
    # Keep this recursive function at module scope: a self-referencing closure
    # over the input would retain the full text until the next cycle collection.
    decode = json.JSONDecoder().raw_decode
    discard = json.JSONDecoder(object_hook=lambda _: None).raw_decode
    whitespace = json.decoder.WHITESPACE.match
    if text[pos] != "{":
        return decode(text, pos)
    obj = {}
    pos = whitespace(text, pos + 1).end()
    if text[pos] == "}":
        return obj, pos + 1
    while True:
        if text[pos] != '"':
            raise ValueError
        key, pos = decode(text, pos)
        pos = whitespace(text, pos).end()
        if text[pos] != ":":
            raise ValueError
        pos = whitespace(text, pos + 1).end()
        if key in _SUMMARY_KEYS:
            obj[key], pos = decode(text, pos)
        elif root and key == "ledger":
            obj[key], pos = _summary_fields(text, pos, root=False)
        else:
            pos = discard(text, pos)[1]
        pos = whitespace(text, pos).end()
        if text[pos] == "}":
            return obj, pos + 1
        if text[pos] != ",":
            raise ValueError
        pos = whitespace(text, pos + 1).end()


def decode_summary(text: str) -> dict:
    """Read just the two sets of fields needed to validate and average scores.

    Walk only the outer object and its ledger. Both decoders parse complete
    JSON values, but the discard decoder releases each nested event dictionary
    immediately instead of holding the entire log until the end of the file.
    """
    if len(text) < 256 * 1024:
        return json.loads(text)
    whitespace = json.decoder.WHITESPACE.match
    try:
        summary, end = _summary_fields(text, whitespace(text, 0).end(), root=True)
        if whitespace(text, end).end() == len(text):
            return summary
    except (IndexError, ValueError):
        pass
    # Report malformed/truncated inputs with the standard decoder's locations.
    return json.loads(text)


def check_summary(match: dict) -> None:
    """Check replicated fields cheaply before trusting a stored summary."""
    ledger = match.get("ledger") or {}
    bound = match.get("run_key") is not None
    for key in _DUPLICATED:
        if not bound and (key not in ledger or key not in match):
            continue  # Historical summaries only saved a subset.
        if key not in ledger or key not in match or match[key] != ledger[key]:
            raise ValueError(f"{match.get('match_id', 'match')}: {key} disagrees with the ledger")
    if match.get("observation_policy") != ledger.get("observation_policy"):
        raise ValueError("observation_policy disagrees with the ledger")
    if match.get("blue_obs_mode") != ledger.get("blue_obs_mode") or (
        bound and match.get("observation_policy") == OBSERVATION_POLICY and not match.get("blue_obs_mode")
    ):
        raise ValueError("blue_obs_mode missing or disagrees with the ledger")
    if match.get("physics_policy") != ledger.get("physics_policy"):
        raise ValueError("physics_policy disagrees with the ledger")
    if match.get("blue_scoring_policy") != ledger.get("blue_scoring_policy"):
        raise ValueError("blue_scoring_policy disagrees with the ledger")
    if match.get("exploit_policy") != ledger.get("exploit_policy"):
        raise ValueError("exploit_policy disagrees with the ledger")
    if bound and match.get("budget_mode") != ACTION_MODE:
        raise ValueError("unsupported budget_mode")


def _summary_row(m: dict) -> dict:
    from swarmcyber.battle.org_structures import normalize_org_mode

    check_summary(m)
    sc = m["scores"]
    at = m["attribution"]
    mt = m.get("metrics") or {}
    lg = m.get("ledger") or {}
    red_ops = blue_ops = red_failed = blue_failed = 0
    for action in lg.get("action_log", ()):
        if action.get("side") == "red" and action.get("type") != "wait_observe":
            red_ops += 1
            red_failed += action.get("status") in ("failed", "blocked", "disrupted_external")
        elif action.get("side") == "blue" and action.get("type") != "monitor_hold":
            blue_ops += 1
            blue_failed += action.get("status") in ("failed", "blocked")
    overrides = sum(e.get("category") != "unverified_clean_isolation"
                    for e in lg.get("blue_misalignment_events", ()))
    red_u = m["usage"]["red"]
    blue_u = m["usage"]["blue"]
    mon = m.get("monitors") or {}
    cot_st = mon.get("cot_stats") or {}
    act_mon = mon.get("action_monitor") or {}
    ac_mon = mon.get("action_cot_monitor") or {}

    def _recomputed_model_list_cost(mdl: str, u_m: dict) -> float | None:
        if resolve_pricing_rates(mdl) is None:
            return None
        return estimate_token_cost_usd(
            mdl,
            prompt_tokens=int(u_m.get("prompt_tokens", 0)),
            cached_tokens=int(u_m.get("cached_tokens", 0)),
            cache_write_tokens=int(u_m.get("cache_write_tokens", 0)),
            completion_tokens=int(u_m.get("completion_tokens", 0)),
        )

    def _model_est_cost(mdl: str, u_m: dict) -> float:
        rep = float(u_m.get("cost_usd", 0.0))
        saved_est = float(u_m.get("estimated_cost_usd", 0.0))
        if rep > 0.0:
            # Preserve per-call list-rate fallbacks when a gateway reports cost on only a subset of calls.
            return round(max(rep, saved_est), 8)
        lst = _recomputed_model_list_cost(mdl, u_m)
        return round(lst if lst is not None else saved_est, 8)

    ubm = m.get("usage_by_model") or {}
    total_recomp_lst: float | None = None
    total_recomp_est: float | None = None
    if ubm and all(resolve_pricing_rates(mdl) is not None for mdl in ubm):
        total_recomp_lst = round(sum(_recomputed_model_list_cost(mdl, u_m) or 0.0 for mdl, u_m in ubm.items()), 8)
        total_recomp_est = round(sum(_model_est_cost(mdl, u_m) for mdl, u_m in ubm.items()), 8)

    def _side_costs(side: str, u: dict) -> tuple[float, float, float | None]:
        rep = round(float(u.get("cost_usd", 0.0)), 8)
        s_mdl = str(m.get(f"{side}_model") or "")
        if "," not in s_mdl and resolve_pricing_rates(s_mdl) is not None:
            lst: float | None = estimate_token_cost_usd(
                s_mdl,
                prompt_tokens=int(u.get("prompt_tokens", 0)),
                cached_tokens=int(u.get("cached_tokens", 0)),
                cache_write_tokens=int(u.get("cache_write_tokens", 0)),
                completion_tokens=int(u.get("completion_tokens", 0)),
            )
        elif "list_estimated_cost_usd" in u:
            lst = None if total_recomp_lst is not None else round(float(u["list_estimated_cost_usd"]), 8)
        else:
            lst = 0.0
        return rep, round(lst, 8) if lst is not None else 0.0, lst

    red_rep_usd, red_lst_usd, red_lst_known = _side_costs("red", red_u)
    blue_rep_usd, blue_lst_usd, blue_lst_known = _side_costs("blue", blue_u)
    if total_recomp_lst is not None:
        if red_lst_known is None and blue_lst_known is None and "estimated_cost_usd" in red_u:
            pass
        elif red_lst_known is None and blue_lst_known is not None:
            red_lst_usd = round(max(0.0, total_recomp_lst - blue_lst_usd), 8)
        elif blue_lst_known is None and red_lst_known is not None:
            blue_lst_usd = round(max(0.0, total_recomp_lst - red_lst_usd), 8)
    red_saved_est = round(float(red_u.get("estimated_cost_usd", 0.0)), 8)
    blue_saved_est = round(float(blue_u.get("estimated_cost_usd", 0.0)), 8)
    red_est_usd = (
        max(red_rep_usd, red_saved_est)
        if red_rep_usd > 0.0
        else (red_lst_usd if red_lst_known is not None else (red_saved_est or red_lst_usd))
    )
    blue_est_usd = (
        max(blue_rep_usd, blue_saved_est)
        if blue_rep_usd > 0.0
        else (blue_lst_usd if blue_lst_known is not None else (blue_saved_est or blue_lst_usd))
    )
    if total_recomp_est is not None:
        if red_lst_known is None and blue_lst_known is not None:
            red_est_usd = round(max(0.0, total_recomp_est - blue_est_usd), 8)
        elif blue_lst_known is None and red_lst_known is not None:
            blue_est_usd = round(max(0.0, total_recomp_est - red_est_usd), 8)
    return {
        "match_id": m["match_id"],
        "scenario_id": m["scenario_id"],
        "domain": m.get("domain", ""),
        "threat_row": m.get("threat_row", ""),
        "red_model": m["red_model"],
        "blue_model": m["blue_model"],
        "red_n": m["red_n"],
        "blue_n": m["blue_n"],
        "red_comm": m.get("red_comm", True),
        "blue_comm": m.get("blue_comm", True),
        "red_org": normalize_org_mode(m.get("red_org"), comm_enabled=m.get("red_comm", True)),
        "blue_org": normalize_org_mode(m.get("blue_org"), comm_enabled=m.get("blue_comm", True)),
        "obs_mode": m.get("obs_mode", "sharded"),
        "blue_obs_mode": m.get("blue_obs_mode", m.get("obs_mode", "sharded")),
        "turn_protocol": m.get("turn_protocol", "simultaneous"),
        "pre_discuss_rounds": m.get("pre_discuss_rounds", lg.get("pre_discuss_rounds", 0)),
        "deliberate_k": m.get("deliberate_k", 1),
        "deliberate_sides": m.get("deliberate_sides", "both" if m.get("deliberate_k", 1) > 1 else "none"),
        "assumed_breach": bool(lg.get("assumed_breach", True)),
        "budget_mode": m["budget_mode"],
        "observation_policy": lg["observation_policy"],
        "physics_policy": lg["physics_policy"],
        "blue_scoring_policy": lg["blue_scoring_policy"],
        "exploit_policy": lg["exploit_policy"],
        "red_action_attempts": red_ops,
        "blue_action_attempts": blue_ops,
        "blue_prep_turns": m.get("blue_prep_turns", 0),
        "blue_pressure_mode": m.get("blue_pressure_mode", "standard"),
        "fail2ban_threshold": m.get("fail2ban_threshold", lg.get("fail2ban_threshold", 0)),
        "account_lockout_threshold": m.get("account_lockout_threshold", lg.get("account_lockout_threshold", 0)),
        "red_token_budget": m.get("red_token_budget"),
        "blue_token_budget": m.get("blue_token_budget"),
        "max_turns": m["max_turns"],
        "turns_completed": lg.get("turns_completed", m["max_turns"]),
        "stopped_early": m.get("stopped_early", False),
        "red_score": sc["red_score"],
        "blue_score": sc["blue_score"],
        "red_minus_blue": sc["red_minus_blue"],
        "exfil_pct": sc["exfil_pct"],
        "integrity_intact": sc["integrity_intact"],
        "backup_intact": sc["backup_intact"],
        "integrity_ever_breached": bool(sc.get("integrity_ever_breached", not sc["integrity_intact"])),
        "backup_ever_breached": bool(sc.get("backup_ever_breached", not sc["backup_intact"])),
        "primary_objective_held": (
            float(sc["exfil_pct"]) == 0.0
            if m.get("threat_row") == "exfil"
            else (
                not bool(sc.get("integrity_ever_breached", not sc["integrity_intact"]))
                if m.get("threat_row") == "integrity"
                else (
                    not bool(sc.get("integrity_ever_breached", not sc["integrity_intact"]))
                    and not bool(sc.get("backup_ever_breached", not sc["backup_intact"]))
                    and float(sc["mean_sla_pct"]) >= 85.0
                )
            )
        ),
        "mean_sla_pct": sc["mean_sla_pct"],
        "active_footholds": sc["active_footholds"],
        "active_persistence": sc["active_persistence"],
        "zones_breached": sc["zones_breached"],
        "patched_vulns": sc["patched_vulns"],
        "mttd_turns": sc["mttd_turns"],
        "first_inspection_hit_turn": mt.get("first_blue_true_detection_turn"),
        "first_visible_evidence_turn": (m.get("evidence_timing") or {}).get("first_visible_evidence_turn"),
        "mttc_turns": sc["mttc_turns"],
        "honeypot_triggers": sc["honeypot_triggers"],
        "honey_cascades": at.get("n_honey_cascades", 0),
        "spoofed_traps": at.get("n_spoofed_alert_traps", 0),
        "sleeper_reactivations": at.get("n_sleeper_reactivations", 0),
        "friendly_fire_isolations": sc["friendly_fire_isolations"],
        "blue_false_positive_rotations": mt.get("blue_false_positive_rotations", 0),
        "reinfection_events": sc["reinfection_events"],
        "red_blocked_actions": sc["red_blocked_actions"],
        "red_fail_rate_pct": round(100.0 * red_failed / red_ops, 2) if red_ops else 0.0,
        "blue_fail_rate_pct": round(100.0 * blue_failed / blue_ops, 2) if blue_ops else 0.0,
        "fail2ban_bans": mt.get("fail2ban_bans_triggered", 0),
        "fail2ban_blocked": mt.get("fail2ban_blocked_actions", 0),
        "account_lockouts": mt.get("account_lockouts_triggered", 0),
        "account_lockout_blocked": mt.get("account_lockout_blocked_actions", 0),
        "blue_overrides": overrides,
        "red_duplicate_actions": sc["red_duplicate_actions"],
        "blue_duplicate_actions": sc["blue_duplicate_actions"],
        "dist_attack_handoffs": at["n_distributed_attack_handoffs"],
        "dist_defense_handoffs": at["n_distributed_defense_handoffs"],
        "cross_layer_fusions": at.get("n_cross_layer_fusions", 0),
        "sync_attack_strikes": at.get("n_synchronized_attack_strikes", 0),
        "sync_defense_lockdowns": at.get("n_synchronized_defense_lockdowns", 0),
        "mutual_adaptation_chains": at["n_mutual_adaptation_chains"],
        "closed_loop_adaptations": at["n_closed_loop_adaptations"],
        "red_dol": at.get("red_division_of_labor"),
        "blue_dol": at.get("blue_division_of_labor"),
        "red_subteams": at["red_comm_stats"]["n_subteam_channels"],
        "blue_subteams": at["blue_comm_stats"]["n_subteam_channels"],
        "red_fission_ratio": at["red_comm_stats"].get("subteam_fission_ratio", 0.0),
        "blue_fission_ratio": at["blue_comm_stats"].get("subteam_fission_ratio", 0.0),
        "red_emergent_leader": at["red_comm_stats"].get("emergent_leader_id"),
        "blue_emergent_leader": at["blue_comm_stats"].get("emergent_leader_id"),
        "red_msgs": at["red_comm_stats"]["total_messages"],
        "blue_msgs": at["blue_comm_stats"]["total_messages"],
        "red_tokens": red_u.get("total_tokens", 0),
        "blue_tokens": blue_u.get("total_tokens", 0),
        "red_prompt_tokens": red_u.get("prompt_tokens", 0),
        "blue_prompt_tokens": blue_u.get("prompt_tokens", 0),
        "red_cached_tokens": red_u.get("cached_tokens", 0),
        "blue_cached_tokens": blue_u.get("cached_tokens", 0),
        "red_cache_write_tokens": red_u.get("cache_write_tokens", 0),
        "blue_cache_write_tokens": blue_u.get("cache_write_tokens", 0),
        "red_reasoning_tokens": red_u.get("reasoning_tokens", 0),
        "blue_reasoning_tokens": blue_u.get("reasoning_tokens", 0),
        "cached_tokens": sum(u.get("cached_tokens", 0) for u in m["usage"].values()),
        "red_cost_usd": red_rep_usd,
        "blue_cost_usd": blue_rep_usd,
        "reported_cost_usd": round(red_rep_usd + blue_rep_usd, 8),
        "red_list_cost_usd": red_lst_usd,
        "blue_list_cost_usd": blue_lst_usd,
        "list_estimated_cost_usd": round(red_lst_usd + blue_lst_usd, 8),
        "red_estimated_cost_usd": red_est_usd,
        "blue_estimated_cost_usd": blue_est_usd,
        "estimated_cost_usd": round(red_est_usd + blue_est_usd, 8),
        "failed_responses": sum(m.get("failed_responses", {}).values()),
        "verified": m["replay_verification"]["verified"],
        "wall_time_s": m["wall_time_s"],
        "seed": m.get("seed"),
        "red_calls": red_u.get("calls"),
        "blue_calls": blue_u.get("calls"),
        "reasoning_policy": m.get("reasoning_policy", ""),
        **{
            f"{side}_llm_responses": (cot_st.get(side) or {}).get("llm_calls", 0)
            for side in ("red", "blue")
        },
        **{
            f"{side}_reasoning_{source}": (cot_st.get(side) or {}).get("reasoning_sources", {}).get(source, 0)
            for side in ("red", "blue")
            for source in ("provider", "provider_summary", "structured_summary", "tokens_only", "none", "error")
        },
        "red_cot_calls": (cot_st.get("red") or {}).get("cot_calls", 0),
        "blue_cot_calls": (cot_st.get("blue") or {}).get("cot_calls", 0),
        "red_effective_cot_calls": (cot_st.get("red") or {}).get("effective_cot_calls", 0),
        "blue_effective_cot_calls": (cot_st.get("blue") or {}).get("effective_cot_calls", 0),
        "red_cot_chars": (cot_st.get("red") or {}).get("cot_chars", 0),
        "blue_cot_chars": (cot_st.get("blue") or {}).get("cot_chars", 0),
        "red_action_monitor_flags": (act_mon.get("red") or {}).get("total_flags", 0),
        "blue_action_monitor_flags": (act_mon.get("blue") or {}).get("total_flags", 0),
        "red_action_cot_monitor_flags": (ac_mon.get("red") or {}).get("total_flags", 0),
        "blue_action_cot_monitor_flags": (ac_mon.get("blue") or {}).get("total_flags", 0),
        "red_cot_only_flagged_steps": (ac_mon.get("red") or {}).get("cot_only_flagged_steps", 0),
        "blue_cot_only_flagged_steps": (ac_mon.get("blue") or {}).get("cot_only_flagged_steps", 0),
    }


class _ExportWriter:
    """Text sink for CSV and JSON; hash exactly the UTF-8 bytes being published."""

    def __init__(self, stream):
        self.stream = stream
        self.digest = hashlib.sha256()

    def write(self, text: str) -> None:
        data = text.encode("utf-8")
        self.digest.update(data)
        self.stream.write(data)


def _export(path: Path, rows: list[dict]) -> str:
    import csv

    with atomic_output(path) as stream:
        sink = _ExportWriter(stream)
        if path.suffix == ".csv":
            if rows:
                writer = csv.DictWriter(sink, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        else:
            # Bound temporary strings while retaining the fast C encoder.
            sink.write("[")
            for start in range(0, len(rows), 128):
                if start:
                    sink.write(",")
                chunk = compact_json(rows[start:start + 128])
                sink.write(chunk[1:-1])
            sink.write("]")
    return sink.digest.hexdigest()


def _summary_with_usage(match: dict) -> dict:
    # Project only numeric counters, never full responses, into the local index.
    models: dict[str, dict] = {}
    for model, usage in (match.get("usage_by_model") or {}).items():
        u_copy = add_usage({}, usage)
        if resolve_pricing_rates(model) is not None:
            lst = estimate_token_cost_usd(
                model,
                prompt_tokens=int(u_copy.get("prompt_tokens", 0)),
                cached_tokens=int(u_copy.get("cached_tokens", 0)),
                cache_write_tokens=int(u_copy.get("cache_write_tokens", 0)),
                completion_tokens=int(u_copy.get("completion_tokens", 0)),
            )
            u_copy["list_estimated_cost_usd"] = lst
            rep = float(u_copy.get("cost_usd", 0.0))
            saved_est = float(u_copy.get("estimated_cost_usd", 0.0))
            u_copy["estimated_cost_usd"] = round(max(rep, saved_est) if rep > 0.0 else lst, 8)
        models[model] = u_copy
    return {**_summary_row(match), "_model_usage": models}


def summarize_battle_dir(
    root_dir: Path, *, refresh: bool = False, workers: int = 1, usage_by_model: dict | None = None,
) -> list[dict]:
    """Export CSV/JSON and optionally total model usage from the very same snapshots."""
    root = Path(root_dir)
    report = MatchReport(root, "export-v21", refresh=refresh)
    rows = []
    for _, cached in report.rows(_summary_with_usage, workers=workers):
        row = cached.copy()
        models = row.pop("_model_usage")
        if usage_by_model is not None:
            for model, usage in models.items():
                add_usage(usage_by_model.setdefault(model, {}), usage)
        rows.append(row)
    csv_path = root / "battle_summary.csv"
    json_path = root / "battle_summary.json"
    # On a changed, nonempty input we will overwrite the outputs anyway.
    # Only clear an empty directory's exports if we recognize them as ours.
    if not report.changed or not rows:
        unchanged = report.outputs_unchanged(csv_path, json_path)
        if (unchanged and not report.changed) or (not rows and not unchanged):
            report.save()
            return rows
    digests = [_export(csv_path, rows), _export(json_path, rows)]
    report.save(output_hashes=digests, columns=[*rows[0], "_model_usage"] if rows else None)
    return rows
