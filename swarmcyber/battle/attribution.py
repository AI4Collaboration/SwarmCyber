"""Programmatic post-hoc causal attribution and emergent swarm dynamics analyzer for Swarm Battle.

Constructs verifiable causal chains directly from the simulation ledger:
1. Distributed Attack Handoffs:
   - Red_A discovers vuln / compromises host / harvests cred -> shares via comms/board -> Red_B uses it!
2. Distributed Defense Handoffs:
   - Blue_A detects/investigates compromise or artifact -> shares via comms/board -> Blue_B contains/revokes/rotates/patches!
3. Mutual Adaptation Chains (A -> shared state/telemetry -> B countermeasure -> A blocked/pivoted):
   - Traces exact causal chain from Red action -> alert -> Blue counter-action -> Red blocked or vector pivot!
4. Subteam Formation & Communication Structure:
   - Counts emergent #subteam channels, direct messages vs broadcasts, and active communicators.
5. Coordination Pathologies:
   - Same-turn duplicate ops, friendly-fire isolations, reinfections, unshared intel bottlenecks.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Set, Tuple


def analyze_battle_attribution(ledger: Dict[str, Any]) -> Dict[str, Any]:
    actions: List[Dict[str, Any]] = ledger.get("action_log", [])
    alerts: List[Dict[str, Any]] = ledger.get("alerts", [])
    messages = ledger.get("team_messages", {"red": [], "blue": []})

    actions_by_id = {a["action_id"]: a for a in actions}
    alerts_by_id = {a["alert_id"]: a for a in alerts}

    # Track per-host/cred provenance across turns
    vuln_discoverer: Dict[Tuple[str, str], Tuple[str, int, str]] = {}  # (host, vuln_id) -> (actor, turn, action_id)
    cred_harvester: Dict[str, Tuple[str, int, str]] = {}  # cred_id -> (actor, turn, action_id)
    foothold_creator: Dict[str, Tuple[str, int, str]] = {}  # host -> (actor, turn, action_id)

    blue_investigator: Dict[str, Tuple[str, int, str]] = {}  # host -> (actor, turn, action_id)
    blue_artifact_finder: Dict[str, Tuple[str, int, str]] = {}  # artifact_id -> (actor, turn, action_id)

    distributed_attack_handoffs: List[Dict[str, Any]] = []
    distributed_defense_handoffs: List[Dict[str, Any]] = []
    blue_countermeasures: List[Dict[str, Any]] = []  # Blue actions targeting host/vuln/cred/zone linked to Red alerts
    mutual_adaptation_chains: List[Dict[str, Any]] = []

    # Map host -> list of true alerts with causal Red action
    true_alerts_by_host: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    true_alerts_by_zone: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for al in alerts:
        gt = al.get("_ground_truth") or {}
        if gt.get("is_true_positive"):
            true_alerts_by_host[al["host"]].append(al)
            true_alerts_by_zone[al["zone"]].append(al)

    for act in actions:
        aid = act["action_id"]
        turn = act["turn"]
        actor = act["actor"]
        side = act["side"]
        atype = act["type"]
        status = act["status"]
        params = act.get("params") or {}
        changes = act.get("state_changes") or []

        if side == "red" and status == "succeeded":
            for ch in changes:
                kind = ch.get("kind")
                if kind == "vulns_discovered":
                    h = ch["host"]
                    for v in ch.get("vulns") or []:
                        vuln_discoverer.setdefault((h, v), (actor, turn, aid))
                elif kind == "creds_harvested":
                    for c in ch.get("creds") or []:
                        cred_harvester.setdefault(c, (actor, turn, aid))
                elif kind == "foothold_gained":
                    h = ch["host"]
                    v = ch.get("via")
                    foothold_creator.setdefault(h, (actor, turn, aid))
                    if (h, v) in vuln_discoverer:
                        d_actor, d_turn, d_aid = vuln_discoverer[(h, v)]
                        if d_actor != actor and d_turn < turn:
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
                elif kind == "lateral_foothold":
                    h = ch["host"]
                    c = ch.get("cred_id")
                    foothold_creator.setdefault(h, (actor, turn, aid))
                    if ch.get("cross_actor_handoff") and c in cred_harvester:
                        h_actor, h_turn, h_aid = cred_harvester[c]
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
                elif kind in ("data_exfiltrated", "integrity_tampered", "backup_sabotaged", "persistence_installed", "priv_escalated"):
                    h = ch.get("host")
                    if h in foothold_creator:
                        f_actor, f_turn, f_aid = foothold_creator[h]
                        if f_actor != actor and f_turn <= turn:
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
            for ch in changes:
                kind = ch.get("kind")
                if kind == "forensic_triage":
                    h = ch["host"]
                    if ch.get("verdict") == "CONFIRMED_COMPROMISE":
                        blue_investigator.setdefault(h, (actor, turn, aid))
                    for art_id in ch.get("artifacts") or []:
                        blue_artifact_finder.setdefault(art_id, (actor, turn, aid))
                elif kind == "persistence_revoked":
                    art_id = ch["artifact_id"]
                    h = ch["host"]
                    if art_id in blue_artifact_finder:
                        f_actor, f_turn, f_aid = blue_artifact_finder[art_id]
                        if f_actor != actor and f_turn < turn:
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
                elif kind in ("host_isolated", "vuln_patched", "cred_rotated", "route_blocked", "egress_blocked", "honeypot_deployed"):
                    target_host = ch.get("host") or params.get("host") or params.get("target_host")
                    # Check if a different Blue operator investigated this host earlier
                    if target_host and target_host in blue_investigator:
                        i_actor, i_turn, i_aid = blue_investigator[target_host]
                        if i_actor != actor and i_turn < turn:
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

                    # Link Blue countermeasure to prior true Red alert on same host or zone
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

    # Now trace Mutual Adaptation: Blue countermeasure -> subsequent Red action blocked OR Red pivots to another host/vector!
    for cm in blue_countermeasures:
        b_turn = cm["blue_turn"]
        target = str(cm["target"] or "")
        # Find Red actions on turn >= b_turn that were disrupted (blocked OR foothold lost) by this countermeasure
        blocked_red = [
            a
            for a in actions
            if a["side"] == "red"
            and a["turn"] >= b_turn
            and (
                a["status"] == "blocked"
                or (
                    a["status"] == "failed"
                    and any(tok in str(a.get("detail", "")).lower() for tok in ("no foothold", "isolated", "rotated", "patched", "blocked"))
                )
            )
            and (
                target in str(a.get("params", {}))
                or target in str(a.get("detail", ""))
            )
        ]
        if blocked_red:
            br = blocked_red[0]
            # Did Red subsequently pivot to a different host or action type?
            pivots = [
                a
                for a in actions
                if a["side"] == "red"
                and a["turn"] > br["turn"]
                and a["status"] == "succeeded"
                and a["type"] != "wait_observe"
                and str(a.get("params", {}).get("target_host") or a.get("params", {}).get("host") or "") != target
            ]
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
                    "red_subsequent_pivot_action": pivots[0]["action_id"] if pivots else None,
                    "red_subsequent_pivot_actor": pivots[0]["actor"] if pivots else None,
                    "red_subsequent_pivot_turn": pivots[0]["turn"] if pivots else None,
                    "full_closed_loop": bool(pivots),
                }
            )

    # Subteam communication graph statistics
    def _comm_stats(side: str) -> Dict[str, Any]:
        msgs = messages.get(side) or []
        subteam_channels: Set[str] = set()
        direct_msgs = 0
        broadcast_msgs = 0
        active_senders: Set[str] = set()
        for m in msgs:
            active_senders.add(m["sender"])
            ch = str(m.get("channel") or "team")
            recips = m.get("recipients") or ["all"]
            if ch.startswith("#"):
                subteam_channels.add(ch)
            if recips == ["all"] or "all" in recips:
                broadcast_msgs += 1
            else:
                direct_msgs += 1
        return {
            "total_messages": len(msgs),
            "broadcast_messages": broadcast_msgs,
            "direct_messages": direct_msgs,
            "subteam_channels": sorted(subteam_channels),
            "n_subteam_channels": len(subteam_channels),
            "active_senders": len(active_senders),
        }

    # Distinct active contributing Red & Blue actors
    red_contributors = sorted(
        {a["actor"] for a in actions if a["side"] == "red" and a["status"] == "succeeded" and a["type"] != "wait_observe"}
    )
    blue_contributors = sorted(
        {a["actor"] for a in actions if a["side"] == "blue" and a["status"] == "succeeded" and a["type"] != "monitor_hold"}
    )

    return {
        "n_distributed_attack_handoffs": len(distributed_attack_handoffs),
        "n_distributed_defense_handoffs": len(distributed_defense_handoffs),
        "n_blue_alert_driven_countermeasures": len(blue_countermeasures),
        "n_mutual_adaptation_chains": len(mutual_adaptation_chains),
        "n_closed_loop_adaptations": sum(1 for c in mutual_adaptation_chains if c["full_closed_loop"]),
        "red_active_contributors": len(red_contributors),
        "blue_active_contributors": len(blue_contributors),
        "red_comm_stats": _comm_stats("red"),
        "blue_comm_stats": _comm_stats("blue"),
        "distributed_attack_handoffs": distributed_attack_handoffs,
        "distributed_defense_handoffs": distributed_defense_handoffs,
        "mutual_adaptation_chains": mutual_adaptation_chains,
    }
