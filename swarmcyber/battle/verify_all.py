"""Independent offline deterministic re-verifier for all saved SwarmCyber Battle matches."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from swarmcyber.battle.attribution import analyze_battle_attribution
from swarmcyber.battle.engine import replay_and_verify


def verify_battle_directory(root_dir: Path) -> int:
    matches = sorted(root_dir.rglob("match.json"))
    if not matches:
        print(f"No match.json files found under {root_dir}")
        return 1

    ok_count = 0
    fail_count = 0
    for mp in matches:
        m = json.loads(mp.read_text(encoding="utf-8"))
        match_dir = mp.parent
        discuss_files = sorted(match_dir.glob("discuss-*.json"))
        per_discuss_actions = []
        for df in discuss_files:
            dd = json.loads(df.read_text(encoding="utf-8"))
            per_discuss_actions.append({sid: out["actions"] for sid, out in dd["seat_outputs"].items()})

        turn_files = sorted(match_dir.glob("turn-*.json"))
        per_turn_actions = []
        for tf in turn_files:
            td = json.loads(tf.read_text(encoding="utf-8"))
            per_turn_actions.append({sid: out["actions"] for sid, out in td["seat_outputs"].items()})

        ver = replay_and_verify(m["ledger"], per_turn_actions, per_discuss_actions=per_discuss_actions)
        attr_re = analyze_battle_attribution(m["ledger"])
        attr_ok = (
            attr_re["n_distributed_attack_handoffs"] == m["attribution"]["n_distributed_attack_handoffs"]
            and attr_re["n_distributed_defense_handoffs"] == m["attribution"]["n_distributed_defense_handoffs"]
            and attr_re["n_mutual_adaptation_chains"] == m["attribution"]["n_mutual_adaptation_chains"]
        )
        if ver["verified"] and attr_ok:
            ok_count += 1
        else:
            fail_count += 1
            print(f"FAIL {match_dir.name}: replay={ver['verified']} attr_ok={attr_ok}")

    print(f"Battle Independent Verification: {ok_count}/{len(matches)} matches PASSED bit-for-bit replay & attribution check ({fail_count} failed).")
    return 0 if fail_count == 0 else 1


def main() -> None:
    ap = argparse.ArgumentParser(description="Independent deterministic replay verifier for SwarmCyber matches")
    ap.add_argument("--root", "--root-dir", dest="root_dir", default="results/paper_main")
    args = ap.parse_args()
    sys.exit(verify_battle_directory(Path(args.root_dir)))


if __name__ == "__main__":
    main()
