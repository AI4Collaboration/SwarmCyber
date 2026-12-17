"""Independent offline deterministic re-verifier for all saved SwarmCyber Battle matches."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Iterator, Tuple

from swarmcyber.battle.attribution import analyze_battle_attribution
from swarmcyber.battle.engine import replay_and_verify
from swarmcyber.battle.reports import check_summary
from swarmcyber.battle.turns import ACTION_MODE
from swarmcyber.usage import add_usage


def _verify(mp: Path) -> None:
    m = json.loads(mp.read_bytes())
    check_summary(m)
    ledger = m["ledger"]
    previous = m.get("run_key")
    bound = previous is not None
    usage = {"red": {}, "blue": {}}
    failed = {"red": 0, "blue": 0}

    def steps(kind: str, count: int) -> Iterator[dict]:
        # Replay consumes discussion records first, then turns. Hash and count
        # each checkpoint on the same read without retaining earlier responses.
        nonlocal previous
        for number in range(1, count + 1):
            path = mp.parent / f"{kind}-{number:02d}.json"
            blob = path.read_bytes()
            record = json.loads(blob)
            outputs = record["seat_outputs"]
            if bound:
                if record.get("run_key") != m["run_key"] or record.get("previous") != previous:
                    raise ValueError(f"checkpoint chain mismatch at {path.name}")
                previous = hashlib.sha256(blob).hexdigest()
                for sid, out in outputs.items():
                    if out["seat_id"] != sid or out["model"] != m["seat_models"][sid]:
                        raise ValueError(f"seat or model mismatch at {path.name}: {sid}")
                    side = out["side"]
                    add_usage(usage[side], out.get("usage") or {})
                    failed[side] += bool(out.get("error"))
            yield {sid: out["actions"] for sid, out in outputs.items()}

    # Records made before batched turns did not store per-turn action counts.
    check_logs = bound and ledger["budget_mode"] == ACTION_MODE
    if check_logs and (not isinstance(m.get("turn_logs"), list) or not isinstance(m.get("discuss_logs", []), list)):
        raise ValueError("Invalid turn or discussion logs")
    ver = replay_and_verify(
        ledger, steps("turn", ledger["turns_completed"]),
        per_discuss_actions=steps("discuss", ledger.get("pre_discuss_rounds", 0)),
        check_ledger=bound,
        expected_turn_logs=m["turn_logs"] if check_logs else None,
        expected_discuss_logs=m.get("discuss_logs", []) if check_logs else None,
    )
    if previous != m.get("last_checkpoint"):
        raise ValueError("final checkpoint digest mismatch")
    if not ver["verified"] or (bound and ver != m["replay_verification"]):
        raise ValueError("replay verification mismatch")
    if bound and (usage != m["usage"] or failed != m["failed_responses"]):
        raise ValueError("checkpoint usage or failure totals mismatch")
    attribution = analyze_battle_attribution(ledger)
    if bound:
        if attribution != m["attribution"]:
            raise ValueError("attribution mismatch")
    else:
        # Original records predate the additional attribution fields.
        for field in ("n_distributed_attack_handoffs", "n_distributed_defense_handoffs", "n_mutual_adaptation_chains"):
            if attribution[field] != m["attribution"][field]:
                raise ValueError(f"attribution mismatch: {field}")


def _verify_one_match(mp_str: str) -> Tuple[str, bool, str]:
    mp = Path(mp_str)
    try:
        _verify(mp)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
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
