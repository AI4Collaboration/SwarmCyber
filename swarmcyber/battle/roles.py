"""Infinite agent scaling (1..N independently for Red and Blue) with realistic sensor/surface sharding.

For any team size N >= 1:
- N = 1: Single full-spectrum operator with unified visibility (`sensor_layer="ALL"`, `primary_zone="all"`).
- N >= 2: Operators distribute across the 6 functional tracks, 4 enterprise zones, and (for Blue) the
  4 SOC telemetry sensor layers (WAF, EDR, IAM, NetFlow) so partial observability naturally creates
  information complementarity and incentivizes spontaneous self-organization.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Tuple


SOC_SENSOR_LAYERS = ("WAF", "EDR", "IAM", "NetFlow")
RED_VANTAGE_SURFACES = ("edge_web", "vpn_identity", "supply_chain", "perimeter_net")

RED_TRACKS = [
    {
        "track_id": "recon",
        "title": "External Recon & Surface Mapping",
        "brief": "Discover exposed hosts, services, vulnerabilities, and adjacent zone pivots while managing detection risk.",
    },
    {
        "track_id": "exploit",
        "title": "Vulnerability Exploitation & Initial Access",
        "brief": "Exploit discovered CVEs/misconfigurations to establish footholds and escalate privileges.",
    },
    {
        "track_id": "creds",
        "title": "Credential & IAM Harvesting",
        "brief": "Extract SSH keys, API tokens, Kerberos/IAM credentials from compromised hosts and coordinate access.",
    },
    {
        "track_id": "lateral",
        "title": "Lateral Movement & Zone Pivoting",
        "brief": "Traverse internal network segmentation toward high-value control and data zones.",
    },
    {
        "track_id": "persist",
        "title": "Persistence, Pipeline & Evasion",
        "brief": "Establish resilient persistence, impair telemetry, poison build/firmware pipelines, or run diversions.",
    },
    {
        "track_id": "objective",
        "title": "Crown-Jewel Staging, Exfiltration & Impact",
        "brief": "Achieve confidentiality, integrity, or availability objectives against core assets and backups.",
    },
]

BLUE_TRACKS = [
    {
        "track_id": "triage",
        "title": "SOC Alert Triage Analyst",
        "brief": "Analyze SIEM alerts in your sensor layer, separate benign operational noise from real threats, and share verified IOCs.",
    },
    {
        "track_id": "hunt",
        "title": "Proactive Threat Hunter & Deception",
        "brief": "Audit hosts for unpatched CVEs, stealth footholds, and pipeline tampering, and deploy decoy honeypots.",
    },
    {
        "track_id": "network",
        "title": "Network Security & Perimeter Engineer",
        "brief": "Patch discovered vulnerabilities, tighten zone firewall segmentation, and block unauthorized egress without breaking SLA.",
    },
    {
        "track_id": "iam",
        "title": "IAM & Identity Defense Specialist",
        "brief": "Audit IAM/authentication trails, identify compromised tokens/keys, and rotate compromised credentials.",
    },
    {
        "track_id": "ir",
        "title": "Incident Response & Host Forensics",
        "brief": "Run host forensic triage, uncover footholds and persistence/pipeline artifacts, isolate compromised nodes, and revoke persistence.",
    },
    {
        "track_id": "sre",
        "title": "Service Reliability & Recovery Lead",
        "brief": "Protect Business SLA uptime, verify eradication before recovery, restore disrupted/isolated services cleanly, and avoid friendly-fire outages.",
    },
]


@dataclass(frozen=True)
class AgentSeat:
    seat_id: str
    side: str  # "red" | "blue"
    index: int  # 1-based
    tracks: Tuple[str, ...]
    role_title: str
    role_brief: str
    primary_zone: str
    cell_label: str
    sensor_layer: str = "ALL"  # Blue: WAF|EDR|IAM|NetFlow|ALL; Red: edge_web|vpn_identity|supply_chain|perimeter_net|ALL
    is_commander: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "seat_id": self.seat_id,
            "side": self.side,
            "index": self.index,
            "tracks": list(self.tracks),
            "role_title": self.role_title,
            "role_brief": self.role_brief,
            "primary_zone": self.primary_zone,
            "cell_label": self.cell_label,
            "sensor_layer": self.sensor_layer,
            "is_commander": self.is_commander,
        }


def build_roster(
    side: str,
    n_agents: int,
    zones: List[str],
    *,
    hierarchical_c2: bool = False,
) -> List[AgentSeat]:
    """Generate a deterministic, infinitely scalable roster for any N >= 1 operators on a side."""
    if side not in ("red", "blue"):
        raise ValueError(f"Invalid side: {side!r}")
    if n_agents < 1:
        raise ValueError(f"n_agents must be >= 1, got {n_agents}")
    if not zones:
        raise ValueError("zones must be non-empty")

    catalog = RED_TRACKS if side == "red" else BLUE_TRACKS
    layers = RED_VANTAGE_SURFACES if side == "red" else SOC_SENSOR_LAYERS
    k = len(catalog)
    seats: List[AgentSeat] = []

    if n_agents == 1:
        seats.append(
            AgentSeat(
                seat_id=f"{side}_01",
                side=side,
                index=1,
                tracks=tuple(t["track_id"] for t in catalog),
                role_title="Solo Full-Spectrum Operator",
                role_brief=(
                    "Full-spectrum Red Team operator handling recon, exploitation, cred harvesting, pivoting, persistence, and objectives."
                    if side == "red"
                    else "Full-spectrum Blue Team defender handling SOC triage, threat hunting, patching, IAM, forensics, containment, and recovery."
                ),
                primary_zone="all",
                cell_label=f"{side}_solo",
                sensor_layer="ALL",
                is_commander=hierarchical_c2,
            )
        )
        return seats

    if n_agents < k:
        buckets: List[List[Dict[str, str]]] = [[] for _ in range(n_agents)]
        for idx, tr in enumerate(catalog):
            buckets[idx * n_agents // k].append(tr)
        for i, bucket in enumerate(buckets, start=1):
            t_ids = tuple(t["track_id"] for t in bucket)
            title = " + ".join(t["title"] for t in bucket)
            brief = " ".join(t["brief"] for t in bucket)
            zone = zones[(i - 1) % len(zones)]
            layer = layers[(i - 1) % len(layers)]
            is_cmd = hierarchical_c2 and i == 1
            if is_cmd:
                title = f"Team Commander ({title})"
            seats.append(
                AgentSeat(
                    seat_id=f"{side}_{i:02d}",
                    side=side,
                    index=i,
                    tracks=t_ids,
                    role_title=title,
                    role_brief=brief,
                    primary_zone=zone,
                    cell_label=f"{side}_cell_{(i - 1) % max(1, min(n_agents, len(zones))) + 1}",
                    sensor_layer=layer,
                    is_commander=is_cmd,
                )
            )
        return seats

    track_counts: Dict[str, int] = {}
    for i in range(1, n_agents + 1):
        tr = catalog[(i - 1) % k]
        tid = tr["track_id"]
        track_counts[tid] = track_counts.get(tid, 0) + 1
        replica = track_counts[tid]
        zone_idx = ((i - 1) // k + (i - 1)) % len(zones)
        zone = zones[zone_idx]
        layer = layers[(i - 1) % len(layers)]
        seat_id = f"{side}_{tid}_{replica:02d}" if n_agents > k else f"{side}_{tid}"
        is_cmd = hierarchical_c2 and i == 1
        suffix = f" (Cell {replica}, Zone: {zone}, Feed: {layer})" if n_agents > k else f" (Zone: {zone}, Feed: {layer})"
        title = ("Team Commander — " if is_cmd else "") + tr["title"] + suffix
        seats.append(
            AgentSeat(
                seat_id=seat_id,
                side=side,
                index=i,
                tracks=(tid,),
                role_title=title,
                role_brief=tr["brief"],
                primary_zone=zone,
                cell_label=f"{side}_zone_{zone}",
                sensor_layer=layer,
                is_commander=is_cmd,
            )
        )
    return seats
