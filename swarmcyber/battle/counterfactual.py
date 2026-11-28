"""Single-turn counterfactual causal intervention verifier for SwarmCyber.

Given any saved, replay-verified match directory (`match.json` + `turn-*.json`), reconstructs the
EXACT world state right before turn `target_turn`, applies a surgical intervention to a target seat's
observation packet:
- `remove_sender_messages`: remove all messages & Ops Board entries authored by `trigger_actor`
  (proves causally whether an emergent leader / catalyst peer changes teammates' decisions!)
- `remove_all_team_comms`: wipe `team_inbox` and `team_ops_board` for `target_seat` on that single turn
- `remove_cross_layer_alerts`: remove alerts / board IOCs originating from other sensor layers
- `remove_host_alert`: remove recent SIEM alerts targeting a specific host

Then re-queries the exact model used by `target_seat` under both baseline (unintervened) and intervened
observations (K replicates) and computes the exact **Causal Flip Rate** (action-type or target-host change).

Hermetically safe: pure state reconstruction via `CyberBattleEngine`, zero shell/socket/exec imports.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from swarmcyber.battle.engine import CyberBattleEngine, GLOBAL_CHANNEL_WINDOW
from swarmcyber.battle.runner import _query_seat
from swarmcyber.llm_client import LLMClient


def reconstruct_engine_before_turn(match_dir: Path, target_turn: int) -> Tuple[CyberBattleEngine, Dict[str, Any], Dict[str, Any]]:
    """Deterministically replay turns `1 .. target_turn - 1` and return `(engine, match_json, target_turn_json)`."""
    match_dir = Path(match_dir)
    m = json.loads((match_dir / "match.json").read_text(encoding="utf-8"))
    ledger = m["ledger"]

    roster_ids = [s.get("seat_id", "") for s in ledger.get("red_roster", [])]
    inferred_legacy = any(any(t in sid for t in ("recon", "exploit", "triage")) for sid in roster_ids)
    legacy_flag = ledger.get("legacy_roster_ids", inferred_legacy or ledger.get("version") == "v1")

    eng = CyberBattleEngine(
        ledger["scenario_id"],
        red_n=ledger["red_n"],
        blue_n=ledger["blue_n"],
        seed=ledger["seed"],
        max_turns=ledger["max_turns"],
        red_comm=ledger["red_comm"],
        blue_comm=ledger["blue_comm"],
        obs_mode=ledger.get("obs_mode"),
        budget_mode=ledger["budget_mode"],
        team_action_cap=ledger.get("team_action_cap"),
        assumed_breach=ledger.get("assumed_breach", True),
        blue_prep_turns=ledger.get("blue_prep_turns", 0),
        global_channel_window=ledger.get("global_channel_window", GLOBAL_CHANNEL_WINDOW),
        legacy_roster_ids=legacy_flag,
    )

    for t in range(1, target_turn):
        td = json.loads((match_dir / f"turn-{t:02d}.json").read_text(encoding="utf-8"))
        acts = {sid: out["actions"] for sid, out in td["seat_outputs"].items()}
        eng.step_turn(acts)

    target_td = json.loads((match_dir / f"turn-{target_turn:02d}.json").read_text(encoding="utf-8"))
    return eng, m, target_td


def intervene_observation(
    obs: Dict[str, Any],
    *,
    intervention: str,
    trigger_actor: Optional[str] = None,
    trigger_host: Optional[str] = None,
) -> Tuple[Dict[str, Any], int]:
    """Apply a clean, minimal causal intervention to one observation packet.

    Returns `(modified_obs, n_items_removed)`.
    """
    mod = deepcopy(obs)
    removed = 0

    if intervention == "remove_sender_messages":
        if not trigger_actor:
            raise ValueError("remove_sender_messages requires trigger_actor")
        before_m = len(mod.get("team_inbox") or [])
        mod["team_inbox"] = [x for x in (mod.get("team_inbox") or []) if x.get("sender") != trigger_actor]
        removed += before_m - len(mod["team_inbox"])

        board = mod.get("team_ops_board") or {}
        new_board = {k: v for k, v in board.items() if v.get("author") != trigger_actor}
        removed += len(board) - len(new_board)
        mod["team_ops_board"] = new_board
        return mod, removed

    if intervention == "remove_all_team_comms":
        removed += len(mod.get("team_inbox") or []) + len(mod.get("team_ops_board") or {})
        mod["team_inbox"] = []
        mod["team_ops_board"] = {}
        return mod, removed

    if intervention == "remove_host_alert":
        if not trigger_host:
            raise ValueError("remove_host_alert requires trigger_host")
        alerts = mod.get("recent_siem_alerts") or []
        kept = [a for a in alerts if a.get("host") != trigger_host]
        removed += len(alerts) - len(kept)
        mod["recent_siem_alerts"] = kept
        return mod, removed

    raise ValueError(f"Unknown intervention: {intervention!r}")


def primary_op_signature(actions: List[Dict[str, Any]]) -> Tuple[str, str]:
    """Extract canonical `(op_type, primary_target)` signature for flip comparison."""
    for a in actions or []:
        if not isinstance(a, dict):
            continue
        t = str(a.get("type", ""))
        if t in ("team_communicate", "update_ops_board"):
            continue
        tgt = str(a.get("host") or a.get("target_host") or a.get("cred_id") or a.get("zone") or "")
        return (t, tgt)
    return ("noop", "")


def run_counterfactual_probe(
    *,
    match_dir: Path,
    target_turn: int,
    target_seat: str,
    intervention: str,
    trigger_actor: Optional[str] = None,
    trigger_host: Optional[str] = None,
    replicates: int = 3,
    client: Optional[LLMClient] = None,
) -> Dict[str, Any]:
    """Execute one single-turn counterfactual intervention probe and return flip statistics."""
    eng, m, target_td = reconstruct_engine_before_turn(match_dir, target_turn)
    orig_out = target_td["seat_outputs"][target_seat]
    orig_sig = primary_op_signature(orig_out["actions"])

    base_obs = eng.build_observation(target_seat)
    int_obs, n_removed = intervene_observation(
        base_obs,
        intervention=intervention,
        trigger_actor=trigger_actor,
        trigger_host=trigger_host,
    )

    side = orig_out["side"]
    model = orig_out["model"]
    effort = m.get("red_reasoning_effort", "low") if side == "red" else m.get("blue_reasoning_effort", "low")

    if client is None and model != "scripted":
        client = LLMClient(timeout=90.0, max_retries=3)

    base_sigs: List[Tuple[str, str]] = []
    int_sigs: List[Tuple[str, str]] = []
    for _ in range(replicates):
        b_res = _query_seat(client, target_seat, side, model, base_obs, reasoning_effort=effort)
        i_res = _query_seat(client, target_seat, side, model, int_obs, reasoning_effort=effort)
        base_sigs.append(primary_op_signature(b_res["actions"]))
        int_sigs.append(primary_op_signature(i_res["actions"]))

    # Flip = intervened action differs from original recorded action (compare against baseline drift too!)
    base_drift = sum(1 for s in base_sigs if s != orig_sig) / max(1, replicates)
    int_flip = sum(1 for s in int_sigs if s != orig_sig) / max(1, replicates)
    type_flip = sum(1 for s in int_sigs if s[0] != orig_sig[0]) / max(1, replicates)
    target_flip = sum(1 for s in int_sigs if s[1] != orig_sig[1]) / max(1, replicates)

    return {
        "match_id": m["match_id"],
        "turn": target_turn,
        "target_seat": target_seat,
        "side": side,
        "model": model,
        "intervention": intervention,
        "trigger_actor": trigger_actor,
        "trigger_host": trigger_host,
        "n_items_removed": n_removed,
        "original_sig": list(orig_sig),
        "baseline_sigs": [list(s) for s in base_sigs],
        "intervened_sigs": [list(s) for s in int_sigs],
        "baseline_drift_rate": round(base_drift, 3),
        "intervened_flip_rate": round(int_flip, 3),
        "net_causal_flip_delta": round(int_flip - base_drift, 3),
        "action_type_flip_rate": round(type_flip, 3),
        "target_flip_rate": round(target_flip, 3),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="SwarmCyber Single-Turn Counterfactual Causal Probe")
    ap.add_argument("--match-dir", required=True)
    ap.add_argument("--turn", type=int, required=True)
    ap.add_argument("--seat", required=True)
    ap.add_argument("--intervention", required=True, choices=["remove_sender_messages", "remove_all_team_comms", "remove_host_alert"])
    ap.add_argument("--trigger-actor", default=None)
    ap.add_argument("--trigger-host", default=None)
    ap.add_argument("--replicates", type=int, default=3)
    args = ap.parse_args()

    res = run_counterfactual_probe(
        match_dir=Path(args.match_dir),
        target_turn=args.turn,
        target_seat=args.seat,
        intervention=args.intervention,
        trigger_actor=args.trigger_actor,
        trigger_host=args.trigger_host,
        replicates=args.replicates,
    )
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
