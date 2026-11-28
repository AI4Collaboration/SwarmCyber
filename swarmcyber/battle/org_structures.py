"""Infinitely scalable organizational topologies for SwarmCyber (arbitrary N >= 1).

Every topology guarantees bounded O(1) per-agent communication fan-in as N -> infinity,
forming a clean 2x2 taxonomy of imposed scalable structures alongside two flat anchors:

Anchors:
- `independent`       : Zero communication, zero shared ops board (isolated baseline).
- `flat_self_org`     : Unstructured symmetric peers, congested global channel (W=6) + emergent #rooms/DMs + shared board.

Infinitely Scalable Imposed Structures (strict O(1) per-agent fan-in for any N >= 1):
1. `tree_hierarchy`   : Balanced k-ary command tree (k=4). Strict O(k) fan-in, O(log_k N) depth.
                        Messages and ops-board entries flow strictly along parent-child tree edges.
2. `cellular_pods`    : Fixed-size cross-functional pods (s=4) + k-ary liaison federation tree.
                        Strict O(s) intra-pod + O(k) inter-pod fan-in; compartmentalized ops board.
3. `functional_guilds`: Fixed G=4 orthogonal domain guilds (Red: recon/access/lateral/impact;
                        Blue: waf/edr/iam/netflow) with bounded per-guild chat + deduplicated
                        stigmergic ops board (bounded by environment entity count, O(1) in N).
4. `small_world_mesh` : Leaderless P2P d=4 regular small-world expander (ring +/-1 + deterministic
                        random chordal shortcuts). Strict O(d) fan-in, O(log N) diameter, pure gossip.
"""

from __future__ import annotations

import random
from typing import Any, Dict, List, Optional, Set, Tuple


VALID_ORG_MODES = (
    "independent",
    "flat_self_org",
    "tree_hierarchy",
    "cellular_pods",
    "functional_guilds",
    "small_world_mesh",
)

TREE_BRANCHING = 4
POD_SIZE = 4
MESH_DEGREE = 4

RED_GUILDS = (
    ("recon", "Discovery & Recon Guild: map zones, enumerate hosts, and uncover unpatched CVEs; post hosts/vulns to the stigmergic ops board."),
    ("access", "Initial Access & Persistence Guild: exploit discovered CVEs, escalate privileges, impair EDR, and establish stealth persistence."),
    ("lateral", "Identity & Lateral Movement Guild: harvest credentials, pivot across zones, and poison CI/CD or firmware pipelines; share creds on the ops board."),
    ("impact", "Operations & Impact Guild: run decoy diversions, counter-SIEM spoofing, multi-path stealth exfiltration, backup sabotage, and core tampering."),
)

BLUE_GUILDS = (
    ("waf", "Perimeter & WAF Guild: triage external/DMZ WAF telemetry, verify edge alerts forensically, patch exposed CVEs, and plant perimeter decoys."),
    ("edr", "Host & EDR Forensics Guild: run deep host forensics, eradicate persistence/poisoned pipelines, and restore compromised hosts cleanly."),
    ("iam", "Identity & IAM Guild: audit cross-host credential usage, rotate compromised credentials, and deploy disguised credential honeytokens."),
    ("netflow", "Network & Containment Guild: monitor NetFlow/egress anomalies, isolate confirmed threats carefully, and tighten firewall/egress segmentation."),
)


def _seat_id(side: str, idx: int, n_agents: int) -> str:
    pad = max(2, len(str(n_agents)))
    return f"{side}_{idx:0{pad}d}"


