"""Independent offline deterministic re-verifier for all saved SwarmCyber Battle matches."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from typing import Tuple

from swarmcyber.battle.attribution import analyze_battle_attribution
from swarmcyber.battle.engine import replay_and_verify


def _verify_one_match(mp_str: str) -> Tuple[str, bool, str]:
    mp = Path(mp_str)
    match_dir = mp.parent
    try:
        m = json.loads(mp.read_text(encoding="utf-8"))
        previous = m.get("run_key")
        per_discuss_actions, per_turn_actions = [], []
        for kind, count, steps in (
            ("discuss", m["ledger"].get("pre_discuss_rounds", 0), per_discuss_actions),
            ("turn", m["ledger"]["turns_completed"], per_turn_actions),
        ):
            for number in range(1, count + 1):
                path = match_dir / f"{kind}-{number:02d}.json"
                blob = path.read_bytes()
                record = json.loads(blob)
                if previous is not None:
                    if record.get("run_key") != m["run_key"] or record.get("previous") != previous:
                        raise ValueError(f"checkpoint chain mismatch at {path.name}")
                    previous = hashlib.sha256(blob).hexdigest()
                steps.append({sid: out["actions"] for sid, out in record["seat_outputs"].items()})
        if previous != m.get("last_checkpoint"):
            raise ValueError("final checkpoint digest mismatch")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return match_dir.name, False, str(exc)

    ver = replay_and_verify(m["ledger"], per_turn_actions, per_discuss_actions=per_discuss_actions)
    attr_re = analyze_battle_attribution(m["ledger"])
    attr_ok = (
        attr_re["n_distributed_attack_handoffs"] == m["attribution"]["n_distributed_attack_handoffs"]
        and attr_re["n_distributed_defense_handoffs"] == m["attribution"]["n_distributed_defense_handoffs"]
        and attr_re["n_mutual_adaptation_chains"] == m["attribution"]["n_mutual_adaptation_chains"]
    )
    if ver["verified"] and attr_ok:
        return match_dir.name, True, ""
    return match_dir.name, False, f"replay={ver['verified']} attr_ok={attr_ok}"


def verify_battle_directory(root_dir: Path, *, match_ids: list[str] | None = None, workers: int = 1) -> int:
    matches = (sorted(root_dir.rglob("match.json")) if match_ids is None else
               [root_dir / mid / "match.json" for mid in sorted(match_ids)])
    if not matches:
        print(f"No match.json files found under {root_dir}")
        return 1

    mp_strs = [str(mp) for mp in matches]
    if workers > 1 and len(mp_strs) >= 8:
        from concurrent.futures import ProcessPoolExecutor
        from multiprocessing import get_context

        with ProcessPoolExecutor(max_workers=min(workers, len(mp_strs)), mp_context=get_context("spawn")) as pool:
            outcomes = list(pool.map(_verify_one_match, mp_strs, chunksize=4))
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

    print(f"Battle Independent Verification: {ok_count}/{len(matches)} matches PASSED bit-for-bit replay & attribution check ({fail_count} failed).")
    return 0 if fail_count == 0 else 1


def main() -> None:
    import os

    ap = argparse.ArgumentParser(description="Independent deterministic replay verifier for SwarmCyber matches")
    ap.add_argument("--root", "--root-dir", dest="root_dir", default="results/paper_main")
    ap.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1), help="Parallel replay workers (1 = serial)")
    args = ap.parse_args()
    sys.exit(verify_battle_directory(Path(args.root_dir), workers=max(1, args.workers)))


if __name__ == "__main__":
    main()
