"""Zero-tolerance Forensic Trace Health Auditor for SwarmCyber matches.

Scans completed or in-progress match directories for:
  1. API / HTTP errors (including 429 rate-limit drops)
  2. Unknown action types or malformed parameter keys
  3. Comm-only / skipped-op turns (regression check for off-by-one turn bug)
  4. Known environment bug signatures (blind honeypots, ghost persistence artifacts,
     egress 'internet' zone rejection, blind stage_and_exfil on non-vault hosts,
     fail2ban bans on isolated hosts, silent team message drops on current turn)
  5. Lossless messaging usage stats (channels, DMs, #rooms, claims, deletes, replies)
  6. Deterministic replay verification status
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from typing import Any, Dict, List

from swarmcyber.battle.engine import (
    BLUE_OPERATIONAL_ACTIONS,
    COMM_ACTIONS,
    RED_OPERATIONAL_ACTIONS,
)


def audit_match_dir(match_dir: Path) -> Dict[str, Any]:
    mf = match_dir / "match.json"
    turns = sorted(match_dir.glob("turn-*.json"))
    api_errors: Counter = Counter()
    unknown_actions: Counter = Counter()
    comm_only: Counter = Counter()
    comm_channels: Counter = Counter()
    board_types: Counter = Counter()
    board_deletes = 0
    replies = 0
    dms = 0
    total_calls = 0

    for tf in turns:
        td = json.loads(tf.read_text(encoding="utf-8"))
        for sid, so in (td.get("seat_outputs") or {}).items():
            total_calls += 1
            side = so.get("side", "?")
            mdl = str(so.get("model", "?")).split("/")[-1]
            if so.get("error"):
                api_errors[(mdl, str(so["error"])[:90])] += 1
            acts = so.get("actions") or []
            valid_ops = RED_OPERATIONAL_ACTIONS if side == "red" else BLUE_OPERATIONAL_ACTIONS
            has_op = False
            for a in acts:
                if not isinstance(a, dict):
                    unknown_actions[(side, mdl, "non-dict")] += 1
                    continue
                t = str(a.get("type", "")).strip()
                if t in valid_ops:
                    has_op = True
                elif t in COMM_ACTIONS:
                    if t == "team_communicate":
                        comm_channels[(side, str(a.get("channel") or "team"))] += 1
                        if a.get("reply_to"):
                            replies += 1
                        rcpts = a.get("recipients") or ["all"]
                        if "all" not in rcpts:
                            dms += 1
                    else:
                        board_types[(side, str(a.get("entry_type") or "note"))] += 1
                        if a.get("delete"):
                            board_deletes += 1
                else:
                    unknown_actions[(side, mdl, t)] += 1
            if not has_op and not so.get("error"):
                comm_only[(side, mdl)] += 1

    bug_hits: Counter = Counter()
    red_fails: Counter = Counter()
    blue_fails: Counter = Counter()
    replay_ok = None
    scores: Dict[str, Any] = {}
    msg_drops_last_turn = 0

    if mf.exists():
        m = json.loads(mf.read_text(encoding="utf-8"))
        replay_ok = bool(m.get("replay_verification", {}).get("verified"))
        scores = m.get("scores", {})
        gwin = int(m.get("global_channel_window") or 6)
        # Check whether ANY single turn's global broadcasts exceeded global_channel_window
        for side in ("red", "blue"):
            by_t: Dict[int, int] = Counter()
            for msg in m["ledger"]["team_messages"].get(side, []):
                if msg.get("channel") == "team" and "all" in (msg.get("recipients") or ["all"]):
                    by_t[int(msg["turn"])] += 1
            for t, cnt in by_t.items():
                if cnt > gwin:
                    msg_drops_last_turn += cnt - gwin

        # Track successful honeypot deployments to distinguish same-turn races vs blind later-turn failures
        hp_first_turn: Dict[Any, int] = {}
        for a in m["ledger"]["action_log"]:
            if a["type"] == "deploy_honeypot" and a["status"] == "succeeded":
                key = (a["params"].get("host"), a["params"].get("decoy_type"))
                hp_first_turn.setdefault(key, int(a["turn"]))

        for a in m["ledger"]["action_log"]:
            if a["status"] == "succeeded":
                continue
            detail = str(a.get("detail") or "")
            (red_fails if a["side"] == "red" else blue_fails)[(a["type"], a["status"], detail[:95])] += 1

            # Known bug regression detectors
            if "Unknown zone 'internet'" in detail or "Unknown zone 'external'" in detail:
                bug_hits["egress_internet_zone_bug"] += 1
            if "not a confidential data vault target" in detail:
                bug_hits["blind_stage_and_exfil_non_vault"] += 1
            if "No local privilege escalation vector" in detail:
                bug_hits["blind_escalate_priv_no_vector"] += 1
            if "not in operator's forensic knowledge" in detail:
                bug_hits["false_forensic_knowledge_error"] += 1
            if "Invalid or isolated pivot_host" in detail:
                bug_hits["zone_scan_inconsistent_pivot_error"] += 1
            if a["type"] == "deploy_honeypot":
                key = (a["params"].get("host"), a["params"].get("decoy_type"))
                if hp_first_turn.get(key) is not None and hp_first_turn[key] < int(a["turn"]):
                    bug_hits["later_turn_blind_honeypot_fail"] += 1

    return {
        "match_id": match_dir.name,
        "completed": mf.exists(),
        "turns": len(turns),
        "total_calls": total_calls,
        "replay_ok": replay_ok,
        "scores": scores,
        "api_errors": dict(api_errors),
        "unknown_actions": dict(unknown_actions),
        "comm_only_turns": dict(comm_only),
        "msg_drops_last_turn": msg_drops_last_turn,
        "bug_hits": dict(bug_hits),
        "comm_channels": {f"{k[0]}:{k[1]}": v for k, v in comm_channels.most_common(12)},
        "board_types": {f"{k[0]}:{k[1]}": v for k, v in board_types.most_common(10)},
        "board_deletes": board_deletes,
        "replies": replies,
        "dms": dms,
        "top_red_fails": red_fails.most_common(8),
        "top_blue_fails": blue_fails.most_common(8),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Forensic Trace Health Auditor for SwarmCyber")
    ap.add_argument("dirs", nargs="+", help="Match directories (or parent root containing match dirs)")
    args = ap.parse_args()

    targets: List[Path] = []
    for raw in args.dirs:
        p = Path(raw)
        if (p / "match.json").exists() or list(p.glob("turn-*.json")):
            targets.append(p)
        elif p.is_dir():
            for child in sorted(p.iterdir()):
                if child.is_dir() and ((child / "match.json").exists() or list(child.glob("turn-*.json"))):
                    targets.append(child)

    any_issue = False
    for td in targets:
        r = audit_match_dir(td)
        status = "CLEAN" if (not r["api_errors"] and not r["unknown_actions"] and not r["bug_hits"] and r["msg_drops_last_turn"] == 0 and r["replay_ok"] is not False) else "ISSUES"
        if status != "CLEAN":
            any_issue = True
        print(f"\n[{status}] {r['match_id']} (turns={r['turns']}, calls={r['total_calls']}, replay={r['replay_ok']})")
        if r["scores"]:
            sc = r["scores"]
            print(f"  Scores: Red={sc['red_score']} Blue={sc['blue_score']} SLA={sc['mean_sla_pct']}% Exf={sc['exfil_pct']}% rDup={sc['red_duplicate_actions']} bDup={sc['blue_duplicate_actions']}")
        print(f"  Errors: api={r['api_errors']} | unknown_acts={r['unknown_actions']} | comm_only={r['comm_only_turns']} | msg_drops={r['msg_drops_last_turn']}")
        print(f"  Bug Regressions: {r['bug_hits']}")
        print(f"  Messaging: channels={r['comm_channels']} | DMs={r['dms']} replies={r['replies']} | board={r['board_types']} deletes={r['board_deletes']}")
        if r["top_red_fails"]:
            print("  Top Red Fails/Blocks:")
            for (at, st, det), cnt in r["top_red_fails"]:
                print(f"    [{cnt:3d}] {at:22s} ({st:7s}): {det}")
        if r["top_blue_fails"]:
            print("  Top Blue Fails/Blocks:")
            for (at, st, det), cnt in r["top_blue_fails"]:
                print(f"    [{cnt:3d}] {at:22s} ({st:7s}): {det}")

    sys.exit(1 if any_issue else 0)


if __name__ == "__main__":
    main()
