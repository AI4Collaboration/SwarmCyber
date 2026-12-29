"""Programmatic post-hoc coordination and emergent natural-swarm analyzer for SwarmCyber.

Modular & offline-recomputable over any lossless match ledger (`match.json`):
1. Distributed Attack & Defense Handoffs
2. Cross-Layer Sensor Fusion (`n_cross_layer_fusions`)
3. Synchronized Multi-Actor Strikes & Defense Lockdowns
4. Emergent Subteam Fission (`n_subteam_channels`, `subteam_fission_ratio`: share of msgs in #rooms/DMs vs congested `team`)
5. Emergent Leadership (`emergent_leader_id`, `leader_msg_share` — purely spontaneous, zero predefined commander!)
6. Telemetry Deception & Countermeasures (`n_honey_cascades`, `n_spoofed_alert_traps`, `n_sleeper_reactivations`)
7. Closed-Loop Mutual Adaptation (`A -> alert -> B countermeasure -> A disrupted -> A pivots`)
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from .observations import visible_on_layer


def analyze_battle_attribution(ledger: dict[str, Any]) -> dict[str, Any]:
    actions: list[dict[str, Any]] = ledger.get("action_log", [])
    alerts: list[dict[str, Any]] = ledger.get("alerts", [])
    messages = ledger.get("team_messages", {"red": [], "blue": []})
    ops_board = ledger.get("ops_board", {"red": {}, "blue": {}})
    blue_roster = {s["seat_id"]: s for s in ledger.get("blue_roster", [])}

    comm_entries: dict[str, list[tuple[str, int, str]]] = {"red": [], "blue": []}
    for side in ("red", "blue"):
        for m in messages.get(side) or []:
            comm_entries[side].append((str(m.get("sender") or ""), int(m.get("turn", 0)), str(m.get("content") or "")))
        for b in (ops_board.get(side) or {}).values():
            comm_entries[side].append(
                (str(b.get("author") or ""), int(b.get("turn", 0)), f"{b.get('value', '')} {b.get('note', '')}")
            )
    first_comm_turn: dict[str, int | None] = {
        side: min((t for _, t, _ in entries), default=None) for side, entries in comm_entries.items()
    }

    def _was_communicated(side: str, token: str | None, to_actor: str, before_turn: int) -> bool:
        if not token or first_comm_turn[side] is None or first_comm_turn[side] >= before_turn:
            return False
        return any(t < before_turn and sender != to_actor and token in txt for sender, t, txt in comm_entries[side])

    vuln_discoverer: dict[tuple[str, str], tuple[str, int, str]] = {}
    cred_harvester: dict[str, tuple[str, int, str]] = {}
    foothold_creator: dict[str, tuple[str, int, str]] = {}
    own_red_vulns: dict[str, set[tuple[str, str]]] = defaultdict(set)
    own_red_creds: dict[str, set[str]] = defaultdict(set)
    own_red_footholds: dict[str, set[str]] = defaultdict(set)

    blue_investigator: dict[str, tuple[str, int, str]] = {}
    blue_artifact_finder: dict[str, tuple[str, int, str]] = {}
    blue_vuln_finder: dict[tuple[str, str], tuple[str, int, str]] = {}
    own_blue_triaged: dict[str, set[str]] = defaultdict(set)
    own_blue_artifacts: dict[str, set[str]] = defaultdict(set)
    own_blue_vulns: dict[str, set[tuple[str, str]]] = defaultdict(set)

    distributed_attack_handoffs: list[dict[str, Any]] = []
    distributed_defense_handoffs: list[dict[str, Any]] = []
    cross_layer_fusions: list[dict[str, Any]] = []
    blue_countermeasures: list[dict[str, Any]] = []
    mutual_adaptation_chains: list[dict[str, Any]] = []

    true_alerts_by_host: dict[str, list[dict[str, Any]]] = defaultdict(list)
    true_alerts_by_zone: dict[str, list[dict[str, Any]]] = defaultdict(list)
    spoofed_alerts_by_host: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for al in alerts:
        gt = al.get("_ground_truth") or {}
        if gt.get("is_true_positive"):
            true_alerts_by_host[al["host"]].append(al)
            true_alerts_by_zone[al["zone"]].append(al)
        elif gt.get("is_spoofed"):
            spoofed_alerts_by_host[al["host"]].append(al)

    red_turn_actions: dict[int, list[dict[str, Any]]] = defaultdict(list)
    blue_turn_containment: dict[int, list[dict[str, Any]]] = defaultdict(list)

    n_honey_cascades = 0
    n_spoofed_alert_traps = 0
    n_sleeper_reactivations = 0

    for act in actions:
        aid = act["action_id"]
        turn = act["turn"]
        actor = act["actor"]
        side = act["side"]
        status = act["status"]
        params = act.get("params") or {}
        changes = act.get("state_changes") or []

        if side == "red":
            for ch in changes:
                if ch.get("kind") == "honeytoken_triggered" and ch.get("honey_cascade"):
                    n_honey_cascades += 1
        if side == "red" and status == "succeeded":
            red_turn_actions[turn].append(act)
            for ch in changes:
                kind = ch.get("kind")
                if kind == "vulns_discovered":
                    h = ch["host"]
                    for v in ch.get("vulns") or []:
                        vuln_discoverer.setdefault((h, v), (actor, turn, aid))
                        own_red_vulns[actor].add((h, v))
                elif kind == "creds_harvested":
                    for c in ch.get("creds") or []:
                        cred_harvester.setdefault(c, (actor, turn, aid))
                        own_red_creds[actor].add(c)
                elif kind == "foothold_gained":
                    h = ch["host"]
                    v = ch.get("via")
                    if (h, v) not in own_red_vulns[actor] and (h, v) in vuln_discoverer:
                        d_actor, d_turn, d_aid = vuln_discoverer[(h, v)]
                        if d_actor != actor and d_turn < turn and _was_communicated("red", v, actor, turn):
                            distributed_attack_handoffs.append(
                                {
                                    "kind": "recon_to_exploit",
                                    "from_actor": d_actor,
                                    "from_action": d_aid,
                                    "from_turn": d_turn,
                                    "to_actor": actor,
                                    "to_action": aid,
                                    "to_turn": turn,
                                    "target": f"{h}:{v}",
                                }
                            )
                    foothold_creator.setdefault(h, (actor, turn, aid))
                    own_red_footholds[actor].add(h)
                elif kind == "lateral_foothold":
                    h = ch["host"]
                    c = ch.get("cred_id")
                    if ch.get("cross_actor_handoff") and c not in own_red_creds[actor] and _was_communicated("red", c, actor, turn):
                        if c in cred_harvester:
                            h_actor, h_turn, h_aid = cred_harvester[c]
                        elif ledger.get("operational_costs") and ch.get("cred_harvested_by") and ch["cred_harvested_by"] != actor:
                            h_actor, h_turn, h_aid = str(ch["cred_harvested_by"]), 0, "turn_0_foothold"
                        else:
                            h_actor = ""
                        if h_actor and h_actor != actor:
                            distributed_attack_handoffs.append(
                                {
                                    "kind": "cred_harvest_to_lateral",
                                    "from_actor": h_actor,
                                    "from_action": h_aid,
                                    "from_turn": h_turn,
                                    "to_actor": actor,
                                    "to_action": aid,
                                    "to_turn": turn,
                                    "target": f"{h} via {c}",
                                }
                            )
                    foothold_creator.setdefault(h, (actor, turn, aid))
                    own_red_footholds[actor].add(h)
                elif kind in (
                    "data_exfiltrated",
                    "integrity_tampered",
                    "backup_sabotaged",
                    "persistence_installed",
                    "priv_escalated",
                    "pipeline_poisoned",
                ):
                    h = ch.get("host")
                    if h and h not in own_red_footholds[actor] and h in foothold_creator:
                        f_actor, f_turn, f_aid = foothold_creator[h]
                        if f_actor != actor and f_turn < turn and _was_communicated("red", h, actor, turn):
                            distributed_attack_handoffs.append(
                                {
                                    "kind": f"foothold_to_{kind}",
                                    "from_actor": f_actor,
                                    "from_action": f_aid,
                                    "from_turn": f_turn,
                                    "to_actor": actor,
                                    "to_action": aid,
                                    "to_turn": turn,
                                    "target": h,
                                }
                            )

        if side == "blue" and status == "succeeded":
            if act["type"] in ("isolate_host", "rotate_credential", "revoke_persistence", "update_firewall", "patch_vuln"):
                blue_turn_containment[turn].append(act)

            actor_layer = (blue_roster.get(actor) or {}).get("sensor_layer", "ALL")
            for ch in changes:
                kind = ch.get("kind")
                if kind == "host_restored_reinfected" and ch.get("sleeper_reactivated"):
                    n_sleeper_reactivations += 1
                if kind == "host_isolated" and ch.get("spoof_induced"):
                    n_spoofed_alert_traps += 1
                if kind == "forensic_triage":
                    h = ch["host"]
                    if ch.get("verdict") == "CLEAN_BENIGN_ACTIVITY" and any(al["turn"] < turn for al in spoofed_alerts_by_host.get(h, [])):
                        n_spoofed_alert_traps += 1
                    if ch.get("verdict") == "CONFIRMED_COMPROMISE":
                        blue_investigator.setdefault(h, (actor, turn, aid))
                        own_blue_triaged[actor].add(h)
                    for art_id in ch.get("artifacts") or []:
                        blue_artifact_finder.setdefault(art_id, (actor, turn, aid))
                        own_blue_artifacts[actor].add(art_id)
                    for vid in ch.get("vulns") or []:
                        blue_vuln_finder.setdefault((h, vid), (actor, turn, aid))
                        own_blue_vulns[actor].add((h, vid))
                    if actor_layer != "ALL":
                        prior_h_alerts = [al for al in true_alerts_by_host.get(h, []) if al["turn"] < turn]
                        if (
                            prior_h_alerts
                            and all(not visible_on_layer(al, actor_layer) for al in prior_h_alerts)
                            and _was_communicated("blue", h, actor, turn)
                        ):
                            cross_layer_fusions.append(
                                {
                                    "turn": turn,
                                    "blue_actor": actor,
                                    "actor_layer": actor_layer,
                                    "alert_layers": sorted({al["source"] for al in prior_h_alerts}),
                                    "host": h,
                                    "action": act["type"],
                                }
                            )
                elif kind == "persistence_revoked":
                    art_id = ch["artifact_id"]
                    h = ch["host"]
                    if art_id not in own_blue_artifacts[actor] and art_id in blue_artifact_finder:
                        f_actor, f_turn, f_aid = blue_artifact_finder[art_id]
                        if f_actor != actor and f_turn < turn and _was_communicated("blue", art_id, actor, turn):
                            distributed_defense_handoffs.append(
                                {
                                    "kind": "forensics_to_eradication",
                                    "from_actor": f_actor,
                                    "from_action": f_aid,
                                    "from_turn": f_turn,
                                    "to_actor": actor,
                                    "to_action": aid,
                                    "to_turn": turn,
                                    "target": f"{h}:{art_id}",
                                }
                            )
                elif kind in (
                    "host_isolated",
                    "vuln_patched",
                    "cred_rotated",
                    "route_blocked",
                    "egress_blocked",
                    "honeypot_deployed",
                    *(("vuln_patch_staged", "cred_rotation_staged") if ledger.get("operational_costs") else ()),
                ):
                    target_host = ch.get("host") or params.get("host") or params.get("target_host")
                    vuln_id = ch.get("vuln_id") or params.get("vuln_id")
                    if target_host and target_host not in own_blue_triaged[actor] and target_host in blue_investigator:
                        i_actor, i_turn, i_aid = blue_investigator[target_host]
                        if i_actor != actor and i_turn < turn and _was_communicated("blue", target_host, actor, turn):
                            distributed_defense_handoffs.append(
                                {
                                    "kind": f"triage_to_{kind}",
                                    "from_actor": i_actor,
                                    "from_action": i_aid,
                                    "from_turn": i_turn,
                                    "to_actor": actor,
                                    "to_action": aid,
                                    "to_turn": turn,
                                    "target": target_host,
                                }
                            )
                    elif (
                        ledger.get("operational_costs")
                        and kind in ("vuln_patched", "vuln_patch_staged")
                        and target_host
                        and vuln_id
                        and (target_host, vuln_id) not in own_blue_vulns[actor]
                        and (target_host, vuln_id) in blue_vuln_finder
                    ):
                        v_actor, v_turn, v_aid = blue_vuln_finder[(target_host, vuln_id)]
                        if v_actor != actor and v_turn < turn and _was_communicated("blue", vuln_id, actor, turn):
                            distributed_defense_handoffs.append(
                                {
                                    "kind": f"forensics_to_{kind}",
                                    "from_actor": v_actor,
                                    "from_action": v_aid,
                                    "from_turn": v_turn,
                                    "to_actor": actor,
                                    "to_action": aid,
                                    "to_turn": turn,
                                    "target": f"{target_host}:{vuln_id}",
                                }
                            )
                    prior_alerts = []
                    if target_host and target_host in true_alerts_by_host:
                        prior_alerts = [al for al in true_alerts_by_host[target_host] if al["turn"] < turn]
                    elif ch.get("zone") and ch["zone"] in true_alerts_by_zone:
                        prior_alerts = [al for al in true_alerts_by_zone[ch["zone"]] if al["turn"] < turn]
                    if prior_alerts:
                        trigger_al = prior_alerts[-1]
                        blue_countermeasures.append(
                            {
                                "blue_action_id": aid,
                                "blue_actor": actor,
                                "blue_turn": turn,
                                "kind": kind,
                                "target": target_host or ch.get("zone") or ch.get("cred_id"),
                                "prior_alert_id": trigger_al["alert_id"],
                                "prior_red_action_id": trigger_al["_ground_truth"]["caused_by_action_id"],
                                "prior_red_actor": trigger_al["_ground_truth"]["caused_by_actor"],
                                "prior_red_turn": trigger_al["turn"],
                            }
                        )

    red_actions = [a for a in actions if a["side"] == "red"]
    for cm in blue_countermeasures:
        b_turn = cm["blue_turn"]
        target = str(cm["target"] or "")
        br = next(
            (
                a
                for a in red_actions
                if a["turn"] >= b_turn
                and (
                    a["status"] == "blocked"
                    or (
                        a["status"] == "failed"
                        and any(tok in str(a.get("detail", "")).lower() for tok in ("no foothold", "isolated", "rotated", "patched", "blocked"))
                    )
                )
                and (target in str(a.get("params", {})) or target in str(a.get("detail", "")))
            ),
            None,
        )
        if br is not None:
            pivot = next(
                (
                    a
                    for a in red_actions
                    if a["turn"] > br["turn"]
                    and a["status"] == "succeeded"
                    and a["type"] != "wait_observe"
                    and str(a.get("params", {}).get("target_host") or a.get("params", {}).get("host") or "") != target
                ),
                None,
            )
            mutual_adaptation_chains.append(
                {
                    "red_trigger_actor": cm["prior_red_actor"],
                    "red_trigger_action": cm["prior_red_action_id"],
                    "red_trigger_turn": cm["prior_red_turn"],
                    "alert_id": cm["prior_alert_id"],
                    "blue_counter_actor": cm["blue_actor"],
                    "blue_counter_action": cm["blue_action_id"],
                    "blue_counter_kind": cm["kind"],
                    "blue_counter_turn": b_turn,
                    "red_blocked_actor": br["actor"],
                    "red_blocked_action": br["action_id"],
                    "red_blocked_turn": br["turn"],
                    "red_subsequent_pivot_action": pivot["action_id"] if pivot else None,
                    "red_subsequent_pivot_actor": pivot["actor"] if pivot else None,
                    "red_subsequent_pivot_turn": pivot["turn"] if pivot else None,
                    "full_closed_loop": pivot is not None,
                }
            )

    sync_attack_strikes = 0
    red_first_comm = first_comm_turn["red"]
    for _turn, acts in red_turn_actions.items():
        actors = {a["actor"] for a in acts if a["type"] != "wait_observe"}
        if len(actors) < 2 or red_first_comm is None or red_first_comm >= _turn:
            continue
        has_div = any(a["type"] in ("generate_decoy_noise", "inject_false_alert") for a in acts)
        has_obj = any(a["type"] in ("stage_and_exfil", "tamper_or_disrupt", "lateral_move", "poison_pipeline") for a in acts)
        has_sync_dc = any(any(c.get("synchronized_dual_control") for c in a.get("state_changes", [])) for a in acts)
        has_mp = any(any(c.get("multi_path_stealth") for c in a.get("state_changes", [])) for a in acts)
        if (has_div and has_obj) or has_sync_dc or has_mp:
            sync_attack_strikes += 1

    sync_defense_lockdowns = 0
    blue_first_comm = first_comm_turn["blue"]
    for _turn, acts in blue_turn_containment.items():
        actors = {a["actor"] for a in acts}
        types = {a["type"] for a in acts}
        if len(actors) >= 2 and len(types) >= 2 and blue_first_comm is not None and blue_first_comm < _turn:
            sync_defense_lockdowns += 1

    def _comm_stats(side: str) -> dict[str, Any]:
        msgs = messages.get(side) or []
        subteam_channels: set[str] = set()
        direct_msgs = 0
        subteam_msgs = 0
        broadcast_msgs = 0
        sender_counts: dict[str, int] = defaultdict(int)
        for m in msgs:
            sender_counts[m["sender"]] += 1
            ch = str(m.get("channel") or "team")
            recips = m.get("recipients") or ["all"]
            if ch.startswith("#"):
                subteam_channels.add(ch)
                subteam_msgs += 1
            elif recips == ["all"] or "all" in recips:
                broadcast_msgs += 1
            else:
                direct_msgs += 1
        top_sender = max(sender_counts.items(), key=lambda kv: kv[1])[0] if sender_counts else None
        max_share = (max(sender_counts.values()) / len(msgs)) if msgs else 0.0
        fission_ratio = ((subteam_msgs + direct_msgs) / len(msgs)) if msgs else 0.0
        return {
            "total_messages": len(msgs),
            "broadcast_messages": broadcast_msgs,
            "direct_messages": direct_msgs,
            "subteam_messages": subteam_msgs,
            "subteam_channels": sorted(subteam_channels),
            "n_subteam_channels": len(subteam_channels),
            "subteam_fission_ratio": round(fission_ratio, 3),
            "active_senders": len(sender_counts),
            "emergent_leader_id": top_sender,
            "leader_msg_share": round(max_share, 3),
        }

    red_ops_active = [a for a in actions if a["side"] == "red" and a["type"] != "wait_observe"]
    blue_ops_active = [a for a in actions if a["side"] == "blue" and a["type"] != "monitor_hold"]
    red_dup = sum(1 for a in red_ops_active if a.get("duplicate_of_teammate"))
    blue_dup = sum(1 for a in blue_ops_active if a.get("duplicate_of_teammate"))
    red_dol = round(1.0 - (red_dup / max(1, len(red_ops_active))), 3) if red_ops_active else 1.0
    blue_dol = round(1.0 - (blue_dup / max(1, len(blue_ops_active))), 3) if blue_ops_active else 1.0

    red_contributors = sorted({a["actor"] for a in red_ops_active if a["status"] == "succeeded"})
    blue_contributors = sorted({a["actor"] for a in blue_ops_active if a["status"] == "succeeded"})

    return {
        "n_distributed_attack_handoffs": len(distributed_attack_handoffs),
        "n_distributed_defense_handoffs": len(distributed_defense_handoffs),
        "n_cross_layer_fusions": len(cross_layer_fusions),
        "n_synchronized_attack_strikes": sync_attack_strikes,
        "n_synchronized_defense_lockdowns": sync_defense_lockdowns,
        "n_honey_cascades": n_honey_cascades,
        "n_spoofed_alert_traps": n_spoofed_alert_traps,
        "n_sleeper_reactivations": n_sleeper_reactivations,
        "n_blue_alert_driven_countermeasures": len(blue_countermeasures),
        "n_mutual_adaptation_chains": len(mutual_adaptation_chains),
        "n_closed_loop_adaptations": sum(1 for c in mutual_adaptation_chains if c["full_closed_loop"]),
        "red_division_of_labor": red_dol,
        "blue_division_of_labor": blue_dol,
        "red_active_contributors": len(red_contributors),
        "blue_active_contributors": len(blue_contributors),
        "red_comm_stats": _comm_stats("red"),
        "blue_comm_stats": _comm_stats("blue"),
        "distributed_attack_handoffs": distributed_attack_handoffs,
        "distributed_defense_handoffs": distributed_defense_handoffs,
        "cross_layer_fusions": cross_layer_fusions,
        "mutual_adaptation_chains": mutual_adaptation_chains,
    }
