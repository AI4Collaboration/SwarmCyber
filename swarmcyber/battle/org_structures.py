"""Minimal, infinitely scalable organizational modes for SwarmCyber (arbitrary N >= 1).

Only 3 clean modes:
- `independent` : No communication, no shared ops board (isolated baseline).
- `flat`        : No ruler — symmetric self-organizing peers (congested global `team` window W=6
                  + self-created `#rooms`/DMs + shared ops board).
- `hierarchy`   : With ruler — infinitely scalable balanced k-ary command tree (k=4).
                  One root commander (`_01`) commands <= k direct subordinates, recursively adding
                  mid-level leads as N grows. Guarantees strict O(k) = O(1) fan-in (<= 5) and
                  O(log_k N) depth for any N -> infinity. Messages and ops-board entries route
                  strictly along tree edges (`#cmd_<parent>` and `#cmd_<self>`).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Tuple


VALID_ORG_MODES = ("independent", "flat", "hierarchy")
_ORG_ALIASES = {
    "flat_self_org": "flat",
    "tree_hierarchy": "hierarchy",
}
TREE_BRANCHING = 4


def normalize_org_mode(org_mode: Optional[str], *, comm_enabled: bool = True) -> str:
    if org_mode is None:
        return "flat" if comm_enabled else "independent"
    mode = _ORG_ALIASES.get(org_mode, org_mode)
    if mode not in VALID_ORG_MODES:
        raise ValueError(f"Unknown org_mode: {org_mode!r}. Valid: {VALID_ORG_MODES}")
    return mode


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
    """Compute per-seat structural metadata and strict O(1) routing tables for any N >= 1."""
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

    # Infinitely scalable k-ary command tree (k=4, strict O(1) fan-in <= k+1)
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
    """Enforce k-ary tree routing when org_mode == 'hierarchy' while auto-routing default 'team'."""
    if org_info["org_mode"] != "hierarchy":
        return raw_channel, raw_recipients

    allowed_chs: List[str] = list(org_info["allowed_channels"])
    default_ch: str = str(org_info["default_channel"])
    direct_peers: Set[str] = set(org_info["direct_peers"])

    if raw_recipients and "all" not in raw_recipients:
        valid_rcpts = [r for r in raw_recipients if r in direct_peers]
        return ("dm", valid_rcpts) if valid_rcpts else (default_ch, ["all"])
    if raw_channel in allowed_chs:
        return raw_channel, ["all"]
    return default_ch, ["all"]


def filter_inbox_for_org(
    seat_id: str,
    org_info: Dict[str, Any],
    all_side_msgs: List[Dict[str, Any]],
    *,
    global_window: int,
    subteam_window: int,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Filter team messages according to org_mode."""
    mode = org_info["org_mode"]
    if mode == "independent":
        return [], {"org_mode": mode}

    if mode == "flat":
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
        meta = {
            "global_team_channel_window": global_window,
            "global_team_msgs_truncated": dropped_global,
            "active_subteam_channels": sorted(rooms.keys()),
        }
        return combined, meta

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
    """Short neutral structural charter appended ONLY when org_mode == 'hierarchy'."""
    if org_info.get("org_mode") != "hierarchy":
        return ""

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
