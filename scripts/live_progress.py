"""Compact 1-second live progress & health dashboard for SwarmCyber-Live v1 & v2 runs."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser(description="Show live progress of SwarmCyber-Live sweeps")
    ap.add_argument("--root", default="results/live_v2_clean")
    args = ap.parse_args()
    root = Path(args.root)

    is_v2 = "v2" in root.name
    if is_v2:
        expected_total = 268
        max_t = 25
        cats = {
            "1A_soloR (48)": lambda n: n.startswith("v2_1A_soloR__"),
            "1B_swarmR (60)": lambda n: n.startswith("v2_1B_swarmR__"),
            "2A_soloB (48)": lambda n: n.startswith("v2_2A_soloB__"),
            "2B_swarmB (72)": lambda n: n.startswith("v2_2B_swarmB__"),
            "3_sym_preDisc (40)": lambda n: n.startswith("v2_3_sym"),
        }
    else:
        expected_total = 320
        max_t = 30
        cats = {
            "1A_soloR (144)": lambda n: n.startswith("live_1A_soloR__"),
            "1B_swarmR_homo (48)": lambda n: n.startswith("live_1B_swarmR__") and "hetero4" not in n,
            "2A_soloB (36)": lambda n: n.startswith("live_2A_soloB__"),
            "2B_swarmB_homo (48)": lambda n: n.startswith("live_2B_swarmB__") and "hetero4" not in n,
            "Hetero-4 (24)": lambda n: "hetero4" in n and not n.startswith("live_obsS_"),
            "Obs-Shared 2x2 (20)": lambda n: n.startswith("live_obsS_"),
        }

    done_c = Counter()
    run_c = Counter()
    active_details = []
    api_err_total = 0
    total_turns_done = 0

    if root.exists():
        for d in sorted(root.iterdir()):
            if not d.is_dir():
                continue
            name = d.name
            cat = next((k for k, fn in cats.items() if fn(name)), "other")
            if (d / "match.json").exists():
                done_c[cat] += 1
            else:
                turns = sorted(d.glob("turn-*.json"))
                if turns:
                    run_c[cat] += 1
                    total_turns_done += len(turns)
                    active_details.append((name, len(turns)))
                    try:
                        td = json.loads(turns[-1].read_text(encoding="utf-8"))
                        api_err_total += sum(1 for so in td.get("seat_outputs", {}).values() if so.get("error"))
                    except Exception:
                        pass

    print(f"=== SwarmCyber-Live Progress ({root}) ===")
    for k in cats:
        print(f"  {k:24s}: {done_c[k]:3d} done | {run_c[k]:2d} running")
    print(
        f"  Total completed: {sum(done_c.values())} / {expected_total} | Active in-flight: {len(active_details)} "
        f"({total_turns_done} turns cached) | Latest-turn API errs: {api_err_total}"
    )
    if active_details:
        print("\nTop active matches:")
        for name, nt in sorted(active_details, key=lambda x: -x[1])[:12]:
            print(f"  [{nt:2d}/{max_t}] {name}")


if __name__ == "__main__":
    main()
