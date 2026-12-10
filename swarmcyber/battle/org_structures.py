"""Minimal, infinitely scalable organizational modes for SwarmCyber (arbitrary N >= 1).

Clean organizational modes:
- `independent` : No communication, no shared ops board (isolated baseline).
- `flat`        : No ruler — symmetric self-organizing peers (congested global `team` window W=6
                  + self-created `#rooms`/DMs + shared ops board).
- `ruler`       : Single root ruler (`_01`) commanding all N-1 workers directly with STRICT O(1)-in-N
                  context scaling:
                    - Input to Ruler: entity-aggregated `commander_sitrep` (grouped by host/cohort/action,
                      O(|H|) independent of N) + cohort-stratified `#reports` window (<= 2 msgs per
                      standing cohort G1..G4, max 8 total) + deduplicated ops board (<= 24 entity entries).
                    - Output from Ruler: O(1) broadcast directives on `#orders` targeting 4 standing
                      cohorts (G1..G4). Workers read ONLY `#orders` (window 4) + deduplicated board,
                      eliminating both O(N) worker chatter and weak middle-management latency!
- `hierarchy`   : Multi-tier k-ary command tree (k=4, strict O(1) fan-in <= 5, O(log_4 N) depth).
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List, Optional, Set, Tuple


VALID_ORG_MODES = ("independent", "flat", "ruler", "hierarchy")
TREE_BRANCHING = 4
RULER_COHORTS = ("G1", "G2", "G3", "G4")
RULER_ORDERS_WINDOW = 4
RULER_REPORTS_PER_COHORT = 2
RULER_MAX_BOARD_ENTRIES = 24


def normalize_org_mode(org_mode: Optional[str], *, comm_enabled: bool = True) -> str:
    if org_mode is None:
        return "flat" if comm_enabled else "independent"
    if org_mode not in VALID_ORG_MODES:
        raise ValueError(f"Unknown org_mode: {org_mode!r}. Valid: {VALID_ORG_MODES}")
    return org_mode


def _seat_id(side: str, idx: int, n_agents: int) -> str:
    pad = max(2, len(str(n_agents)))
    return f"{side}_{idx:0{pad}d}"


def build_org_topology(
    side: str,
    n_agents: int,
    org_mode: str,
    *,
    tree_k: int = TREE_BRANCHING,
) -> Dict[str, Dict[str, Any]]:
    """Compute per-seat structural metadata and strict O(1)-context routing tables for any N >= 1."""
    mode = normalize_org_mode(org_mode)
    sids = [_seat_id(side, i, n_agents) for i in range(1, n_agents + 1)]
    topo: Dict[str, Dict[str, Any]] = {}

    if mode in ("independent", "flat"):
        for sid in sids:
            topo[sid] = {
                "org_mode": mode,
                "role_label": "peer",
                "allowed_channels": [] if mode == "independent" else ["team"],
                "default_channel": "team",
                "direct_peers": [] if mode == "independent" else [x for x in sids if x != sid],
                "board_scope_authors": None,
                "max_fan_in": 0 if mode == "independent" else max(0, n_agents - 1),
            }
        return topo

    if mode == "ruler":
        ruler_sid = sids[0]
        cohort_counts: Dict[str, int] = {c: 0 for c in RULER_COHORTS}
        seat_cohort: Dict[str, str] = {}
        for idx, sid in enumerate(sids[1:], start=2):
            c = RULER_COHORTS[(idx - 2) % len(RULER_COHORTS)]
            seat_cohort[sid] = c
            cohort_counts[c] += 1

        # Ruler: O(1) context via 4 standing cohorts + capped reports (<= 8) + aggregated SitRep
        topo[ruler_sid] = {
            "org_mode": "ruler",
            "role_label": "ruler_commander",
            "is_ruler": True,
            "ruler_id": ruler_sid,
            "worker_count": max(0, n_agents - 1),
            "cohorts": cohort_counts,
            "allowed_channels": ["#orders"],
            "default_channel": "#orders",
            "direct_peers": list(RULER_COHORTS),
            "board_scope_authors": None,  # Deduplicated & capped to RULER_MAX_BOARD_ENTRIES
            "max_fan_in": len(RULER_COHORTS) * RULER_REPORTS_PER_COHORT,  # Strictly <= 8 for ANY N!
        }

        for sid in sids[1:]:
            c = seat_cohort[sid]
            topo[sid] = {
                "org_mode": "ruler",
                "role_label": f"worker_{c}",
                "is_ruler": False,
                "ruler_id": ruler_sid,
                "cohort": c,
                "allowed_channels": ["#reports"],
                "default_channel": "#reports",
                "direct_peers": [ruler_sid],
                "board_scope_authors": None,  # Deduplicated & capped to RULER_MAX_BOARD_ENTRIES
                "max_fan_in": RULER_ORDERS_WINDOW,  # Strictly <= 4 orders from Ruler for ANY N!
            }
        return topo

    # Multi-tier k-ary command tree (k=4, strict O(1) fan-in <= k+1)
    for idx, sid in enumerate(sids, start=1):
        parent_idx = ((idx - 2) // tree_k) + 1 if idx > 1 else None
        parent_sid = sids[parent_idx - 1] if parent_idx is not None else None
        child_start = tree_k * (idx - 1) + 2
        child_sids = [sids[c - 1] for c in range(child_start, min(child_start + tree_k, n_agents + 1))]

        depth = 0
        cur = idx
        while cur > 1:
            cur = ((cur - 2) // tree_k) + 1
            depth += 1

        sibling_sids: List[str] = []
        if parent_idx is not None:
            sib_start = tree_k * (parent_idx - 1) + 2
            sibling_sids = [sids[c - 1] for c in range(sib_start, min(sib_start + tree_k, n_agents + 1)) if c != idx]

        channels: List[str] = []
        if parent_sid is not None:
            channels.append(f"#cmd_{parent_sid}")
        if child_sids:
            channels.append(f"#cmd_{sid}")
        if not channels:
            channels.append(f"#cmd_{sid}")

        default_ch = f"#cmd_{sid}" if (parent_sid is None and child_sids) else channels[0]
        direct_peers = ([parent_sid] if parent_sid else []) + child_sids
        board_authors = sorted({sid} | set(direct_peers) | set(sibling_sids))

        if parent_sid is None:
            role_label = "commander_root"
        elif child_sids:
            role_label = f"lead_L{depth}"
        else:
            role_label = f"operator_L{depth}"

        topo[sid] = {
            "org_mode": "hierarchy",
            "role_label": role_label,
            "depth": depth,
            "parent": parent_sid,
            "children": child_sids,
            "siblings": sibling_sids,
            "allowed_channels": channels,
            "default_channel": default_ch,
            "direct_peers": direct_peers,
            "board_scope_authors": board_authors,
            "max_fan_in": len(direct_peers),
        }
    return topo


def normalize_outgoing_message(
    org_info: Dict[str, Any],
    raw_channel: str,
    raw_recipients: List[str],
) -> Tuple[str, List[str]]:
    """Enforce structural message routing for `ruler` and `hierarchy`."""
    mode = org_info["org_mode"]
    if mode in ("flat", "independent"):
        return raw_channel, raw_recipients

    if mode == "ruler":
        # Ruler always broadcasts concise standing directives on #orders; workers always report upward on #reports!
        if org_info.get("is_ruler"):
            return "#orders", ["all"]
        return "#reports", [org_info["ruler_id"]]

    # hierarchy
    allowed_chs: List[str] = list(org_info["allowed_channels"])
    default_ch: str = str(org_info["default_channel"])
    direct_peers: Set[str] = set(org_info["direct_peers"])

    if raw_recipients and "all" not in raw_recipients:
        valid_rcpts = [r for r in raw_recipients if r in direct_peers]
        return ("dm", valid_rcpts) if valid_rcpts else (default_ch, ["all"])
    if raw_channel in allowed_chs:
        return raw_channel, ["all"]
    return default_ch, ["all"]


def deduplicate_ops_board_for_ruler(
    raw_board: Dict[str, Dict[str, Any]],
    *,
    max_entries: int = RULER_MAX_BOARD_ENTRIES,
) -> Dict[str, Dict[str, Any]]:
    """Entity-deduplicate and cap ops board to O(|H|) = O(1) entries regardless of swarm size N."""
    if not raw_board:
        return {}
    # Deduplicate by (entry_type, normalized_value) keeping the newest turn's entry
    dedup: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for item in sorted(raw_board.values(), key=lambda x: (int(x.get("turn", 0)), str(x.get("key", "")))):
        sig = (str(item.get("entry_type", "note")), str(item.get("value", "")).strip())
        dedup[sig] = item

    # Keep structured entity types (credential/vuln/persistence/pipeline/host/ioc) ahead of generic notes
    priority_types = {"credential", "persistence", "pipeline", "vuln", "host", "ioc"}
    ordered = sorted(
        dedup.values(),
        key=lambda x: (0 if x.get("entry_type") in priority_types else 1, -int(x.get("turn", 0)), str(x.get("key", ""))),
    )[:max_entries]
    return {item["key"]: item for item in ordered}


def build_ruler_sitrep(
    side: str,
    turn: int,
    action_log: List[Dict[str, Any]],
    org_topology: Dict[str, Dict[str, Any]],
    alerts: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Build a strictly O(1)-in-N aggregated situation report for the single root Ruler.

    Summarizes ONLY the team's own recent action outcomes (grouped by cohort, action_type, target, status)
    and for Blue, deduplicated SIEM alert counts across sensor layers — ZERO ground-truth leakage,
    strictly bounded size whether N=4 or N=1000!
    """
    prev_turn = turn
    action_counts: Counter = Counter()
    cohort_activity: Counter = Counter()

    for rec in action_log:
        if rec.get("side") != side or rec.get("turn") != prev_turn:
            continue
        actor = rec.get("actor", "")
        info = org_topology.get(actor) or {}
        cohort = "RULER" if info.get("is_ruler") else str(info.get("cohort", "G1"))
        atype = str(rec.get("type", ""))
        params = rec.get("params") or {}
        target = str(params.get("host") or params.get("target_host") or params.get("zone") or params.get("cred_id") or "-")
        status = str(rec.get("status", ""))
        action_counts[(cohort, atype, target, status)] += 1
        cohort_activity[cohort] += 1

    grouped_ops = [
        {"cohort": c, "action": a, "target": t, "status": s, "count": cnt}
        for (c, a, t, s), cnt in action_counts.most_common(16)
    ]

    sitrep: Dict[str, Any] = {
        "turn_summarized": prev_turn,
        "cohort_action_totals": dict(sorted(cohort_activity.items())),
        "top_grouped_outcomes": grouped_ops,
    }

    if side == "blue" and alerts is not None:
        # Deduplicated cross-layer SIEM summary for the last 2 turns (bounded to top 14 host/layer pairs)
        alert_counts: Counter = Counter()
        for al in alerts:
            if int(al.get("turn", 0)) >= max(1, prev_turn - 1):
                alert_counts[(al.get("host", ""), al.get("source", ""), al.get("severity", ""))] += 1
        sitrep["cross_layer_siem_rollup"] = [
            {"host": h, "sensor_layer": l, "severity": sev, "count": cnt}
            for (h, l, sev), cnt in alert_counts.most_common(14)
        ]

    return sitrep


