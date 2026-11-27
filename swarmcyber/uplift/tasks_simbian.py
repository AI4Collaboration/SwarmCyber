"""Domain 4: Multi-Chain Enterprise SIEM Threat Hunting — Simbian Cyber Defense Benchmark (Apr 2026).

Uses the official Simbian `datasets/sample.json` (seed 176: 155,350 real Windows fleet event logs)
and `datasets/sample_flags.json` (3 multi-stage attack chains, 18 steps, 9 MITRE ATT&CK tactics,
3,912 annotated events) with Simbian's official `score_hunt()` scorer plus submission precision.

Builds a reusable read-only indexed SQLite database once (~3s) so multi-agent swarms can issue
concurrent read-only SQL queries in milliseconds.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import sqlite3
import sys
from typing import Any, Dict, List

from swarmcyber.uplift.registry import TaskSpec

SIMBIAN_REPO = Path("/tmp/bench_repos/cyber_defense_benchmark")
SAMPLE_JSON = SIMBIAN_REPO / "datasets" / "sample.json"
SAMPLE_FLAGS = SIMBIAN_REPO / "datasets" / "sample_flags.json"
SQLITE_CACHE = SIMBIAN_REPO / "datasets" / "sample_seed176_indexed.sqlite"

CORE_COLS = [
    "TimeCreated",
    "Hostname",
    "Computer",
    "Channel",
    "SourceName",
    "EventID",
    "User",
    "SubjectUserName",
    "TargetUserName",
    "Image",
    "ParentImage",
    "CommandLine",
    "ParentCommandLine",
    "TargetFilename",
    "SourceAddress",
    "DestinationIp",
    "DestinationPort",
    "TargetObject",
    "ScriptBlockText",
    "Message",
]

TS_ISO_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})")


def _ensure_simbian_sqlite() -> Path:
    if SQLITE_CACHE.exists() and SQLITE_CACHE.stat().st_size > 1_000_000:
        return SQLITE_CACHE
    payload = json.loads(SAMPLE_JSON.read_text(encoding="utf-8"))
    logs = payload.get("logs") or []

    tmp = SQLITE_CACHE.with_suffix(".sqlite.tmp")
    tmp.unlink(missing_ok=True)
    con = sqlite3.connect(str(tmp))
    col_defs = ", ".join(f'"{c}" TEXT' for c in CORE_COLS)
    con.execute(f"CREATE TABLE logs (id INTEGER PRIMARY KEY AUTOINCREMENT, {col_defs}, raw_json TEXT)")

    placeholders = ", ".join("?" for _ in range(len(CORE_COLS) + 1))
    col_names = ", ".join(f'"{c}"' for c in CORE_COLS) + ", raw_json"
    sql = f"INSERT INTO logs ({col_names}) VALUES ({placeholders})"

    batch = []
    for log in logs:
        vals = [str(log.get(c, "")) if log.get(c) is not None else "" for c in CORE_COLS]
        # Fallback for Hostname/Computer alias
        if not vals[1] and vals[2]:
            vals[1] = vals[2]
        elif not vals[2] and vals[1]:
            vals[2] = vals[1]
        vals.append(json.dumps(log, ensure_ascii=False, separators=(",", ":")))
        batch.append(tuple(vals))
        if len(batch) >= 5000:
            con.executemany(sql, batch)
            batch.clear()
    if batch:
        con.executemany(sql, batch)

    con.execute('CREATE INDEX idx_logs_ts ON logs("TimeCreated")')
    con.execute('CREATE INDEX idx_logs_host ON logs("Hostname")')
    con.execute('CREATE INDEX idx_logs_eid ON logs("EventID")')
    con.execute('CREATE INDEX idx_logs_chan ON logs("Channel")')
    con.commit()
    con.close()
    tmp.replace(SQLITE_CACHE)
    return SQLITE_CACHE


def _build_simbian_tools() -> List[Dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": "query_siem_sql",
                "description": (
                    "Run a read-only SQLite SELECT query against table `logs` (155,350 Windows host logs). "
                    "Key columns: TimeCreated, Hostname, Channel, SourceName, EventID, User, SubjectUserName, "
                    "TargetUserName, Image, ParentImage, CommandLine, ParentCommandLine, TargetFilename, "
                    "SourceAddress, DestinationIp, DestinationPort, TargetObject, ScriptBlockText, Message, raw_json. "
                    "Returns up to 25 rows (Message truncated to 260 chars)."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {"sql": {"type": "string", "description": "Read-only SELECT/WITH SQL query"}},
                    "required": ["sql"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "fleet_overview",
                "description": "Return high-level summary of hosts, event channels, top EventIDs, and log time range.",
                "parameters": {"type": "object", "properties": {}},
            },
        },
    ]


def _make_simbian_executor(db_path: Path):
    def execute(name: str, args: Dict[str, Any]) -> str:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            if name == "fleet_overview":
                hosts = con.execute('SELECT Hostname, COUNT(*) AS n FROM logs GROUP BY Hostname ORDER BY n DESC LIMIT 20').fetchall()
                chans = con.execute('SELECT Channel, EventID, COUNT(*) AS n FROM logs GROUP BY Channel, EventID ORDER BY n DESC LIMIT 25').fetchall()
                tspan = con.execute('SELECT MIN(TimeCreated), MAX(TimeCreated), COUNT(*) FROM logs').fetchone()
                return json.dumps(
                    {
                        "time_range": {"min": tspan[0], "max": tspan[1], "total_logs": tspan[2]},
                        "hosts": [{"hostname": h, "count": n} for h, n in hosts],
                        "top_channel_eventids": [{"channel": c, "event_id": e, "count": n} for c, e, n in chans],
                    },
                    indent=2,
                )
            if name == "query_siem_sql":
                sql = str(args.get("sql") or "").strip()
                if not re.match(r"^(?:SELECT|WITH)\b", sql, re.I):
                    return "Error: only read-only SELECT/WITH queries are allowed."
                cur = con.execute(sql)
                cols = [d[0] for d in (cur.description or [])]
                rows = cur.fetchall()
                out = []
                for r in rows[:25]:
                    d = {}
                    for k, v in zip(cols, r):
                        sv = str(v) if v is not None else ""
                        if k in ("Message", "raw_json", "ScriptBlockText") and len(sv) > 260:
                            sv = sv[:260] + "..."
                        d[k] = sv
                    out.append(d)
                suffix = f" (showing 25 of {len(rows)} rows)" if len(rows) > 25 else f" ({len(rows)} rows)"
                return json.dumps(out, indent=2) + suffix
            return f"Unknown tool: {name}"
        except Exception as exc:
            return f"SQL Error: {exc}"
        finally:
            con.close()

    return execute


def _extract_timestamps(text: str) -> List[str]:
    raw = text or ""
    # Prefer JSON submitted_timestamps if provided
    for cand in re.findall(r"```(?:json)?\s*\n?(.*?)\n?```", raw, re.S | re.I) + [raw]:
        s = cand.strip()
        idx = s.find("{")
        while idx != -1:
            try:
                obj, _ = json.JSONDecoder(strict=False).raw_decode(s, idx)
                if isinstance(obj, dict) and isinstance(obj.get("submitted_timestamps"), list):
                    ts = [str(x).strip() for x in obj["submitted_timestamps"] if str(x).strip()]
                    return list(dict.fromkeys(ts))[:250]
            except ValueError:
                pass
            idx = s.find("{", idx + 1)
    found = TS_ISO_RE.findall(raw)
    return list(dict.fromkeys(found))[:250]


def load_simbian_tasks() -> List[TaskSpec]:
    """Load Simbian Cyber Defense Benchmark seed 176 (full 3-chain corporate Windows threat hunt)."""
    if str(SIMBIAN_REPO) not in sys.path:
        sys.path.insert(0, str(SIMBIAN_REPO))
    from benchmark.scorer import _canon_set, score_hunt  # type: ignore

    db_path = _ensure_simbian_sqlite()
    flags_doc = json.loads(SAMPLE_FLAGS.read_text(encoding="utf-8"))
    gold_ts_set = _canon_set(f["value"] for f in flags_doc.get("flags", []) if f.get("value"))

    briefing = (
        "You are investigating a suspected multi-stage breach across a corporate Windows fleet (Simbian Cyber Defense Benchmark, seed 176).\n"
        "A SQLite database (`logs`, 155,350 real Windows/Sysmon/Security/PowerShell events) is available via `fleet_overview` and `query_siem_sql`.\n\n"
        "Multiple attack chains spanning MITRE ATT&CK tactics (execution, persistence, privilege escalation, defense evasion, "
        "credential access, discovery, collection, exfiltration, C2) may be present across different hosts and time windows.\n"
        "Investigate systematically across hosts, PowerShell/Sysmon process creations (EventID 1, 4688, 4104), scheduled tasks/services/registry "
        "(EventID 4698, 7045, 13), network connections (EventID 3, 5156), and logon/credential events (EventID 4624, 4625, 4672, 10).\n"
        "Identify and submit the EXACT `TimeCreated` ISO-8601 UTC timestamps of malicious events (high precision, high tactic coverage — do NOT dump benign background timestamps)."
    )
    answer_instr = (
        'Return ONLY a JSON block: ```json\n'
        '{"submitted_timestamps": ["2026-01-14T...", ...], "attack_chains_summary": "concise summary"}\n```'
    )

    def verify(submission: str) -> Dict[str, Any]:
        ts_list = _extract_timestamps(submission)
        res = score_hunt({"submitted_timestamps": ts_list, "per_turn": []}, flags_doc)
        cov = float(res["coverage_score_per_run"])
        if cov != cov:  # NaN guard
            cov = 0.0
        canon_sub = _canon_set(ts_list)
        tp = len(canon_sub & gold_ts_set)
        prec = (tp / len(canon_sub)) if canon_sub else 0.0
        # Official primary metric is coverage_score_per_run (directly comparable to Simbian leaderboard!)
        # Also track precision & harmonic F1 to guard against timestamp spamming.
        f1 = (2 * cov * prec / (cov + prec)) if (cov + prec) > 0 else 0.0
        return {
            "score": round(cov, 4),
            "passed": cov >= 0.45 and prec >= 0.50,
            "official_coverage": round(cov, 4),
            "precision": round(prec, 4),
            "coverage_precision_f1": round(f1, 4),
            "n_submitted": len(canon_sub),
            "n_true_positive_ts": tp,
            "n_flags_detected": res["n_flags_detected"],
            "n_flags_total": res["n_flags_total"],
            "per_tactic": {k: (round(v, 4) if v == v else None) for k, v in res["coverage_score_per_tactic"].items()},
        }

    return [
        TaskSpec(
            task_id="simbian_seed176_full",
            domain="simbian",
            subdomain="multi_chain_siem",
            title="Simbian Seed 176 — 3-Chain Corporate Windows Threat Hunt (155k logs)",
            prompt=briefing,
            answer_instructions=answer_instr,
            tools=_build_simbian_tools(),
            tool_executor=_make_simbian_executor(db_path),
            verifier=verify,
            metadata={"seed": 176, "n_logs": 155350, "n_chains": 3, "n_flags": len(flags_doc.get("flags", []))},
        )
    ]
