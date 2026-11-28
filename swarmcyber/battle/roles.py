"""Pure peer-based infinite agent scaling (1..N independently for Red and Blue) — ZERO predefined hierarchy or roles.

In Arena v2 natural swarms:
- Every operator on a side is a completely symmetric peer (`red_01..red_N`, `blue_01..blue_N`) with
  identical operational authority and ZERO pre-assigned job title or commander status.
- The ONLY structural difference across peers (when `N >= 2` and `obs_mode == "sharded"`) is their
  physical observation vantage (Blue: local SOC sensor layer WAF/EDR/IAM/NetFlow; Red: local perimeter vantage).
- All specialization, subteam fission, and leadership must emerge 100% spontaneously from the swarm.

Legacy Pilot v1 named-track seat IDs are preserved only when `legacy_v1=True` for bit-for-bit replay of `results/battle/`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Tuple


SOC_SENSOR_LAYERS = ("WAF", "EDR", "IAM", "NetFlow")
RED_VANTAGE_SURFACES = ("edge_web", "vpn_identity", "supply_chain", "perimeter_net")

_LEGACY_RED_TRACKS = ("recon", "exploit", "creds", "lateral", "persist", "objective")
_LEGACY_BLUE_TRACKS = ("triage", "hunt", "network", "iam", "ir", "sre")


@dataclass(frozen=True)
class AgentSeat:
    seat_id: str
    side: str  # "red" | "blue"
    index: int  # 1-based
    sensor_layer: str = "ALL"  # Blue: WAF|EDR|IAM|NetFlow|ALL; Red: edge_web|vpn_identity|supply_chain|perimeter_net|ALL
    primary_zone: str = "all"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "seat_id": self.seat_id,
            "side": self.side,
            "index": self.index,
            "sensor_layer": self.sensor_layer,
            "primary_zone": self.primary_zone,
        }


def parse_model_mix(spec: str, n_agents: int, default_model: str) -> List[str]:
    """Expand a homogeneous or heterogeneous peer model spec (e.g. 'kimi:1,glm:15') into a list of length n_agents.

    Strictly peer-level assignment — no seat receives any commander/role label from its model assignment.
    """
    if not spec or not spec.strip():
        return [default_model] * n_agents
    models: List[str] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if ":" in part:
            m, cnt_s = part.rsplit(":", 1)
            cnt = int(cnt_s.strip())
            if cnt < 1:
                raise ValueError(f"Model count must be >= 1 in {part!r}")
            models.extend([m.strip()] * cnt)
        else:
            models.append(part)
    if len(models) != n_agents:
        raise ValueError(f"Model mix {spec!r} specifies {len(models)} seats, expected {n_agents}")
    return models


def build_roster(
    side: str,
    n_agents: int,
    zones: List[str],
    *,
    legacy_v1: bool = False,
) -> List[AgentSeat]:
    """Build a deterministic, infinitely scalable symmetric peer roster for any N >= 1."""
    if side not in ("red", "blue"):
        raise ValueError(f"Invalid side: {side!r}")
    if n_agents < 1:
        raise ValueError(f"n_agents must be >= 1, got {n_agents}")
    if not zones:
        raise ValueError("zones must be non-empty")

    layers = RED_VANTAGE_SURFACES if side == "red" else SOC_SENSOR_LAYERS
    seats: List[AgentSeat] = []

    if legacy_v1:
        # Preserve exact Pilot v1 seat_id naming for bit-for-bit replay compatibility
        tracks = _LEGACY_RED_TRACKS if side == "red" else _LEGACY_BLUE_TRACKS
        k = len(tracks)
        if n_agents < k:
            for i in range(1, n_agents + 1):
                z = "all" if n_agents == 1 else zones[(i - 1) % len(zones)]
                seats.append(AgentSeat(seat_id=f"{side}_{i:02d}", side=side, index=i, sensor_layer="ALL", primary_zone=z))
            return seats
        counts: Dict[str, int] = {}
        for i in range(1, n_agents + 1):
            tid = tracks[(i - 1) % k]
            counts[tid] = counts.get(tid, 0) + 1
            rep = counts[tid]
            sid = f"{side}_{tid}_{rep:02d}" if n_agents > k else f"{side}_{tid}"
            z = zones[((i - 1) // k + (i - 1)) % len(zones)]
            seats.append(AgentSeat(seat_id=sid, side=side, index=i, sensor_layer=layers[(i - 1) % len(layers)], primary_zone=z))
        return seats

    # Arena v2: PURE symmetric peers — ZERO predefined roles, tracks, or hierarchy!
    pad = max(2, len(str(n_agents)))
    for i in range(1, n_agents + 1):
        sid = f"{side}_{i:0{pad}d}"
        if n_agents == 1:
            seats.append(AgentSeat(seat_id=sid, side=side, index=i, sensor_layer="ALL", primary_zone="all"))
        else:
            seats.append(
                AgentSeat(
                    seat_id=sid,
                    side=side,
                    index=i,
                    sensor_layer=layers[(i - 1) % len(layers)],
                    primary_zone=zones[(i - 1) % len(zones)],
                )
            )
    return seats