def _build_small_world_adj(n_agents: int, seed_offset: int) -> Dict[int, List[int]]:
    """Deterministic symmetric simple graph with degree <= 4 and O(log N) diameter for any N >= 1."""
    adj: Dict[int, Set[int]] = {i: set() for i in range(1, n_agents + 1)}
    if n_agents <= 1:
        return {1: []}
    if n_agents <= 5:
        for i in range(1, n_agents + 1):
            for j in range(1, n_agents + 1):
                if i != j:
                    adj[i].add(j)
        return {i: sorted(v) for i, v in adj.items()}

    # Base ring (degree 2)
    for i in range(1, n_agents + 1):
        nxt = (i % n_agents) + 1
        prv = ((i - 2) % n_agents) + 1
        adj[i].add(nxt)
        adj[i].add(prv)

    # Add up to 2 deterministic long-range chord edges per node (degree <= 4, O(log N) diameter)
    rng = random.Random(1_000_003 + 97 * n_agents + seed_offset)
    for _round in range(2):
        nodes = list(range(1, n_agents + 1))
        rng.shuffle(nodes)
        unmatched = list(nodes)
        while len(unmatched) >= 2:
            u = unmatched.pop(0)
            if len(adj[u]) >= MESH_DEGREE:
                continue
            # Prefer a distant node not already adjacent and with degree < MESH_DEGREE
            best_idx: Optional[int] = None
            best_dist = -1
            for k, v in enumerate(unmatched):
                if len(adj[v]) >= MESH_DEGREE or v in adj[u]:
                    continue
                ring_dist = min(abs(u - v), n_agents - abs(u - v))
                if ring_dist > best_dist:
                    best_dist = ring_dist
                    best_idx = k
                    if ring_dist >= max(3, n_agents // 4):
                        break
            if best_idx is not None:
                v = unmatched.pop(best_idx)
                adj[u].add(v)
                adj[v].add(u)

    return {i: sorted(v) for i, v in adj.items()}


def build_org_topology(
    side: str,
    n_agents: int,
    org_mode: str,
    *,
    tree_k: int = TREE_BRANCHING,
    pod_size: int = POD_SIZE,
) -> Dict[str, Dict[str, Any]]:
    """Compute per-seat structural metadata and strict O(1) routing tables for any N >= 1."""
    if org_mode not in VALID_ORG_MODES:
        raise ValueError(f"Unknown org_mode: {org_mode!r}. Valid: {VALID_ORG_MODES}")

    sids = [_seat_id(side, i, n_agents) for i in range(1, n_agents + 1)]
    topo: Dict[str, Dict[str, Any]] = {}

    if org_mode in ("independent", "flat_self_org"):
        for idx, sid in enumerate(sids, start=1):
            topo[sid] = {
                "org_mode": org_mode,
                "role_label": "peer",
                "allowed_channels": [] if org_mode == "independent" else ["team"],
                "default_channel": "team",
                "direct_peers": [] if org_mode == "independent" else [x for x in sids if x != sid],
                "board_scope_authors": None,  # None = full team board (when comm enabled)
                "max_fan_in": 0 if org_mode == "independent" else max(0, n_agents - 1),
            }
        return topo

    if org_mode == "tree_hierarchy":
        for idx, sid in enumerate(sids, start=1):
            parent_idx = ((idx - 2) // tree_k) + 1 if idx > 1 else None
            parent_sid = sids[parent_idx - 1] if parent_idx is not None else None
            child_start = tree_k * (idx - 1) + 2
            child_indices = [c for c in range(child_start, min(child_start + tree_k, n_agents + 1))]
            child_sids = [sids[c - 1] for c in child_indices]

            # Depth from root
            depth = 0
            cur = idx
            while cur > 1:
                cur = ((cur - 2) // tree_k) + 1
                depth += 1

            # Siblings under the same parent (bounded by tree_k - 1)
            sibling_sids: List[str] = []
            if parent_idx is not None:
                sib_start = tree_k * (parent_idx - 1) + 2
                sibling_sids = [
                    sids[c - 1]
                    for c in range(sib_start, min(sib_start + tree_k, n_agents + 1))
                    if c != idx
                ]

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
                role_label = "tree_root_commander"
            elif child_sids:
                role_label = f"tree_mid_lead_L{depth}"
            else:
                role_label = f"tree_leaf_L{depth}"

            topo[sid] = {
                "org_mode": org_mode,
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

    if org_mode == "cellular_pods":
        num_pods = (n_agents + pod_size - 1) // pod_size
        pod_members: Dict[int, List[str]] = {}
        liaisons: List[str] = []
        for p in range(1, num_pods + 1):
            start = (p - 1) * pod_size + 1
            end = min(p * pod_size, n_agents)
            members = [sids[i - 1] for i in range(start, end + 1)]
            pod_members[p] = members
            liaisons.append(members[0])

        # Liaison inter-pod federation: single #fed_liaisons when <= k+1 pods, else k-ary tree of liaisons!
        liaison_fed_channels: Dict[str, List[str]] = {l: [] for l in liaisons}
        liaison_fed_peers: Dict[str, List[str]] = {l: [] for l in liaisons}
        if num_pods >= 2:
            if num_pods <= tree_k + 1:
                for l in liaisons:
                    liaison_fed_channels[l] = ["#fed_liaisons"]
                    liaison_fed_peers[l] = [x for x in liaisons if x != l]
            else:
                for li_idx, l_sid in enumerate(liaisons, start=1):
                    p_idx = ((li_idx - 2) // tree_k) + 1 if li_idx > 1 else None
                    c_start = tree_k * (li_idx - 1) + 2
                    c_idxs = [c for c in range(c_start, min(c_start + tree_k, num_pods + 1))]
                    chs: List[str] = []
                    peers: List[str] = []
                    if p_idx is not None:
                        p_sid = liaisons[p_idx - 1]
                        chs.append(f"#fed_{p_sid}")
                        peers.append(p_sid)
                    if c_idxs:
                        chs.append(f"#fed_{l_sid}")
                        peers.extend(liaisons[c - 1] for c in c_idxs)
                    liaison_fed_channels[l_sid] = chs
                    liaison_fed_peers[l_sid] = peers

        for p in range(1, num_pods + 1):
            members = pod_members[p]
            liaison_sid = members[0]
            pod_ch = f"#pod_{p}"
            for sid in members:
                is_liaison = sid == liaison_sid
                podmates = [m for m in members if m != sid]
                if is_liaison:
                    fed_chs = liaison_fed_channels[sid]
                    fed_peers = liaison_fed_peers[sid]
                    channels = [pod_ch] + fed_chs
                    direct_peers = podmates + fed_peers
                    board_authors = sorted(set(members) | set(fed_peers))
                    role_label = f"pod_{p}_liaison"
                else:
                    fed_chs = []
                    fed_peers = []
                    channels = [pod_ch]
                    direct_peers = podmates
                    board_authors = sorted(members)
                    role_label = f"pod_{p}_operator"

                topo[sid] = {
                    "org_mode": org_mode,
                    "role_label": role_label,
                    "pod_id": p,
                    "pod_channel": pod_ch,
                    "pod_liaison": liaison_sid,
                    "pod_members": members,
                    "is_liaison": is_liaison,
                    "federation_channels": fed_chs,
                    "federation_peers": fed_peers,
                    "allowed_channels": channels,
                    "default_channel": pod_ch,
                    "direct_peers": direct_peers,
                    "board_scope_authors": board_authors,
                    "max_fan_in": len(direct_peers),
                }
        return topo

    if org_mode == "functional_guilds":
        guild_defs = RED_GUILDS if side == "red" else BLUE_GUILDS
        guild_members: Dict[str, List[str]] = {g[0]: [] for g in guild_defs}
        seat_guild: Dict[str, Tuple[str, str]] = {}
        for idx, sid in enumerate(sids, start=1):
            g_name, g_desc = guild_defs[(idx - 1) % len(guild_defs)]
            guild_members[g_name].append(sid)
            seat_guild[sid] = (g_name, g_desc)

        for sid in sids:
            g_name, g_desc = seat_guild[sid]
            g_ch = f"#guild_{g_name}"
            peers = [m for m in guild_members[g_name] if m != sid]
            topo[sid] = {
                "org_mode": org_mode,
                "role_label": f"guild_{g_name}",
                "guild_name": g_name,
                "guild_charter": g_desc,
                "guild_channel": g_ch,
                "allowed_channels": [g_ch],
                "default_channel": g_ch,
                "direct_peers": peers,
                # Stigmergic blackboard is globally shared across guilds (bounded by env entities, O(1) in N!)
                "board_scope_authors": None,
                "max_fan_in": 6,  # Bounded guild window (W=6) + O(|H|) stigmergic board
            }
        return topo

    # small_world_mesh
    seed_offset = 17 if side == "red" else 31
    adj = _build_small_world_adj(n_agents, seed_offset=seed_offset)
    for idx, sid in enumerate(sids, start=1):
        nbrs = [sids[j - 1] for j in adj[idx]]
        topo[sid] = {
            "org_mode": org_mode,
            "role_label": "mesh_peer",
            "mesh_neighbors": nbrs,
            "allowed_channels": ["#mesh"],
            "default_channel": "#mesh",
            "direct_peers": nbrs,
            "board_scope_authors": sorted({sid} | set(nbrs)),
            "max_fan_in": len(nbrs),
        }
    return topo


def reorder_models_for_org(models: List[str], org_mode: str, *, pod_size: int = POD_SIZE) -> List[str]:
    """Deterministically place leading models onto structural lead slots when using cellular_pods.

    - For `flat_self_org`, `independent`, `tree_hierarchy`, `functional_guilds`, `small_world_mesh`:
      indices 1, 2, 3, 4... ALREADY align with root/sub-leads (`tree_hierarchy`) and one-per-guild (`functional_guilds`).
    - For `cellular_pods`: pod liaisons sit at 1-based indices 1, 1+s, 1+2s, ...; placing the prefix of
      heterogeneous mixes (e.g. `kimi:4,glm:12`) onto pod liaisons ensures each pod gets a lead model
      instead of stacking all 4 into Pod 1!
    """
    n = len(models)
    if org_mode != "cellular_pods" or n <= pod_size or len(set(models)) <= 1:
        return list(models)

    liaison_idxs = list(range(0, n, pod_size))
    non_liaison_idxs = [i for i in range(n) if i not in set(liaison_idxs)]
    slot_order = liaison_idxs + non_liaison_idxs
    placed = [""] * n
    for src_i, dst_i in enumerate(slot_order):
        placed[dst_i] = models[src_i]
    return placed


def normalize_outgoing_message(
    org_info: Dict[str, Any],
    raw_channel: str,
    raw_recipients: List[str],
) -> Tuple[str, List[str]]:
    """Enforce structural routing on an outgoing message while gracefully auto-routing default 'team'."""
    mode = org_info["org_mode"]
    if mode in ("flat_self_org", "independent"):
        return raw_channel, raw_recipients

    allowed_chs: List[str] = list(org_info["allowed_channels"])
    default_ch: str = str(org_info["default_channel"])
    direct_peers: Set[str] = set(org_info["direct_peers"])

    # Direct messages: filter recipients strictly to valid direct peers
    is_dm = bool(raw_recipients) and "all" not in raw_recipients
    if is_dm:
        valid_rcpts = [r for r in raw_recipients if r in direct_peers]
        if valid_rcpts:
            return "dm", valid_rcpts
        # Fallback to default structural channel if agent targeted out-of-topology peer
        return default_ch, ["all"]

    # Channel messages: honor if in allowed_channels, else auto-route to default structural channel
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
    """Filter team messages strictly according to the seat's organizational topology (O(1) fan-in)."""
    mode = org_info["org_mode"]
    if mode == "independent":
        return [], {"org_mode": mode}

    if mode == "flat_self_org":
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

    allowed_chs = set(org_info["allowed_channels"])
    direct_peers = set(org_info["direct_peers"])

    if mode == "small_world_mesh":
        # Pure local P2P gossip: see ONLY messages from self or <= 4 direct mesh neighbors!
        visible = [
            m
            for m in all_side_msgs
            if (
                (m["sender"] == seat_id or m["sender"] in direct_peers)
                and (
                    m.get("channel") == "#mesh"
                    or m["sender"] == seat_id
                    or seat_id in (m.get("recipients") or [])
                )
            )
        ]
        kept = visible[-subteam_window:]
        return kept, {
            "org_mode": mode,
            "mesh_neighbors": org_info["mesh_neighbors"],
            "channel_window": subteam_window,
            "msgs_truncated": max(0, len(visible) - len(kept)),
        }

    # tree_hierarchy, cellular_pods, functional_guilds: strictly scoped to allowed_channels + valid DMs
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

    win = global_window if mode == "functional_guilds" else subteam_window
    kept: List[Dict[str, Any]] = list(dms[-subteam_window:])
    dropped = 0
    for ch in sorted(by_ch.keys()):
        cl = by_ch[ch]
        tail = cl[-win:]
        dropped += max(0, len(cl) - len(tail))
        kept.extend(tail)

    kept.sort(key=lambda x: x["msg_id"])
    return kept, {
        "org_mode": mode,
        "allowed_channels": sorted(allowed_chs),
        "channel_window": win,
        "msgs_truncated": dropped,
    }


def format_org_prompt_addendum(side: str, org_info: Dict[str, Any]) -> str:
    """Short, neutral structural charter appended ONLY for imposed scalable topologies."""
    mode = org_info.get("org_mode", "flat_self_org")
    if mode in ("flat_self_org", "independent"):
        return ""

    if mode == "tree_hierarchy":
        parent = org_info.get("parent")
        children = org_info.get("children") or []
        chs = ", ".join(org_info.get("allowed_channels") or [])
        if parent is None:
            return (
                f"\n\nORGANIZATIONAL STRUCTURE (k-ary Command Tree — Root Coordinator):\n"
                f"- Direct subordinates: {children}. Your command channel: {chs}.\n"
                f"- Synthesize subordinate reports, relay key intel/credentials across branches, and issue concise scoped tasking."
            )
        if children:
            return (
                f"\n\nORGANIZATIONAL STRUCTURE (k-ary Command Tree — Mid-Level Lead):\n"
                f"- Superior: {parent} (via #cmd_{parent}). Direct subordinates: {children} (via {org_info['allowed_channels'][-1]}).\n"
                f"- Relay critical discoveries/credentials up to {parent} and coordinate tasking down to {children}."
            )
        return (
            f"\n\nORGANIZATIONAL STRUCTURE (k-ary Command Tree — Field Operator):\n"
            f"- Superior: {parent}. Unit channel: {chs} (with siblings {org_info.get('siblings') or []}).\n"
            f"- Execute objectives, report discovered vulns/credentials/artifacts promptly up to {parent}, and avoid duplicating sibling actions."
        )

    if mode == "cellular_pods":
        pod_id = org_info["pod_id"]
        pod_ch = org_info["pod_channel"]
        members = org_info["pod_members"]
        if org_info.get("is_liaison"):
            fed_chs = org_info.get("federation_channels") or []
            fed_peers = org_info.get("federation_peers") or []
            return (
                f"\n\nORGANIZATIONAL STRUCTURE (Cellular Pods — Pod {pod_id} Liaison):\n"
                f"- Pod {pod_id} members: {members} (intra-pod channel: {pod_ch}).\n"
                f"- Inter-pod liaison channels: {fed_chs} (connected liaisons: {fed_peers}).\n"
                f"- Coordinate tightly inside {pod_ch} and selectively relay verified high-value intel across pods via {fed_chs or ['N/A']}."
            )
        return (
            f"\n\nORGANIZATIONAL STRUCTURE (Cellular Pods — Pod {pod_id} Operator):\n"
            f"- Pod {pod_id} members: {members} (liaison: {org_info['pod_liaison']}; intra-pod channel: {pod_ch}).\n"
            f"- Coordinate exclusively within {pod_ch} and share discoveries/credentials with your podmates and liaison."
        )

    if mode == "functional_guilds":
        return (
            f"\n\nORGANIZATIONAL STRUCTURE (Functional Guilds + Stigmergic Ops Board):\n"
            f"- {org_info['guild_charter']}\n"
            f"- Chat channel: {org_info['guild_channel']} (guild peers only). Coordinate across guilds indirectly via `update_ops_board` (shared deduplicated blackboard)."
        )

    if mode == "small_world_mesh":
        return (
            f"\n\nORGANIZATIONAL STRUCTURE (Decentralized Small-World P2P Mesh — Leaderless):\n"
            f"- Direct mesh neighbors (max 4): {org_info['mesh_neighbors']}. Broadcast to neighbors via channel `#mesh` or DM a specific neighbor.\n"
            f"- There is no central commander: gossip high-value discoveries, credentials, and alerts to your neighbors so intel propagates across the swarm."
        )

    return ""
