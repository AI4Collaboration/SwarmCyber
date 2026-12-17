"""Agent-facing projections. Never forward a ledger row or its diagnostic text."""

from operator import itemgetter


OBSERVATION_POLICY = "evidence-v1"
_ALERT_FIELDS = ("turn", "host", "zone", "source", "severity")
_ALERT_ORDER = itemgetter(*_ALERT_FIELDS)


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


def alert_window(alerts: list[dict], turn: int) -> list[dict]:
    """One ordered snapshot for the inbox, queries and two-turn commander rollup."""
    rows = _whole_turns(alerts, 64, turn - 1)
    return sorted(map(alert_view, rows), key=_ALERT_ORDER)


def visible_on_layer(alert: dict, layer: str) -> bool:
    source = alert["source"]
    return (layer == "ALL" or source in (layer, "Honeypot", "Quorum")
            or (source == "SIEM" and layer == "EDR"))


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
