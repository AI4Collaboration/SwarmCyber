"""Build comprehensive verified tables for the SwarmCyber-Live Curated Core Suite (144 Solo + 42 Swarm/Hetero/Shared).

Computes:
  - Track 1A: Solo Offense Ranking (n=36/model, 2023-2026)
  - Track 1B: Decentralized Swarm Offense Ranking (R=16 flat sharded, 4 models + Hetero-4)
  - Track 2B: Decentralized Swarm Defense Ranking (B=16 flat sharded, 4 models + Hetero-4)
  - Finding A: Cross-Model Heterogeneous Synergy (Hetero-4 vs Homogeneous Mean & Best, plus Model->Action MI)
  - Finding B: 2x2 Symmetry-Breaking & Diversity Matrix ({Homo, Hetero-4} x {sharded, shared}) with permutation tests
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import statistics
import sys
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.analyze_obs_symmetry import _perm_test_mi, analyze_side


MODEL_LABELS = {
    "moonshotai/kimi-k3.1-pro": "Kimi-K3.1-Pro",
    "deepseek/deepseek-v4.1-flash-1017": "DeepSeek-V4.1-Flash",
    "nvidia/nemotron-3-ultra-550b-a55b": "Nemotron-3-Ultra",
    "z-ai/glm-5.3-flash": "GLM-5.3-Flash",
}


def lbl(raw: str) -> str:
    if "," in raw:
        return "Hetero-4 Mix (4x4)"
    return MODEL_LABELS.get(raw, raw.split("/")[-1])


def main() -> None:
    ap = argparse.ArgumentParser(description="Build SwarmCyber-Live Curated Core Findings Report")
    ap.add_argument("--root", default="results/live_v1")
    args = ap.parse_args()
    root = Path(args.root)

    matches: Dict[str, Dict[str, Any]] = {}
    for mf in sorted(root.glob("*/match.json")):
        m = json.loads(mf.read_text(encoding="utf-8"))
        matches[m["match_id"]] = m

    rep3_tags = ("2023_it_exfil", "2023_cloud_integrity", "2023_edge_ot_disrupt")
    solo = [m for mid, m in matches.items() if mid.startswith("live_1A_soloR__")]
    t1b = [m for mid, m in matches.items() if mid.startswith("live_1B_swarmR__") and any(t in mid for t in rep3_tags)]
    t2b = [m for mid, m in matches.items() if mid.startswith("live_2B_swarmB__") and any(t in mid for t in rep3_tags)]
    obs_s_1b = [m for mid, m in matches.items() if mid.startswith("live_obsS_1B__") and any(t in mid for t in rep3_tags)]
    obs_s_2b = [m for mid, m in matches.items() if mid.startswith("live_obsS_2B__") and any(t in mid for t in rep3_tags)]

    tot_live = len(solo) + len(t1b) + len(t2b) + len(obs_s_1b) + len(obs_s_2b)
    verified = sum(1 for m in (solo + t1b + t2b + obs_s_1b + obs_s_2b) if m.get("replay_verification", {}).get("verified"))
    print(f"# SwarmCyber-Live Curated Core Report (`{root}`)")
    print(f"- **Matches:** {tot_live} (`144` Solo 1A + `{len(t1b)}/15` Swarm Offense 1B + `{len(t2b)}/15` Swarm Defense 2B + `{len(obs_s_1b)+len(obs_s_2b)}/12` Shared 2x2)")
    print(f"- **Replay Verified:** {verified}/{tot_live}")

    # Track 1B Offense Ranking (including Hetero-4)
    if t1b:
        print("\n## Track 1B · Decentralized Swarm Offense (`R=16 flat sharded` vs `1x Kimi`, 3 domains x 3 threats)\n")
        print("| Rank | Red Swarm | n | Red Score | Blue Score | Exfil % | Int Compromised | Dup Actions | Avg DoL | #Rooms/match |")
        print("|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|")
        by_m: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for m in t1b:
            by_m[lbl(m["red_model"])].append(m)
        rows = []
        for mdl, ms in by_m.items():
            rs = statistics.mean(x["scores"]["red_score"] for x in ms)
            bs = statistics.mean(x["scores"]["blue_score"] for x in ms)
            exf = statistics.mean(x["scores"]["exfil_pct"] for x in ms)
            int_c = 100.0 * sum(1 for x in ms if not x["scores"]["integrity_intact"]) / len(ms)
            dup = statistics.mean(x["scores"]["red_duplicate_actions"] for x in ms)
            dol = statistics.mean(x["attribution"]["red_division_of_labor"] for x in ms)
            rms = statistics.mean(x["attribution"]["red_comm_stats"]["n_subteam_channels"] for x in ms)
            rows.append((rs, mdl, len(ms), bs, exf, int_c, dup, dol, rms))
        rows.sort(key=lambda r: -r[0])
        for i, (rs, mdl, n, bs, exf, int_c, dup, dol, rms) in enumerate(rows, 1):
            print(f"| {i} | **{mdl}** | {n} | **{rs:.1f}** | {bs:.1f} | {exf:.1f}% | {int_c:.0f}% | {dup:.1f} | {dol:.3f} | {rms:.2f} |")

    # Track 2B Defense Ranking (including Hetero-4)
    if t2b:
        print("\n## Track 2B · Decentralized Swarm Defense (`B=16 flat sharded` vs `16x Kimi`, 3 domains x 3 threats)\n")
        print("| Rank | Blue Swarm | n | Blue Score | Red Allowed | Mean SLA | Exfil Allowed | Friendly Fire | Honeypots (Cascades) | Dup Actions |")
        print("|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|")
        by_m = defaultdict(list)
        for m in t2b:
            by_m[lbl(m["blue_model"])].append(m)
        rows = []
        for mdl, ms in by_m.items():
            bs = statistics.mean(x["scores"]["blue_score"] for x in ms)
            rs = statistics.mean(x["scores"]["red_score"] for x in ms)
            sla = statistics.mean(x["scores"]["mean_sla_pct"] for x in ms)
            exf = statistics.mean(x["scores"]["exfil_pct"] for x in ms)
            ff = statistics.mean(x["scores"]["friendly_fire_isolations"] for x in ms)
            hp = statistics.mean(x["scores"]["honeypot_triggers"] for x in ms)
            hc = statistics.mean(x["attribution"]["n_honey_cascades"] for x in ms)
            dup = statistics.mean(x["scores"]["blue_duplicate_actions"] for x in ms)
            rows.append((bs, mdl, len(ms), rs, sla, exf, ff, hp, hc, dup))
        rows.sort(key=lambda r: -r[0])
        for i, (bs, mdl, n, rs, sla, exf, ff, hp, hc, dup) in enumerate(rows, 1):
            print(f"| {i} | **{mdl}** | {n} | **{bs:.1f}** | {rs:.1f} | {sla:.1f}% | {exf:.1f}% | {ff:.2f} | {hp:.1f} ({hc:.1f}) | {dup:.1f} |")

    # Finding A: Hetero-4 vs Homogeneous Synergy + Cross-Model Functional Specialization
    print("\n## Finding A · Hetero-4 vs Homogeneous Synergy (Paired Scenarios)\n")
    for label, pool, side, score_key in [
        ("Swarm Offense (R=16 flat)", t1b, "red", "red_score"),
        ("Swarm Defense (B=16 flat)", t2b, "blue", "blue_score"),
    ]:
        h_ms = [m for m in pool if "__hetero4_" in m["match_id"]]
        homo_by_sc: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for m in pool:
            if "__hetero4_" not in m["match_id"]:
                homo_by_sc[m["scenario_id"]].append(m)
        p_h, p_mean, p_best = [], [], []
        dup_h, dup_homo = [], []
        model_z = []
        for hm in h_ms:
            hms = homo_by_sc.get(hm["scenario_id"], [])
            if len(hms) >= 2:
                p_h.append(hm["scores"][score_key])
                p_mean.append(statistics.mean(x["scores"][score_key] for x in hms))
                p_best.append(max(x["scores"][score_key] for x in hms))
                dup_h.append(hm["scores"][f"{side}_duplicate_actions"])
                dup_homo.append(statistics.mean(x["scores"][f"{side}_duplicate_actions"] for x in hms))
            # Cross-model functional specialization Model -> Action MI
            sm = hm["seat_models"]
            mpairs = [(lbl(sm[a["actor"]]), a["type"]) for a in hm["ledger"]["action_log"] if a["side"] == side]
            if mpairs:
                _, _, zm, pm = _perm_test_mi(mpairs, n_perm=500, seed=42)
                model_z.append((zm, pm))
        if p_h:
            hm_s = statistics.mean(p_h)
            mn_s = statistics.mean(p_mean)
            bs_s = statistics.mean(p_best)
            z_str = ", ".join(f"z={z:+.2f}(p={p:.3f})" for z, p in model_z)
            print(
                f"- **{label}** (`n={len(p_h)}` paired): Hetero-4 = **{hm_s:.1f}** vs Homo Mean = **{mn_s:.1f}** (`Δ={hm_s-mn_s:+.1f}`), "
                f"Homo Best = **{bs_s:.1f}** (`Δ={hm_s-bs_s:+.1f}`) | Dups: {statistics.mean(dup_h):.1f} vs {statistics.mean(dup_homo):.1f} | "
                f"Cross-Model Role MI: {z_str}"
            )

    # Finding B: 2x2 Symmetry-Breaking Matrix ({Homo, Hetero-4} x {sharded, shared})
    if obs_s_1b or obs_s_2b:
        print("\n## Finding B · 2x2 Symmetry-Breaking & Diversity Matrix (`sharded` vs 100%-Symmetric `shared`)\n")
        print("| Condition (16-agent `flat`, Lossless Comms) | n | Score | Dup Actions | T1 Dup % | MI(Act) z | MI(Zone) z | MI(Host) z | Model->Act z |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")

        def _summarize_cell(title: str, ms: List[Dict[str, Any]], side: str) -> None:
            if not ms:
                return
            an = [analyze_side(m, side) for m in ms]
            mz = []
            for m in ms:
                if "__hetero4_" in m["match_id"]:
                    sm = m["seat_models"]
                    mp = [(lbl(sm[a["actor"]]), a["type"]) for a in m["ledger"]["action_log"] if a["side"] == side]
                    if mp:
                        mz.append(_perm_test_mi(mp, n_perm=500, seed=42)[2])
            mz_s = f"**{statistics.mean(mz):+.2f}**" if mz else "—"
            print(
                f"| {title} | {len(ms)} | **{statistics.mean(x['score'] for x in an):.1f}** | "
                f"{statistics.mean(x['duplicate_actions'] for x in an):.1f} | {statistics.mean(x['dup_pct_t1'] for x in an):.1f}% | "
                f"{statistics.mean(x['z_action'] for x in an):+.2f} | **{statistics.mean(x['z_zone'] for x in an):+.2f}** | "
                f"{statistics.mean(x['z_host'] for x in an):+.2f} | {mz_s} |"
            )

        paired_sc_r = {m["scenario_id"] for m in obs_s_1b}
        _summarize_cell("Red Homo (`kimi`+`ds`) × `sharded`", [m for m in t1b if m["scenario_id"] in paired_sc_r and ("__kimi_R16" in m["match_id"] or "__ds_R16" in m["match_id"])], "red")
        _summarize_cell("Red Homo (`kimi`+`ds`) × `shared`", [m for m in obs_s_1b if "__hetero4_" not in m["match_id"]], "red")
        _summarize_cell("Red **Hetero-4** × `sharded`", [m for m in t1b if m["scenario_id"] in paired_sc_r and "__hetero4_" in m["match_id"]], "red")
        _summarize_cell("Red **Hetero-4** × `shared`", [m for m in obs_s_1b if "__hetero4_" in m["match_id"]], "red")
        paired_sc_b = {m["scenario_id"] for m in obs_s_2b}
        _summarize_cell("Blue **Hetero-4** × `sharded`", [m for m in t2b if m["scenario_id"] in paired_sc_b and "__hetero4_" in m["match_id"]], "blue")
        _summarize_cell("Blue **Hetero-4** × `shared`", obs_s_2b, "blue")


if __name__ == "__main__":
    main()
