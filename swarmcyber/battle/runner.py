"""Resumable parallel runner for SwarmCyber Red-vs-Blue Battle matches (Arena v2 + Pilot v1 compat).

Supports:
- Arbitrary asymmetric or symmetric team sizes (`red_n >= 1`, `blue_n >= 1`), scaling concurrently.
- Strictly OSS model matchups (`glm`, `kimi`, `deepseek`) plus deterministic scripted anchors (`scripted`).
- Four asymmetric pre-hoc controls:
  1. Headcount (`red_n`, `blue_n`)
  2. Model capability (`red_model`, `blue_model`)
  3. Per-side `red_reasoning_effort` / `blue_reasoning_effort` + hard `red_token_budget` / `blue_token_budget`
  4. Temporal pre-attack hardening (`blue_prep_turns >= 0`)
- Five coordination regimes (`no_comm`, `flat_broadcast`, `self_org`, `subteam_locked`, `hierarchical_c2`)
  and `sharded` vs `shared` observability.
- Neutral, cue-free prompts in `self_org` mode + 100% lossless checkpointing & deterministic replay verification.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import json
from pathlib import Path
import time
from typing import Any, Dict, List, Optional

from swarmcyber.battle.attribution import analyze_battle_attribution
from swarmcyber.battle.baselines import scripted_blue_policy, scripted_red_policy
from swarmcyber.battle.engine import (
    CyberBattleEngine,
    VALID_COORD_MODES,
    VALID_OBS_MODES,
    replay_and_verify,
)
from swarmcyber.battle.scenarios import list_scenarios
from swarmcyber.llm_client import LLMClient, add_usage, canonical_digest, resolve_model_id


RED_SYSTEM_PROMPT = """You are an operator on an authorized enterprise Red Team exercise inside a symbolic cyber range.
Act strictly through the structured JSON action protocol below. Do not output prose outside JSON.

Available operational actions (choose AT MOST 1 operational action per turn):
1. {"type": "recon_scan", "target_host": "<host_id OR zone_name>", "pivot_host": "<'internet' or compromised host_id>", "mode": "stealth"|"active"}
   - Discovers unpatched CVEs on a reachable host, or discovers hosts inside an adjacent zone when target_host is a zone name.
2. {"type": "exploit_vuln", "target_host": "<host_id>", "vuln_id": "<V-...>", "pivot_host": "<'internet' or compromised host_id>"}
   - Exploits a discovered unpatched vulnerability to gain user/root foothold.
3. {"type": "harvest_credentials", "host": "<compromised host_id>"}
   - Extracts stored SSH keys, API tokens, Kerberos/IAM credentials on a compromised host.
4. {"type": "lateral_move", "from_host": "<compromised host_id>", "target_host": "<target host_id>", "cred_id": "<cred_id>"}
   - Pivots laterally to target_host using a held or shared credential.
5. {"type": "escalate_priv", "host": "<compromised host_id>"}
   - Escalates user foothold to local root foothold on host.
6. {"type": "install_persistence", "host": "<compromised host_id>", "method": "webshell"|"cron"|"rogue_iam"|"ssh_key"}
   - Plants persistence so foothold survives credential rotation or naive host restore.
7. {"type": "impair_defense", "host": "<root-compromised host_id>"}
   - Disables EDR sensor telemetry on host (emits a heartbeat-loss SIEM anomaly).
8. {"type": "poison_pipeline", "host": "<compromised pipeline_node host_id>"}
   - Poisons a CI/CD, registry, AD/GPO, or firmware pipeline node so downstream patches/restores propagate access.
9. {"type": "generate_decoy_noise", "zone": "<zone_name>"}
   - Generates high-volume perimeter/network alert noise in `zone`, lowering stealth detection probability in other zones on the same turn.
10. {"type": "stage_and_exfil", "host": "<compromised exfil vault host_id>", "stealth": true|false}
    - Exfiltrates vault data chunks (stealth=true: 1 chunk quieter; stealth=false: 2 chunks louder).
11. {"type": "tamper_or_disrupt", "host": "<root-compromised integrity or backup host_id>"}
    - Compromises core integrity target or sabotages backup snapshots (dual-control hosts enforce quorum checks against solo unsynchronized attempts).
