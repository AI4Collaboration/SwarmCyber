"""Roster identities, observation layers, and model assignments."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

SOC_SENSOR_LAYERS = ("WAF", "EDR", "IAM", "NetFlow")
_LEGACY_RED_SURFACES = ("edge_web", "vpn_identity", "supply_chain", "perimeter_net")


def format_seat_id(side: str, index: int, team_size: int) -> str:
    """Use one-based indices and the team's own width, including in saved records."""
    width = max(2, len(str(team_size)))
    return f"{side}_{index:0{width}d}"


@dataclass(frozen=True, slots=True)
class AgentSeat:
    seat_id: str
    side: str  # "red" | "blue"
    index: int  # 1-based
    sensor_layer: str = "ALL"

    def to_dict(self) -> dict[str, Any]:
        return {
            "seat_id": self.seat_id,
            "side": self.side,
            "index": self.index,
            "sensor_layer": self.sensor_layer,
        }


def model_groups(spec: str, n_agents: int, default_model: str) -> list[tuple[str, int]]:
    """Validate counts before allocating seats. Preserve order and repeated model names."""
    if n_agents < 1:
        raise ValueError("n_agents must be positive")
    if not spec or not spec.strip():
        return [(default_model, n_agents)]
    groups = []
    total = 0
    for raw_part in spec.split(","):
        part = raw_part.strip()
        if not part:
            continue
        name, sep, raw_count = part.rpartition(":")
        name = name.strip() if sep else part
        count = int(raw_count) if sep else 1
        if not name or count < 1:
            raise ValueError(f"Expected a model name and positive count in {part!r}")
        total += count
        groups.append((name, count))
    if total != n_agents:
        raise ValueError(f"Model mix {spec!r} specifies {total} seats, expected {n_agents}")
    return groups


def parse_model_mix(spec: str, n_agents: int, default_model: str) -> list[str]:
    """Expand a validated mix into one ordered assignment per seat."""
    groups = model_groups(spec, n_agents, default_model)
    if len(groups) == 1:
        return [groups[0][0]] * n_agents
    return [name for name, count in groups for _ in range(count)]


def build_roster(
    side: str,
    n_agents: int,
    zones: list[str],
    *,
    obs_mode: str = "sharded",
    legacy_red_surfaces: bool = False,
    lossless_small_b: bool = False,
) -> list[AgentSeat]:
    """Build the ordered roster without assigning organizational roles."""
    if side not in ("red", "blue"):
        raise ValueError(f"Invalid side: {side!r}")
    if n_agents < 1:
        raise ValueError(f"n_agents must be >= 1, got {n_agents}")
    if not zones:
        raise ValueError("zones must be non-empty")

    # Red seats receive zero prescribed role/surface labels so division of labor emerges purely via self-organization.
    # Blue sharded seats receive distinct telemetry feeds (WAF/EDR/IAM/NetFlow), or ALL in shared mode.
    if side == "blue" and n_agents > 1 and obs_mode != "shared":
        if lossless_small_b and n_agents == 2:
            layers: tuple[str, ...] = ("WAF+NetFlow", "EDR+IAM")
        elif lossless_small_b and n_agents == 3:
            layers = ("WAF", "EDR", "IAM+NetFlow")
        else:
            layers = SOC_SENSOR_LAYERS
    elif side == "red" and legacy_red_surfaces and n_agents > 1 and obs_mode != "shared":
        layers = _LEGACY_RED_SURFACES
    else:
        layers = ("ALL",)
    return [
        AgentSeat(format_seat_id(side, i, n_agents), side, i, layers[(i - 1) % len(layers)])
        for i in range(1, n_agents + 1)
    ]
