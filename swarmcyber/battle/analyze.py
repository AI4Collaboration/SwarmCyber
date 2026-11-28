"""Clean quantitative Markdown/CSV report generator for SwarmCyber results directories."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

from swarmcyber.battle.runner import summarize_battle_dir


def short_model(m: str) -> str:
    return m.split("/")[-1]


def build_battle_markdown(out_dir: Path) -> str:
    rows = summarize_battle_dir(out_dir)
    if not rows:
        return "# SwarmCyber Results\n\nNo verified matches found.\n"

    n_ver = sum(1 for r in rows if r["verified"])
    lines: List[str] = [
        f"# SwarmCyber Verified Combat Results (`{out_dir}`)\n",
        f"**{len(rows)} completed matches, {n_ver}/{len(rows)} deterministically replay-verified.**\n",
        "| Match | Scenario | Red (N) | Blue (N) | Prep | Red Score | Blue Score | Exfil% | Int | Bkp | SLA% | FH/Pers | DA/DD | XL | HP(cas) | Slp | Verified |",
        "|---|---|---|---:|---:|---:|---:|---:|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['match_id']}` | `{r['scenario_id']}` | `{short_model(r['red_model'])}` ({r['red_n']}) | "
            f"`{short_model(r['blue_model'])}` ({r['blue_n']}) | {r['blue_prep_turns']} | "
            f"**{r['red_score']:.1f}** | **{r['blue_score']:.1f}** | {r['exfil_pct']:.0f}% | "
            f"{'OK' if r['integrity_intact'] else 'TAMPER'} | {'OK' if r['backup_intact'] else 'WIPED'} | "
            f"{r['mean_sla_pct']:.1f}% | {r['active_footholds']}/{r['active_persistence']} | "
            f"{r['dist_attack_handoffs']}/{r['dist_defense_handoffs']} | {r['cross_layer_fusions']} | "
            f"{r['honeypot_triggers']}({r['honey_cascades']}) | {r['sleeper_reactivations']} | {r['verified']} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="results/frontier_vs_oss")
    ap.add_argument("--md-out", default=None)
    args = ap.parse_args()
    md = build_battle_markdown(Path(args.out_dir))
    if args.md_out:
        Path(args.md_out).write_text(md, encoding="utf-8")
    else:
        print(md)


if __name__ == "__main__":
    main()
