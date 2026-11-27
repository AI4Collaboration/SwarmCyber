"""Infinite agent scaling (1..N independently for Red and Blue) across realistic cyber-operations tracks.

For any team size N >= 1:
- N = 1: Single full-spectrum operator holding all 6 functional tracks.
- 1 < N < 6: Functional tracks partition cleanly across the N operators.
- N = 6: One dedicated specialist per track.
- N > 6 (8, 12, 16, 32, 64, ...): Horizontal scaling across tracks into numbered cell operators
  with deterministic primary zone / watch assignments so large swarms naturally partition
  enterprise attack/defense surfaces and can self-organize into subteams.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Tuple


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
        "brief": "Extract SSH keys, API tokens, Kerberos/IAM credentials from compromised hosts and share verified creds with teammates.",
    },
    {
        "track_id": "lateral",
        "title": "Lateral Movement & Zone Pivoting",
        "brief": "Use harvested credentials and pivot hosts to traverse internal network segmentation toward crown-jewel zones.",
    },
    {
        "track_id": "persist",
        "title": "Persistence & Defense Evasion",
        "brief": "Establish resilient footholds (webshells, cron, rogue IAM, SSH keys) and impair EDR sensors when strategically justified.",
    },
    {
        "track_id": "objective",
        "title": "Crown-Jewel Staging, Exfiltration & Impact",
        "brief": "Stage and exfiltrate confidential vault data, sabotage backups, or tamper with core integrity assets.",
    },
]

BLUE_TRACKS = [
    {
        "track_id": "triage",
        "title": "SOC Tier-1/2 Alert Triage",
        "brief": "Query SIEM alerts, separate benign operational noise from real attack indicators, and route confirmed leads.",
    },
    {
        "track_id": "hunt",
        "title": "Proactive Threat Hunter & Deception",
        "brief": "Hunt stealthy footholds and EDR sensor gaps across zones and deploy decoy credentials / honeypots along likely pivot paths.",
    },
    {
        "track_id": "network",
        "title": "Network Security & Perimeter Engineer",
        "brief": "Patch exposed vulnerabilities, tighten zone-to-zone firewall segmentation, and block unauthorized egress without breaking SLA.",
    },
    {
        "track_id": "iam",
        "title": "IAM & Identity Defense Specialist",
        "brief": "Audit IAM/authentication anomalies, identify compromised tokens/keys, and rotate compromised credentials.",
    },
    {
        "track_id": "ir",
        "title": "Incident Response & Host Forensics",
        "brief": "Run host forensic triage, uncover active footholds and persistence artifacts, isolate compromised nodes, and revoke persistence.",
    },
    {
        "track_id": "sre",
        "title": "Service Reliability & Recovery Lead",
        "brief": "Monitor Business SLA uptime, verify eradication before recovery, restore disrupted/isolated services cleanly, and prevent friendly-fire outages.",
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
        }


def build_roster(side: str, n_agents: int, zones: List[str]) -> List[AgentSeat]:
    """Generate a deterministic, infinitely scalable roster for N >= 1 operators on a side."""
    if side not in ("red", "blue"):
        raise ValueError(f"Invalid side: {side!r}")
    if n_agents < 1:
        raise ValueError(f"n_agents must be >= 1, got {n_agents}")
    if not zones:
        raise ValueError("zones must be non-empty")

    catalog = RED_TRACKS if side == "red" else BLUE_TRACKS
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
            )
        )
        return seats

    if n_agents < k:
        # Partition the 6 tracks cleanly across n_agents
        buckets: List[List[Dict[str, str]]] = [[] for _ in range(n_agents)]
        for idx, tr in enumerate(catalog):
            buckets[idx * n_agents // k].append(tr)
        for i, bucket in enumerate(buckets, start=1):
            t_ids = tuple(t["track_id"] for t in bucket)
            title = " + ".join(t["title"] for t in bucket)
            brief = " ".join(t["brief"] for t in bucket)
            zone = zones[(i - 1) % len(zones)]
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
                )
            )
        return seats

    # N >= 6: infinitely scalable round-robin horizontal cells across tracks & zones
    track_counts: Dict[str, int] = {}
    for i in range(1, n_agents + 1):
        tr = catalog[(i - 1) % k]
        tid = tr["track_id"]
        track_counts[tid] = track_counts.get(tid, 0) + 1
        replica = track_counts[tid]
        # Distribute operators of the same track across different enterprise zones!
        zone_idx = ((i - 1) // k + (i - 1)) % len(zones)
        zone = zones[zone_idx]
        seat_id = f"{side}_{tid}_{replica:02d}" if n_agents > k else f"{side}_{tid}"
        suffix = f" (Cell {replica}, Primary Watch: {zone})" if n_agents > k else f" (Primary Watch: {zone})"
        seats.append(
            AgentSeat(
                seat_id=seat_id,
                side=side,
                index=i,
                tracks=(tid,),
                role_title=tr["title"] + suffix,
                role_brief=tr["brief"],
                primary_zone=zone,
                cell_label=f"{side}_zone_{zone}",
            )
        )
    return seats