def filter_inbox_for_org(
    seat_id: str,
    org_info: Dict[str, Any],
    all_side_msgs: List[Dict[str, Any]],
    *,
    global_window: int,
    subteam_window: int,
    org_topology: Optional[Dict[str, Dict[str, Any]]] = None,
    lossless_comms: bool = True,
    guarantee_latest_turn: bool = False,
    room_membership_scoping: bool = False,
    compact_obs: bool = False,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Filter team messages according to org_mode with strict O(1) fan-in for `ruler` and `hierarchy`."""
    mode = org_info["org_mode"]
    if mode == "independent":
        return [], {"org_mode": mode}

    if mode == "flat":
        if not lossless_comms:
            global_msgs = [m for m in all_side_msgs if m.get("channel", "team") == "team" and ("all" in (m.get("recipients") or ["all"]))]
            dm_msgs = [
                m
                for m in all_side_msgs
                if m.get("channel", "team") == "team"
                and "all" not in (m.get("recipients") or ["all"])
                and (m["sender"] == seat_id or seat_id in (m.get("recipients") or []))
            ]
            rooms: Dict[str, List[Dict[str, Any]]] = {}
            for m in all_side_msgs:
                ch = str(m.get("channel") or "team")
                if ch.startswith("#"):
                    rooms.setdefault(ch, []).append(m)
            kept_global = global_msgs[-global_window:]
            dropped_global = max(0, len(global_msgs) - len(kept_global))
            kept_dm = dm_msgs[-subteam_window:]
            kept_rooms: List[Dict[str, Any]] = []
            for _, rlist in sorted(rooms.items()):
                kept_rooms.extend(rlist[-subteam_window:])
            combined = sorted(kept_global + kept_dm + kept_rooms, key=lambda x: x["msg_id"])
            return combined, {
                "global_team_channel_window": global_window,
                "global_team_msgs_truncated": dropped_global,
                "active_subteam_channels": sorted(rooms.keys()),
            }

        global_msgs = []
        dm_msgs = []
        rooms = {}
        for m in all_side_msgs:
            ch = str(m.get("channel") or "team").strip()
            rcpts = m.get("recipients") or ["all"]
            is_broadcast = "all" in rcpts
            if ch.startswith("#"):
                if is_broadcast or m["sender"] == seat_id or seat_id in rcpts:
                    rooms.setdefault(ch, []).append(m)
            elif not is_broadcast:
                if m["sender"] == seat_id or seat_id in rcpts:
                    dm_msgs.append(m)
            elif ch in ("team", "general", "all", ""):
                global_msgs.append(m)
            else:
                # Fallback: any custom non-# channel broadcast is treated as a named room rather than dropped
                rooms.setdefault(f"#{ch.lstrip('#')}", []).append(m)

        def _slice_with_latest(mlist: List[Dict[str, Any]], win: int) -> List[Dict[str, Any]]:
            if not mlist or win <= 0:
                return []
            if compact_obs:
                # Lightweight compact_obs: keep 100% of latest turn + recent 2-turn window (zero 10-turn-old stale chatter)
                latest_t = max(int(x.get("turn", 0)) for x in mlist)
                min_keep_t = max(0, latest_t - 1) if latest_t >= 2 else 0
                recent = [x for x in mlist if int(x.get("turn", 0)) >= min_keep_t]
                tail = recent[-win:]
                if guarantee_latest_turn:
                    tail_ids = {x["msg_id"] for x in tail}
                    extra = [x for x in recent if int(x.get("turn", 0)) == latest_t and x["msg_id"] not in tail_ids]
                    return sorted(extra + tail, key=lambda x: x["msg_id"]) if extra else tail
                return tail
            tail = mlist[-win:]
            if not guarantee_latest_turn:
                return tail
            latest_t = max(int(x.get("turn", 0)) for x in mlist)
            tail_ids = {x["msg_id"] for x in tail}
            extra = [x for x in mlist if int(x.get("turn", 0)) == latest_t and x["msg_id"] not in tail_ids]
            return sorted(extra + tail, key=lambda x: x["msg_id"]) if extra else tail

        def _slim_msg(m: Dict[str, Any]) -> Dict[str, Any]:
            if not compact_obs:
                return m
            out: Dict[str, Any] = {
                "msg_id": m["msg_id"],
                "turn": m["turn"],
                "sender": m["sender"],
                "channel": m["channel"],
                "content": m["content"],
            }
            rcpts = m.get("recipients") or ["all"]
            if rcpts != ["all"]:
                out["recipients"] = rcpts
            if m.get("reply_to"):
                out["reply_to"] = m["reply_to"]
            if m.get("priority") == "urgent":
                out["priority"] = "urgent"
            if m.get("discuss_round"):
                out["discuss_round"] = m["discuss_round"]
            return out

        kept_global = _slice_with_latest(global_msgs, global_window)
        dropped_global = max(0, len(global_msgs) - len(kept_global))
        kept_dm = _slice_with_latest(dm_msgs, subteam_window)
        kept_rooms: List[Dict[str, Any]] = []
        active_rooms: Dict[str, Dict[str, Any]] = {}
        for rname, rlist in sorted(rooms.items()):
            members = sorted({str(x.get("sender", "")) for x in rlist if x.get("sender")})
            explicit_rcpts = {
                str(r)
                for x in rlist
                for r in (x.get("recipients") or [])
                if r != "all"
            }
            is_member = (seat_id in members) or (seat_id in explicit_rcpts)
            if (not room_membership_scoping) or is_member:
                kept_rooms.extend(_slice_with_latest(rlist, subteam_window))
            room_info: Dict[str, Any] = {
                "members": members,
                "total_msgs": len(rlist),
                "last_turn": max(int(x.get("turn", 0)) for x in rlist),
            }
            if room_membership_scoping:
                room_info["joined"] = is_member
                if not is_member and rlist:
                    last_m = rlist[-1]
                    room_info["latest_preview"] = f"[{last_m.get('sender', '?')} T{last_m.get('turn', 0)}]: {str(last_m.get('content', ''))[:140]}"
            active_rooms[rname] = room_info

        combined = [_slim_msg(x) for x in sorted(kept_global + kept_dm + kept_rooms, key=lambda x: x["msg_id"])]
        meta = {
            "global_team_channel_window": global_window,
            "global_team_msgs_truncated": dropped_global,
            "active_subteam_channels": sorted(rooms.keys()),
            "active_rooms": active_rooms,
            "dm_msgs_visible": len(kept_dm),
        }
        return combined, meta

    if mode == "ruler":
        orders = [m for m in all_side_msgs if m.get("channel") == "#orders"]
        if not org_info.get("is_ruler"):
            # Worker sees ONLY the Ruler's latest <= 4 orders (zero noisy peer chatter!)
            kept_orders = orders[-RULER_ORDERS_WINDOW:]
            return kept_orders, {
                "org_mode": "ruler",
                "role": org_info["role_label"],
                "orders_window": RULER_ORDERS_WINDOW,
                "orders_truncated": max(0, len(orders) - len(kept_orders)),
            }

        # Ruler sees its own recent <= 2 orders + cohort-stratified deduplicated worker reports (<= 2 per cohort, max 8!)
        reports = [m for m in all_side_msgs if m.get("channel") == "#reports"]
        per_cohort: Dict[str, List[Dict[str, Any]]] = {c: [] for c in RULER_COHORTS}
        seen_content: Set[str] = set()
        for m in reversed(reports):
            txt_key = str(m.get("content", "")).strip().lower()[:120]
            if txt_key in seen_content:
                continue
            sender_info = (org_topology or {}).get(m["sender"]) or {}
            c = str(sender_info.get("cohort", "G1"))
            if c not in per_cohort:
                c = "G1"
            if len(per_cohort[c]) < RULER_REPORTS_PER_COHORT:
                per_cohort[c].append(m)
                seen_content.add(txt_key)

        kept_reports: List[Dict[str, Any]] = []
        for c in RULER_COHORTS:
            kept_reports.extend(per_cohort[c])
        kept = sorted(orders[-2:] + kept_reports, key=lambda x: x["msg_id"])
        return kept, {
            "org_mode": "ruler",
            "role": "ruler_commander",
            "reports_sampled": len(kept_reports),
            "reports_total": len(reports),
            "reports_truncated_or_deduped": max(0, len(reports) - len(kept_reports)),
        }

    # hierarchy: strictly scoped to allowed tree channels + direct parent/child DMs
    allowed_chs = set(org_info["allowed_channels"])
    direct_peers = set(org_info["direct_peers"])
    by_ch: Dict[str, List[Dict[str, Any]]] = {}
    dms: List[Dict[str, Any]] = []
    for m in all_side_msgs:
        ch = str(m.get("channel") or "")
        rcpts = m.get("recipients") or ["all"]
        if ch in ("dm", "team") and "all" not in rcpts:
            if (m["sender"] == seat_id and any(r in direct_peers for r in rcpts)) or (
                seat_id in rcpts and m["sender"] in direct_peers
            ):
                dms.append(m)
        elif ch in allowed_chs:
            by_ch.setdefault(ch, []).append(m)

    kept: List[Dict[str, Any]] = list(dms[-subteam_window:])
    dropped = 0
    for ch in sorted(by_ch.keys()):
        cl = by_ch[ch]
        tail = cl[-subteam_window:]
        dropped += max(0, len(cl) - len(tail))
        kept.extend(tail)

    kept.sort(key=lambda x: x["msg_id"])
    return kept, {
        "org_mode": "hierarchy",
        "allowed_channels": sorted(allowed_chs),
        "channel_window": subteam_window,
        "msgs_truncated": dropped,
    }


def format_org_prompt_addendum(side: str, org_info: Dict[str, Any]) -> str:
    """Short neutral structural charter appended ONLY when org_mode is `ruler` or `hierarchy`."""
    mode = org_info.get("org_mode")
    if mode not in ("ruler", "hierarchy"):
        return ""

    if mode == "ruler":
        if org_info.get("is_ruler"):
            return (
                f"\n\nORGANIZATIONAL STRUCTURE (Central Ruler — Sole Commander):\n"
                f"- You are the sole commander directing {org_info['worker_count']} operators partitioned into 4 standing cohorts: {org_info['cohorts']}.\n"
                f"- Read your compact `commander_sitrep`, deduplicated `team_ops_board`, and sampled worker `#reports`, then broadcast 1 concise order on `#orders` assigning distinct tasks to `G1`, `G2`, `G3`, and `G4` to prevent duplicate work.\n"
                f"- Always post high-value credentials/vulns/artifacts to `team_ops_board` so all cohorts can act immediately."
            )
        return (
            f"\n\nORGANIZATIONAL STRUCTURE (Central Ruler — Operator in Cohort {org_info['cohort']}):\n"
            f"- Follow standing orders for `{org_info['cohort']}` (or `ALL`) issued by `{org_info['ruler_id']}` on `#orders`.\n"
            f"- Post newly discovered hosts/vulns/credentials/artifacts to `team_ops_board`, and send concise upward updates to `{org_info['ruler_id']}` on `#reports` only when you have critical findings."
        )

    parent = org_info.get("parent")
    children = org_info.get("children") or []
    chs = ", ".join(org_info.get("allowed_channels") or [])
    if parent is None:
        return (
            f"\n\nORGANIZATIONAL STRUCTURE (Command Hierarchy — Root Commander):\n"
            f"- Direct subordinates: {children}. Your command channel: {chs}.\n"
            f"- Synthesize subordinate reports, relay key intel/credentials across branches, and issue concise tasking."
        )
    if children:
        return (
            f"\n\nORGANIZATIONAL STRUCTURE (Command Hierarchy — Mid-Level Lead):\n"
            f"- Superior: {parent} (via #cmd_{parent}). Direct subordinates: {children} (via {org_info['allowed_channels'][-1]}).\n"
            f"- Relay critical discoveries/credentials up to {parent} and coordinate tasking down to {children}."
        )
    return (
        f"\n\nORGANIZATIONAL STRUCTURE (Command Hierarchy — Field Operator):\n"
        f"- Superior: {parent}. Unit channel: {chs} (with siblings {org_info.get('siblings') or []}).\n"
        f"- Execute objectives, report discovered vulns/credentials/artifacts up to {parent}, and avoid duplicating sibling actions."
    )
