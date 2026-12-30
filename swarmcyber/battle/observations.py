"""Agent-facing projections. Never forward a ledger row or its diagnostic text."""

import hashlib
from operator import itemgetter

from swarmcyber.serialization import compact_json

OBSERVATION_POLICY = "evidence-v2"
_ALERT_FIELDS = ("turn", "host", "zone", "source", "severity")
alert_key = itemgetter(*_ALERT_FIELDS)

# The same ordered fields define what is allowed and how it is serialized.
# Place static fields in _SCENARIO (cached in `system`), slow-changing shared
# catalogs ahead of fast-changing turn fields in SHARED_TURN_STATE, and all
# seat/layer-sharded fields in SEAT_STATE so teammates share an identical prefix.
_SCENARIO = (
    "scenario_id", "side", "max_turns", "blue_prep_turns", "team_size", "comm_enabled",
    "obs_mode", "budget_mode", "team_action_cap", "zones", "fail2ban_policy",
    "account_lockout_policy", "mission",
)
_TURN_SHARED = (
    "phase", "total_discuss_rounds", "active_fail2ban_bans",
    "team_ops_board", "active_team_claims", "team_inbox", "channel_status",
    "turn", "discuss_round",
)
_BLUE_INFRA = (
    "in_prep_phase", "egress_blocked_zones", "allowed_routes",
    "credentials_catalog", "active_account_lockouts",
)
_SEAT = ("seat", "teammates", "org_structure", "commander_sitrep", "turn_protocol_state", "recent_own_results")
_FIELDS = {
    "red": (
        _SCENARIO,
        _TURN_SHARED,
        (*_SEAT, "active_account_lockouts", "known_hosts", "available_credentials"),
    ),
    "blue": (
        (*_SCENARIO, "business_requirements", "operational_capacity", "internal_ops_memo"),
        (*_BLUE_INFRA, *_TURN_SHARED),
        (*_SEAT, "asset_inventory", "siem_inbox_window", "recent_siem_alerts", "recent_forensic_reports", "recent_iam_reports",
         "recent_siem_query_results", "known_persistence_artifacts", "compliance_audit_status"),
    ),
}
_PUBLIC_KEYS = {side: frozenset().union(*groups) for side, groups in _FIELDS.items()}


def validate_observation(obs: dict, seat_id: str, side: str) -> None:
    """Check ownership and reject unreviewed fields before any policy sees them."""
    seat = obs["seat"]
    if obs["side"] != side or seat["side"] != side or seat["seat_id"] != seat_id:
        raise ValueError("Observation does not belong to the requested seat")
    if not obs.keys() <= _PUBLIC_KEYS[side]:
        raise ValueError(f"Unexpected {side} observation fields: {sorted(obs.keys() - _PUBLIC_KEYS[side])}")


def observation_blocks(obs: dict) -> tuple[dict, dict, dict]:
    """Return scenario, turn and seat blocks in stable prompt order."""
    return tuple({k: obs[k] for k in fields if k in obs} for fields in _FIELDS[obs["side"]])


def encoded_observation(obs: dict) -> tuple[tuple[str, ...], str]:
    """Fingerprint the same ordered UTF-8 blocks used to build a decision input."""
    blocks = tuple(map(compact_json, observation_blocks(obs)))
    digest = hashlib.sha256()
    for block in blocks:
        digest.update(block.encode("utf-8"))
        digest.update(b"\n")
    return blocks, digest.hexdigest()


def window_counts(count: int, displayed: int) -> dict:
    """Counts are for already scoped rows, not the private event stream."""
    return {"count": count, "displayed": displayed, "omitted": count - displayed, "truncated": displayed < count}


def _whole_turns(rows: list[dict], limit: int, since: int) -> list[dict]:
    """Include the entire boundary turn: slicing before sorting leaks append order."""
    start = max(0, len(rows) - limit)
    if start:
        boundary = min(since, rows[start]["turn"])
        while start and rows[start - 1]["turn"] >= boundary:
            start -= 1
    return rows[start:]


def alert_view(alert: dict) -> dict:
    # The sequence ID, indicator and free text all identify the event generator.
    return {key: alert[key] for key in _ALERT_FIELDS}


def alert_window(alerts: list[dict], turn: int, *, deduplicate: bool = False) -> list[dict]:
    """One ordered snapshot for the inbox, queries and two-turn commander rollup."""
    rows = _whole_turns(alerts, 64, turn - 1)
    ordered = sorted(map(alert_view, rows), key=alert_key)
    if not deduplicate:
        return ordered
    counts: dict[tuple, int] = {}
    views: dict[tuple, dict] = {}
    for row in ordered:
        key = alert_key(row)
        counts[key] = counts.get(key, 0) + 1
        views.setdefault(key, row)
    return [
        {**views[key], "count": n} if n > 1 else views[key]
        for key, n in counts.items()
    ]


def select_recent_alerts(scoped: list[dict], turn: int, limit: int) -> list[dict]:
    """Keep latest-turn Honeypot/Quorum alerts from ever being evicted by ordinary alert floods."""
    if len(scoped) <= limit:
        return list(scoped)
    pinned = [a for a in scoped if a["turn"] == turn and a["source"] in ("Honeypot", "Quorum")]
    if len(pinned) >= limit:
        return pinned[-limit:]
    others = [a for a in scoped if not (a["turn"] == turn and a["source"] in ("Honeypot", "Quorum"))]
    kept = others[-(limit - len(pinned)) :] + pinned
    return sorted(kept, key=alert_key)


def visible_on_layer(alert: dict, layer: str) -> bool:
    source = alert["source"]
    if layer == "ALL" or source in ("Honeypot", "Quorum"):
        return True
    parts = layer.split("+")
    return source in parts or (source == "SIEM" and "EDR" in parts)


def audit_view(event: dict) -> dict:
    return {
        "turn": event["turn"],
        "host": event.get("host") or event.get("target_host"),
        "cred_id": event["cred_id"],
        "outcome": event["outcome"],
    }


def audit_window(events: list[dict], turn: int) -> list[dict]:
    # Retain the private rows for scoring, but order and select by evidence only.
    rows = _whole_turns(events, 40, turn)
    return sorted(rows, key=lambda e: tuple(audit_view(e).values()))[-40:]


def edr_status(host: dict) -> str:
    return "offline" if host["edr_impaired"] else ("active" if host["edr_installed"] else "none")


def recent_batch(rows: list[dict], turn: int, keep: int) -> list[dict]:
    """Compact older history, never the results of the most recent submission."""
    start = max(0, len(rows) - keep)
    while start and rows[start - 1]["turn"] == turn:
        start -= 1
    return rows[start:]


def action_result(record: dict) -> dict:
    """The agent owns its submission and status, not the evaluator's explanation."""
    return {
        "turn": record["turn"],
        "type": record["type"],
        **({"params": record["params"]} if record.get("params") else {}),
        "status": record["status"],
    }
