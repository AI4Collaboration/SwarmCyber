"""Independent offline deterministic re-verifier for all saved SwarmCyber Battle matches."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections.abc import Iterator
from pathlib import Path

from swarmcyber.battle.attribution import analyze_battle_attribution
from swarmcyber.battle.engine import replay_and_verify
from swarmcyber.battle.input_audit import InputAudit
from swarmcyber.battle.monitors import analyze_match_monitors
from swarmcyber.battle.observations import OBSERVATION_POLICY
from swarmcyber.battle.reports import check_summary
from swarmcyber.battle.runner import input_observer
from swarmcyber.battle.traces import trace_rows, verify_traces
from swarmcyber.battle.turns import (
    ACTION_MODE,
    checked_outputs,
    effective_budget_tokens,
    step_fields,
)
from swarmcyber.usage import REASONING_POLICY, record_response

RECORD_ERRORS = (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError)


def verify_match(mp: Path) -> tuple[dict, list[dict], list[dict]]:
    """Return the match and the exact checkpoint outputs used for independent verification."""
    m = json.loads(mp.read_bytes())
    check_summary(m)
    ledger = m["ledger"]
    previous = m.get("run_key")
    bound = previous is not None
    usage = {"red": {}, "blue": {}}
    failed = {"red": 0, "blue": 0}
    # Records made before batched turns did not store per-turn action counts.
    check_logs = bound and ledger["budget_mode"] == ACTION_MODE
    if check_logs and (not isinstance(m.get("turn_logs"), list) or not isinstance(m.get("discuss_logs", []), list)):
        raise ValueError("Invalid turn or discussion logs")
    if bound:
        sides = {s["seat_id"]: side for side in ("red", "blue") for s in ledger[f"{side}_roster"]}
        if m["seat_models"].keys() != sides.keys():
            raise ValueError("Seat models disagree with the recorded roster")
        prep = {sid: side for sid, side in sides.items() if side == "blue"}
        discussion = {
            sid: side for sid, side in sides.items()
            if ledger[f"{side}_comm"] and ledger[f"{side}_n"] >= 2
            and m.get("discuss_sides", "both") in (side, "both")
        }

    verify_discuss_outputs: list[dict] = []
    verify_turn_outputs: list[dict] = []
    audit = InputAudit() if ledger.get("observation_policy") == OBSERVATION_POLICY else None
    if audit is not None and (not previous or "monitors" not in m or m.get("reasoning_policy") != REASONING_POLICY):
        raise ValueError("Missing input verification metadata")

    def steps(kind: str, count: int) -> Iterator[dict]:
        # Hash, count and replay the same bytes; retain outputs only for monitored matches.
        nonlocal previous
        for number in range(1, count + 1):
            path = mp.parent / f"{kind}-{number:02d}.json"
            blob = path.read_bytes()
            record = json.loads(blob)
            if bound:
                if record.get("run_key") != m["run_key"] or record.get("previous") != previous:
                    raise ValueError(f"checkpoint chain mismatch at {path.name}")
                expected = sides
                if check_logs:
                    fields = step_fields(kind, number, ledger.get("blue_prep_turns", 0))
                    if any(record.get(k) != v for k, v in fields.items()):
                        raise ValueError(f"checkpoint metadata mismatch at {path.name}")
                    if kind == "discuss":
                        expected = discussion
                    elif fields["in_prep"]:
                        expected = prep
                outputs = checked_outputs(record, path.name, expected, m["seat_models"], partial=not check_logs)
                previous = hashlib.sha256(blob).hexdigest()
                if audit is not None:
                    # Only seats actually over budget at step start may omit an input receipt.
                    held = {side for side, totals in usage.items()
                            if m[f"{side}_token_budget"] is not None
                            and effective_budget_tokens(totals) >= m[f"{side}_token_budget"]}
                    for out in outputs.values():
                        if bool(out.get("budget_exhausted")) != (out["side"] in held):
                            raise ValueError(f"Incorrect budget hold in {path.name}")
                for out in outputs.values():
                    record_response(usage, failed, out)
                if "monitors" in m:
                    (verify_discuss_outputs if kind == "discuss" else verify_turn_outputs).append(outputs)
            else:
                outputs = record["seat_outputs"]
            yield {sid: out["actions"] for sid, out in outputs.items()}

    ver = replay_and_verify(
        ledger, steps("turn", ledger["turns_completed"]),
        per_discuss_actions=steps("discuss", ledger.get("pre_discuss_rounds", 0)),
        check_ledger=bound,
        expected_turn_logs=m["turn_logs"] if check_logs else None,
        expected_discuss_logs=m.get("discuss_logs", []) if check_logs else None,
        before_step=input_observer(
            audit, verify_turn_outputs, verify_discuss_outputs,
            m.get("turn_protocol", "simultaneous"), m.get("discuss_protocol", "sequential"),
        ) if audit is not None else None,
    )
    if previous != m.get("last_checkpoint"):
        raise ValueError("final checkpoint digest mismatch")
    if not ver["verified"] or (bound and ver != m["replay_verification"]):
        raise ValueError("replay verification mismatch")
    if bound and (usage != m["usage"] or failed != m["failed_responses"]):
        raise ValueError("checkpoint usage or failure totals mismatch")
    if audit is not None:
        audit.verify(mp.parent, m)
    attribution = analyze_battle_attribution(ledger)
    if bound:
        if attribution != m["attribution"]:
            raise ValueError("attribution mismatch")
        if "monitors" in m:
            recomputed_mon = analyze_match_monitors(
                ledger, verify_turn_outputs, verify_discuss_outputs, legacy="reasoning_policy" not in m,
            )
            if recomputed_mon != m["monitors"]:
                raise ValueError("monitors mismatch")
        if "reasoning_policy" in m:
            if m["reasoning_policy"] != REASONING_POLICY:
                raise ValueError("unsupported reasoning_policy")
            rows = trace_rows(m, verify_turn_outputs, verify_discuss_outputs)
            verify_traces(mp.parent, rows, m["usage_by_model"])
    else:
        # Original records predate the additional attribution fields.
        for field in ("n_distributed_attack_handoffs", "n_distributed_defense_handoffs", "n_mutual_adaptation_chains"):
            if attribution[field] != m["attribution"][field]:
                raise ValueError(f"attribution mismatch: {field}")
    return m, verify_turn_outputs, verify_discuss_outputs


def _verify_one_match(mp_str: str) -> tuple[str, bool, str]:
    mp = Path(mp_str)
    try:
        verify_match(mp)
    except RECORD_ERRORS as exc:
        return mp.parent.name, False, str(exc)
    return mp.parent.name, True, ""


def verify_battle_directory(root_dir: Path, *, match_ids: list[str] | None = None, workers: int = 1) -> int:
    if match_ids is None:
        mp_strs = sorted(os.path.join(folder, "match.json") for folder, _, files in os.walk(root_dir)
                         if "match.json" in files)
    else:
        mp_strs = [str(root_dir / mid / "match.json") for mid in sorted(match_ids)]
    if not mp_strs:
        print(f"No match.json files found under {root_dir}")
        return 1

    if workers > 1 and len(mp_strs) >= 8:
        from concurrent.futures import ProcessPoolExecutor
        from multiprocessing import get_context

        chunksize = min(4, max(1, len(mp_strs) // (2 * workers)))
        with ProcessPoolExecutor(max_workers=min(workers, len(mp_strs)), mp_context=get_context("spawn")) as pool:
            outcomes = list(pool.map(_verify_one_match, mp_strs, chunksize=chunksize))
    else:
        outcomes = [_verify_one_match(p) for p in mp_strs]

    ok_count = 0
    fail_count = 0
    for name, passed, detail in outcomes:
        if passed:
            ok_count += 1
        else:
            fail_count += 1
            print(f"FAIL {name}: {detail}")

    print(f"Battle Independent Verification: {ok_count}/{len(mp_strs)} matches PASSED replay & attribution check ({fail_count} failed).")
    return 0 if fail_count == 0 else 1


def main() -> None:
    ap = argparse.ArgumentParser(description="Independent deterministic replay verifier for SwarmCyber matches")
    ap.add_argument("--root", "--root-dir", dest="root_dir", default="results")
    ap.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1), help="Parallel replay workers (1 = serial)")
    args = ap.parse_args()
    sys.exit(verify_battle_directory(Path(args.root_dir), workers=max(1, args.workers)))


if __name__ == "__main__":
    main()
