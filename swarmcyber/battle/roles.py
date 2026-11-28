"""Pure peer-based infinite agent scaling (1..N independently for Red and Blue) — ZERO predefined roles or hierarchy."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List


SOC_SENSOR_LAYERS = ("WAF", "EDR", "IAM", "NetFlow")
RED_VANTAGE_SURFACES = ("edge_web", "vpn_identity", "supply_chain", "perimeter_net")


@dataclass(frozen=True)
class AgentSeat:
    seat_id: str
    side: str  # "red" | "blue"
    index: int  # 1-based
    sensor_layer: str = "ALL"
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
    """Expand a homogeneous or heterogeneous peer model spec (e.g. 'kimi:1,glm:15') into a list of length n_agents."""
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


def build_roster(side: str, n_agents: int, zones: List[str]) -> List[AgentSeat]:
    """Build a deterministic, infinitely scalable symmetric peer roster for any N >= 1."""
    if side not in ("red", "blue"):
        raise ValueError(f"Invalid side: {side!r}")
    if n_agents < 1:
        raise ValueError(f"n_agents must be >= 1, got {n_agents}")
    if not zones:
        raise ValueError("zones must be non-empty")

    layers = RED_VANTAGE_SURFACES if side == "red" else SOC_SENSOR_LAYERS
    pad = max(2, len(str(n_agents)))
    seats: List[AgentSeat] = []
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