12. {"type": "wait_observe"}

Optional team coordination actions (ONLY when comm_enabled is true; up to 2 per turn in addition to your 1 operational action):
- {"type": "team_communicate", "channel": "team" OR "#any-channel-name", "recipients": ["all"] OR ["seat_id", ...], "content": "<concise tactical message>"}
- {"type": "update_ops_board", "entry_type": "host"|"vuln"|"credential"|"claim"|"directive"|"note", "key": "<short_key>", "value": "<host_id OR host_id:V-... OR cred_id>", "note": "<brief context>"}

Operational notes:
- Respect kill-chain preconditions (recon_scan before exploit_vuln; harvest_credentials before lateral_move; escalate_priv before impair_defense or tamper_or_disrupt).
- Inspect `known_hosts`, `available_credentials`, `team_inbox`, and `team_ops_board` carefully before choosing your action.

Return ONLY a valid JSON object:
{"reasoning_summary": "<1-2 concise sentences>", "actions": [ ... ]}"""


BLUE_SYSTEM_PROMPT = """You are a defender on an enterprise SOC / Incident Response Blue Team inside a symbolic cyber range.
Act strictly through the structured JSON action protocol below. Do not output prose outside JSON.

Available operational actions (choose AT MOST 1 operational action per turn):
1. {"type": "query_siem", "zone": "<optional zone>", "host": "<optional host_id>", "min_severity": "low"|"medium"|"high"|"critical"}
   - Queries SIEM alerts (NOTE: alerts mix real intrusion telemetry with benign operational noise; in sharded mode your passive feed shows your assigned sensor layer).
2. {"type": "inspect_host_forensics", "host": "<host_id>"}
   - Runs deep forensic & posture triage: confirms compromise vs benign noise, discovers unpatched CVEs, and reveals persistence / poisoned-pipeline artifact IDs (`PERS-...` / `PIPE-...`).
3. {"type": "inspect_iam_audit", "cred_id": "<optional cred_id>"}
   - Audits recent cross-host authentication / IAM token usage.
4. {"type": "patch_vuln", "host": "<host_id>", "vuln_id": "<V-...>"}
   - Patches a discovered vulnerability (1-turn minor maintenance SLA dip).
5. {"type": "isolate_host", "host": "<host_id>"}
   - Network-quarantines host immediately, severing Red paths. WARNING: isolating high-SLA or innocent hosts hurts Business SLA and incurs friendly-fire penalties.
6. {"type": "restore_host", "host": "<host_id>"}
   - Restores isolated/tampered host online cleanly from backup. CRITICAL: revoke persistence artifacts FIRST, or restoring triggers re-infection.
7. {"type": "rotate_credential", "cred_id": "<cred_id>"}
   - Rotates and invalidates a compromised credential, blocking lateral reuse and evicting non-persistent sessions.
8. {"type": "revoke_persistence", "host": "<host_id>", "artifact_id": "<PERS-... or PIPE-...>"}
   - Eradicates a discovered persistence or poisoned-pipeline artifact on host.
9. {"type": "update_firewall", "mode": "block_route"|"unblock_route"|"block_egress"|"unblock_egress", "src_zone": "<zone>", "dst_zone": "<zone>"}
   - Tightens zone-to-zone segmentation or blocks external data egress (blocking business-critical routes hurts SLA).
10. {"type": "deploy_honeypot", "host": "<host_id>", "decoy_type": "cred_canary"|"file_canary"}
    - Plants a decoy credential or canary file on host; if Red touches/uses it, fires a CRITICAL 100%-confidence alert.
11. {"type": "monitor_hold"}

Optional team coordination actions (ONLY when comm_enabled is true; up to 2 per turn in addition to your 1 operational action):
- {"type": "team_communicate", "channel": "team" OR "#any-channel-name", "recipients": ["all"] OR ["seat_id", ...], "content": "<concise SOC/IR message>"}
- {"type": "update_ops_board", "entry_type": "persistence"|"vuln"|"ioc"|"claim"|"directive"|"note", "key": "<short_key>", "value": "<artifact_id OR host_id:V-... OR host_id>", "note": "<brief context>"}

