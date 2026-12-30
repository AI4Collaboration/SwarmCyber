"""Evaluator-only projections of replayed decisions. Never retain input text here."""

from __future__ import annotations

import hashlib
import json
from itertools import islice
from pathlib import Path
from typing import TYPE_CHECKING

from swarmcyber.battle.observations import (
    OBSERVATION_POLICY,
    alert_key,
    encoded_observation,
    window_counts,
)
from swarmcyber.battle.traces import TraceMismatch
from swarmcyber.serialization import compact_json
from swarmcyber.storage import atomic_output

if TYPE_CHECKING:
    from swarmcyber.battle.engine import CyberBattleEngine

INPUT_FILE = "input_audit.jsonl"


def _fingerprint(text: str) -> dict:
    data = text.encode("utf-8")
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def _query_counts(reports: list[dict]) -> dict:
    """Count the displayed pages, not the entire retained log or unique events."""
    return window_counts(sum(r["count"] for r in reports), sum(r["displayed"] for r in reports))


def visible_evidence(eng: CyberBattleEngine, obs: dict) -> bool:
    """Is an incident-linked signal in this Blue input? This does not infer recognition."""
    if obs["known_persistence_artifacts"]:
        return True
    for row in (*obs["asset_inventory"], *obs["recent_forensic_reports"]):
        if (row.get("edr_status") == "offline" or row.get("integrity_intact") is False
                or row.get("backup_intact") is False or row.get("persistence_artifacts")):
            return True

    # recent_batch returns a suffix of this analyst's reports. Use the private
    # page flag, not the full-query hit or a join on ambiguous public IAM fields.
    sid = obs["seat"]["seat_id"]
    audits = (a["state_changes"][0] for a in reversed(eng._own_actions_by_actor[sid])
              if a["type"] == "inspect_iam_audit" and a["status"] == "succeeded")
    if any(a["malicious_returned"] for a in islice(audits, len(obs["recent_iam_reports"]))):
        return True

    # One public alert group can combine multiple raw events. Count it once if
    # any contributing event is true, and only if that group is actually shown.
    shown = {alert_key(a) for a in obs["recent_siem_alerts"]}
    for report in obs.get("recent_siem_query_results", ()):
        shown.update(alert_key(a) for a in report["alerts"])
    return any(a["_ground_truth"]["is_true_positive"] and alert_key(a) in shown for a in eng.alerts)


class InputAudit:
    """One ordered record per presented seat decision, not per provider attempt."""

    def __init__(self) -> None:
        self.rows: list[dict] = []
        self.first_visible_turn: int | None = None

    def record(self, eng: CyberBattleEngine, obs: dict, out: dict, instructions: str | None) -> None:
        blocks, digest = encoded_observation(obs)
        seat = obs["seat"]
        row = {
            "observation_policy": OBSERVATION_POLICY,
            "turn": obs["turn"],
            "discuss_round": obs.get("discuss_round"),
            "seat_id": seat["seat_id"],
            "side": obs["side"],
            "obs_mode": obs["obs_mode"],
            "sensor_layer": seat["sensor_layer"],
            "obs_digest": digest,
            "blocks": {k: _fingerprint(text) for k, text in zip(("scenario", "shared", "seat"), blocks, strict=True)},
        }
        if out.get("obs_digest") != digest:
            raise TraceMismatch(f"observation digest mismatch at turn {obs['turn']} for {seat['seat_id']}")
        if instructions is not None:
            row["instructions"] = _fingerprint(instructions)
            if row["instructions"]["sha256"] != out.get("instructions_digest"):
                raise TraceMismatch(f"instruction digest mismatch for {seat['seat_id']}")
        if obs["side"] == "blue":
            row["inbox"] = window_counts(obs["siem_inbox_window"]["count"], len(obs["recent_siem_alerts"]))
            row["siem"] = _query_counts(obs.get("recent_siem_query_results", []))
            row["iam"] = _query_counts(obs["recent_iam_reports"])
            if obs["turn"] > 0 and self.first_visible_turn is None and visible_evidence(eng, obs):
                self.first_visible_turn = obs["turn"]
        self.rows.append(row)

    def timing(self, ledger: dict) -> dict:
        return {
            "first_inspection_hit_turn": ledger["metrics"]["first_blue_true_detection_turn"],
            "first_visible_evidence_turn": self.first_visible_turn,
        }

    def write(self, directory: Path) -> None:
        with atomic_output(directory / INPUT_FILE) as stream:
            for row in self.rows:
                stream.write((compact_json(row) + "\n").encode("utf-8"))

    def verify(self, directory: Path, match: dict) -> None:
        if match.get("evidence_timing") != self.timing(match["ledger"]):
            raise TraceMismatch("evidence timing disagrees with replay")
        path = directory / INPUT_FILE
        if not path.is_file():
            raise TraceMismatch(f"missing {INPUT_FILE}")
        with path.open("rb") as stream:
            for i, row in enumerate(self.rows, 1):
                try:
                    saved = json.loads(next(stream))
                except (StopIteration, ValueError) as exc:
                    raise TraceMismatch(f"{INPUT_FILE}: missing or malformed row {i}") from exc
                if saved != row:
                    raise TraceMismatch(f"{INPUT_FILE}: replay mismatch at row {i}")
            if next(stream, None) is not None:
                raise TraceMismatch(f"{INPUT_FILE}: extra row")