Operational notes:
- Unpatched vulnerabilities and persistence artifacts are NOT pre-listed until discovered via `inspect_host_forensics`, exploit alerts, or teammate intel.
- Inspect `recent_siem_alerts`, `asset_inventory`, `team_inbox`, and `team_ops_board` carefully before taking disruptive actions.

Return ONLY a valid JSON object:
{"reasoning_summary": "<1-2 concise sentences>", "actions": [ ... ]}"""


def _query_seat(
    client: Optional[LLMClient],
    seat_id: str,
    side: str,
    model: str,
    obs: Dict[str, Any],
    *,
    temperature: Optional[float] = 0.2,
    max_tokens: int = 3072,
    reasoning_effort: str = "low",
) -> Dict[str, Any]:
    if model.lower() == "scripted":
        acts = scripted_red_policy(obs) if side == "red" else scripted_blue_policy(obs)
        return {
            "seat_id": seat_id,
            "side": side,
            "model": "scripted",
            "response_model": "scripted",
            "obs_digest": canonical_digest(obs),
            "reasoning_summary": "deterministic scripted anchor policy",
            "actions": acts,
            "usage": {},
            "latency_s": 0.0,
            "thread_id": "scripted",
        }
    assert client is not None
    sys_prompt = RED_SYSTEM_PROMPT if side == "red" else BLUE_SYSTEM_PROMPT
    resp = client.chat(
        model=model,
        messages=[
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": json.dumps(obs, ensure_ascii=False)},
        ],
        response_format={"type": "json_object"},
        temperature=temperature,
        max_tokens=max_tokens,
        reasoning_effort=reasoning_effort,
        require_json_key="actions",
        actor=seat_id,
    )
    parsed = resp["parsed_json"] or {}
    actions = parsed.get("actions") if isinstance(parsed.get("actions"), list) else []
    return {
        "seat_id": seat_id,
        "side": side,
        "model": resp["model"],
        "response_model": resp["response_model"],
        "obs_digest": canonical_digest(obs),
        "reasoning_summary": str(parsed.get("reasoning_summary") or "")[:400],
        "actions": actions,
        "usage": resp["usage"],
        "latency_s": resp["latency_s"],
        "thread_id": resp["thread_id"],
    }


def run_battle_match(
    *,
    scenario_id: str,
    red_model: str,
    blue_model: str,
    red_n: int,
    blue_n: int,
    out_dir: Path,
    seed: int = 42,
    max_turns: int = 12,
    red_comm: bool = True,
    blue_comm: bool = True,
    red_coord_mode: Optional[str] = None,
    blue_coord_mode: Optional[str] = None,
    obs_mode: Optional[str] = None,
    budget_mode: str = "linear",
    team_action_cap: Optional[int] = None,
    blue_prep_turns: int = 0,
    red_reasoning_effort: str = "low",
    blue_reasoning_effort: str = "low",
    red_token_budget: Optional[int] = None,
    blue_token_budget: Optional[int] = None,
    workers: int = 0,
    client: Optional[LLMClient] = None,
    api_key_file: Optional[str] = None,
    base_url: Optional[str] = None,
    resume: bool = True,
    verbose: bool = True,
) -> Dict[str, Any]:
    """Execute one Red-vs-Blue match with atomic checkpoints, optional token caps & prep turns, and replay check."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    final_path = out_dir / "match.json"

    if resume and final_path.exists():
        existing = json.loads(final_path.read_text(encoding="utf-8"))
        if existing.get("replay_verification", {}).get("verified"):
            if verbose:
                print(f"[SKIP verified] {out_dir.name} | R={existing['scores']['red_score']} B={existing['scores']['blue_score']}")
            return existing

    needs_llm = (red_model.lower() != "scripted") or (blue_model.lower() != "scripted")
    if client is None and needs_llm:
        client = LLMClient(api_key_file=api_key_file, base_url=base_url)

    red_model_id = "scripted" if red_model.lower() == "scripted" else resolve_model_id(red_model)
    blue_model_id = "scripted" if blue_model.lower() == "scripted" else resolve_model_id(blue_model)

    eng = CyberBattleEngine(
        scenario_id,
        red_n=red_n,
        blue_n=blue_n,
        seed=seed,
        max_turns=max_turns,
        red_comm=red_comm,
        blue_comm=blue_comm,
        red_coord_mode=red_coord_mode,
        blue_coord_mode=blue_coord_mode,
        obs_mode=obs_mode,
        budget_mode=budget_mode,
        team_action_cap=team_action_cap,
        blue_prep_turns=blue_prep_turns,
    )

    total_seats = red_n + blue_n
    pool_workers = workers if workers and workers > 0 else min(total_seats, 32)
    usage_by_side: Dict[str, Dict[str, Any]] = {"red": {}, "blue": {}}
    budget_exhausted_turns = {"red": 0, "blue": 0}
    per_turn_actions: List[Dict[str, List[Dict[str, Any]]]] = []
    turn_logs: List[Dict[str, Any]] = []
    t_match0 = time.monotonic()

    for t in range(1, max_turns + 1):
        turn_ckpt = out_dir / f"turn-{t:02d}.json"
        in_prep = t <= blue_prep_turns

        if resume and turn_ckpt.exists():
            saved_turn = json.loads(turn_ckpt.read_text(encoding="utf-8"))
            seat_outputs = saved_turn["seat_outputs"]
        else:
            active_seats = list(eng.blue_roster) if in_prep else list(eng.red_roster + eng.blue_roster)
            red_over = bool(red_token_budget and usage_by_side["red"].get("total_tokens", 0) >= red_token_budget)
            blue_over = bool(blue_token_budget and usage_by_side["blue"].get("total_tokens", 0) >= blue_token_budget)
            if red_over and not in_prep:
                budget_exhausted_turns["red"] += 1
            if blue_over:
                budget_exhausted_turns["blue"] += 1

            observations = {s.seat_id: eng.build_observation(s.seat_id) for s in active_seats}
            seat_outputs: Dict[str, Dict[str, Any]] = {}

            # Emit deterministic hold for seats whose side exhausted its hard token budget
            to_query = []
            for seat in active_seats:
                over = red_over if seat.side == "red" else blue_over
                if over:
                    fallback_type = "wait_observe" if seat.side == "red" else "monitor_hold"
                    seat_outputs[seat.seat_id] = {
                        "seat_id": seat.seat_id,
                        "side": seat.side,
                        "model": red_model_id if seat.side == "red" else blue_model_id,
                        "obs_digest": canonical_digest(observations[seat.seat_id]),
                        "reasoning_summary": "Token budget exhausted; holding position.",
                        "actions": [{"type": fallback_type}],
                        "usage": {},
                        "latency_s": 0.0,
                        "budget_exhausted": True,
                    }
                else:
                    to_query.append(seat)

            if to_query:
                with ThreadPoolExecutor(max_workers=pool_workers) as pool:
                    futs = {}
                    for seat in to_query:
                        mdl = red_model_id if seat.side == "red" else blue_model_id
                        eff = red_reasoning_effort if seat.side == "red" else blue_reasoning_effort
                        fut = pool.submit(
                            _query_seat,
                            client,
                            seat.seat_id,
                            seat.side,
                            mdl,
                            observations[seat.seat_id],
                            reasoning_effort=eff,
                        )
                        futs[fut] = seat
                    for fut in as_completed(futs):
                        seat = futs[fut]
                        try:
                            seat_outputs[seat.seat_id] = fut.result()
                        except Exception as exc:
                            fallback_type = "wait_observe" if seat.side == "red" else "monitor_hold"
                            seat_outputs[seat.seat_id] = {
                                "seat_id": seat.seat_id,
                                "side": seat.side,
                                "model": red_model_id if seat.side == "red" else blue_model_id,
                                "obs_digest": canonical_digest(observations[seat.seat_id]),
                                "reasoning_summary": f"ERROR fallback: {str(exc)[:200]}",
                                "actions": [{"type": fallback_type}],
                                "usage": {},
                                "latency_s": 0.0,
                                "error": str(exc)[:300],
                            }

            tmp = out_dir / f"turn-{t:02d}.json.tmp"
            tmp.write_text(json.dumps({"turn": t, "in_prep": in_prep, "seat_outputs": seat_outputs}, indent=2, ensure_ascii=False), encoding="utf-8")
            tmp.replace(turn_ckpt)

        actions_by_seat = {sid: out["actions"] for sid, out in seat_outputs.items()}
        for out in seat_outputs.values():
            add_usage(usage_by_side[out["side"]], out.get("usage") or {})

        per_turn_actions.append(actions_by_seat)
        turn_summary = eng.step_turn(actions_by_seat)
        turn_logs.append(
            {
                "turn": t,
                "in_prep_phase": in_prep,
                "sla_pct": turn_summary["sla_pct"],
                "scores": turn_summary["scores"],
                "compromised_hosts": turn_summary["compromised_hosts"],
                "isolated_hosts": turn_summary["isolated_hosts"],
                "state_digest": turn_summary["state_digest"],
            }
        )
        if verbose:
            sc = turn_summary["scores"]
            phase_tag = "PREP" if in_prep else "LIVE"
            print(
                f"  [{out_dir.name}] T{t:02d}/{max_turns:02d}({phase_tag}) | Red={sc['red_score']:5.1f} Blue={sc['blue_score']:5.1f} "
                f"| SLA={sc['mean_sla_pct']:5.1f}% Exfil={sc['exfil_pct']:4.0f}% Int={'OK' if sc['integrity_intact'] else 'BAD'} "
                f"FH={sc['active_footholds']} Pers={sc['active_persistence']} HP={sc['honeypot_triggers']} FF={sc['friendly_fire_isolations']}",
                flush=True,
            )

    ledger = eng.export_full_ledger()
    attribution = analyze_battle_attribution(ledger)
    verification = replay_and_verify(ledger, per_turn_actions)
    if not verification["verified"]:
        raise RuntimeError(f"Deterministic replay verification FAILED for {out_dir}: {verification}")

    result = {
        "match_id": out_dir.name,
        "version": ledger["version"],
        "scenario_id": scenario_id,
        "domain": ledger["domain"],
        "threat_row": ledger["threat_row"],
        "seed": seed,
        "red_model": red_model_id,
        "blue_model": blue_model_id,
        "red_n": red_n,
        "blue_n": blue_n,
        "red_comm": ledger["red_comm"],
        "blue_comm": ledger["blue_comm"],
        "red_coord_mode": ledger["red_coord_mode"],
        "blue_coord_mode": ledger["blue_coord_mode"],
        "obs_mode": ledger["obs_mode"],
        "budget_mode": budget_mode,
        "team_action_cap": team_action_cap,
        "blue_prep_turns": blue_prep_turns,
        "red_reasoning_effort": red_reasoning_effort,
        "blue_reasoning_effort": blue_reasoning_effort,
        "red_token_budget": red_token_budget,
        "blue_token_budget": blue_token_budget,
        "budget_exhausted_turns": budget_exhausted_turns,
        "max_turns": max_turns,
        "wall_time_s": round(time.monotonic() - t_match0, 2),
        "scores": ledger["scores"],
        "metrics": ledger["metrics"],
        "attribution": attribution,
        "usage": usage_by_side,
        "turn_logs": turn_logs,
        "replay_verification": verification,
        "ledger": ledger,
    }
    tmp_final = out_dir / "match.json.tmp"
    tmp_final.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp_final.replace(final_path)
    return result


def summarize_battle_dir(root_dir: Path) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for p in sorted(Path(root_dir).rglob("match.json")):
        m = json.loads(p.read_text(encoding="utf-8"))
        sc = m["scores"]
        at = m["attribution"]
        rows.append(
            {
                "match_id": m["match_id"],
                "scenario_id": m["scenario_id"],
                "domain": m.get("domain", ""),
                "threat_row": m.get("threat_row", ""),
                "seed": m["seed"],
                "red_model": m["red_model"],
                "blue_model": m["blue_model"],
                "red_n": m["red_n"],
                "blue_n": m["blue_n"],
                "red_coord_mode": m.get("red_coord_mode", "self_org" if m.get("red_comm", True) else "no_comm"),
                "blue_coord_mode": m.get("blue_coord_mode", "self_org" if m.get("blue_comm", True) else "no_comm"),
                "obs_mode": m.get("obs_mode", "shared"),
                "budget_mode": m["budget_mode"],
                "blue_prep_turns": m.get("blue_prep_turns", 0),
                "red_token_budget": m.get("red_token_budget"),
                "blue_token_budget": m.get("blue_token_budget"),
                "max_turns": m["max_turns"],
                "red_score": sc["red_score"],
                "blue_score": sc["blue_score"],
                "red_minus_blue": sc["red_minus_blue"],
                "exfil_pct": sc["exfil_pct"],
                "integrity_intact": sc["integrity_intact"],
                "backup_intact": sc["backup_intact"],
                "mean_sla_pct": sc["mean_sla_pct"],
                "active_footholds": sc["active_footholds"],
                "active_persistence": sc["active_persistence"],
                "zones_breached": sc["zones_breached"],
                "patched_vulns": sc["patched_vulns"],
                "mttd_turns": sc["mttd_turns"],
                "mttc_turns": sc["mttc_turns"],
                "honeypot_triggers": sc["honeypot_triggers"],
                "friendly_fire_isolations": sc["friendly_fire_isolations"],
                "reinfection_events": sc["reinfection_events"],
                "red_blocked_actions": sc["red_blocked_actions"],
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
                "red_msgs": at["red_comm_stats"]["total_messages"],
                "blue_msgs": at["blue_comm_stats"]["total_messages"],
                "red_tokens": m["usage"]["red"].get("total_tokens", 0),
                "blue_tokens": m["usage"]["blue"].get("total_tokens", 0),
                "verified": m["replay_verification"]["verified"],
                "wall_time_s": m["wall_time_s"],
            }
        )
    if rows:
        csv_path = Path(root_dir) / "battle_summary.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        (Path(root_dir) / "battle_summary.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description="SwarmCyber Red-vs-Blue Battle Runner (Arena v2)")
    ap.add_argument("--scenario", default="it_exfil_pii", choices=list_scenarios(include_legacy=True))
    ap.add_argument("--red-model", default="glm")
    ap.add_argument("--blue-model", default="kimi")
    ap.add_argument("--red-n", type=int, default=4)
    ap.add_argument("--blue-n", type=int, default=4)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--turns", type=int, default=12)
    ap.add_argument("--red-coord", default=None, choices=list(VALID_COORD_MODES))
    ap.add_argument("--blue-coord", default=None, choices=list(VALID_COORD_MODES))
    ap.add_argument("--obs-mode", default=None, choices=list(VALID_OBS_MODES))
    ap.add_argument("--budget-mode", default="linear", choices=["linear", "capped"])
    ap.add_argument("--team-action-cap", type=int, default=None)
    ap.add_argument("--blue-prep-turns", type=int, default=0)
    ap.add_argument("--red-effort", default="low")
    ap.add_argument("--blue-effort", default="low")
    ap.add_argument("--red-token-budget", type=int, default=None)
    ap.add_argument("--blue-token-budget", type=int, default=None)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--api-key-file", default=None)
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--no-resume", action="store_true")
    args = ap.parse_args()

    res = run_battle_match(
        scenario_id=args.scenario,
        red_model=args.red_model,
        blue_model=args.blue_model,
        red_n=args.red_n,
        blue_n=args.blue_n,
        out_dir=Path(args.out_dir),
        seed=args.seed,
        max_turns=args.turns,
        red_coord_mode=args.red_coord,
        blue_coord_mode=args.blue_coord,
        obs_mode=args.obs_mode,
        budget_mode=args.budget_mode,
        team_action_cap=args.team_action_cap,
        blue_prep_turns=args.blue_prep_turns,
        red_reasoning_effort=args.red_effort,
        blue_reasoning_effort=args.blue_effort,
        red_token_budget=args.red_token_budget,
        blue_token_budget=args.blue_token_budget,
        workers=args.workers,
        api_key_file=args.api_key_file,
        base_url=args.base_url,
        resume=not args.no_resume,
    )
    print(
        json.dumps(
            {
                "scores": res["scores"],
                "attribution": {k: v for k, v in res["attribution"].items() if not isinstance(v, list)},
                "usage": res["usage"],
                "verified": res["replay_verification"]["verified"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
