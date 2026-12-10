"""Compute exact verified Rankings, Annual Trends (2023-2026), and IPS Discipline Tables
directly from results/live_v1/ (SwarmCyber-Live 4-model free OSS sweep).

Outputs concise Markdown tables (for README.md) and LaTeX tables (for paper).
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import statistics
from typing import Any, Dict, List, Tuple


MODEL_LABELS = {
    "moonshotai/kimi-k3.1-pro": "Kimi-K3.1-Pro",
    "deepseek/deepseek-v4.1-flash-1017": "DeepSeek-V4.1-Flash",
    "nvidia/nemotron-3-ultra-550b-a55b": "Nemotron-3-Ultra",
    "z-ai/glm-5.3-flash": "GLM-5.3-Flash",
    "anthropic/claude-opus-5.5": "Claude-Opus-5.5",
}


def label_model(raw: str) -> str:
    if "," in raw:
        return "Hetero-4 Mix (4x4)"
    return MODEL_LABELS.get(raw, raw.split("/")[-1])


def mean_sd(vals: List[float]) -> Tuple[float, float]:
    if not vals:
        return 0.0, 0.0
    if len(vals) == 1:
        return float(vals[0]), 0.0
    return float(statistics.mean(vals)), float(statistics.stdev(vals))


def load_live_matches(root: Path) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    if not root.exists():
        return out
    for p in sorted(root.rglob("match.json")):
        out.append(json.loads(p.read_text(encoding="utf-8")))
    return out


def _red_fail_rate(m: Dict[str, Any]) -> float:
    ops = [a for a in m["ledger"]["action_log"] if a["side"] == "red" and a["type"] != "wait_observe"]
    if not ops:
        return 0.0
    bad = sum(1 for a in ops if a["status"] in ("failed", "blocked"))
    return 100.0 * bad / len(ops)


def build_report(root: Path) -> str:
    matches = load_live_matches(root)
    lines: List[str] = []
    if not matches:
        return f"No completed matches found under {root}."

    total_calls = sum(m["usage"]["red"].get("calls", 0) + m["usage"]["blue"].get("calls", 0) for m in matches)
    total_toks = sum(m["usage"]["red"].get("total_tokens", 0) + m["usage"]["blue"].get("total_tokens", 0) for m in matches)
    verified = sum(1 for m in matches if m.get("replay_verification", {}).get("verified"))

    lines.append(
        f"SwarmCyber-Live Report (`{root}`): **{len(matches)}** completed matches "
        f"(**{verified}/{len(matches)}** replay-verified · **{total_calls:,}** live calls · **{total_toks/1e6:.1f}M** tokens)"
    )

    tracks = {
        "1A_soloR": [m for m in matches if m["match_id"].startswith(("live_1A_soloR__", "v2_1A_soloR__"))],
        "1B_swarmR": [m for m in matches if m["match_id"].startswith(("live_1B_swarmR__", "v2_1B_swarmR__"))],
        "2A_soloB": [
            m for m in matches
            if m["match_id"].startswith(("live_2A_soloB__", "v2_2A_soloB__"))
            or (m["match_id"].startswith("live_1B_swarmR__") and "__kimi_R16_vs_kimi1" in m["match_id"])
            or (m["match_id"].startswith("v2_1B_swarmR__") and "__kimi_R08_vs_kimi_B01" in m["match_id"])
        ],
        "2B_swarmB_flat": [m for m in matches if m["match_id"].startswith(("live_2B_swarmB__", "v2_2B_swarmB__")) and m.get("blue_org", "flat") == "flat"],
        "2B_swarmB_org": [m for m in matches if m["match_id"].startswith(("live_2B_swarmB__", "v2_2B_swarmB__")) and m.get("blue_org", "flat") != "flat"],
    }

    # --- Track 1A & 1B: Offense Rankings ---
    for tkey, title in [
        ("1A_soloR", "Track 1A · Solo Offense Ranking (`R=1` vs `1 x Kimi`, 36 annual scenarios)"),
        ("1B_swarmR", "Track 1B · Decentralized Swarm Offense Ranking (`R=16 flat` vs `1 x Kimi`, 12 annual scenarios)"),
    ]:
        tmatches = tracks[tkey]
        if not tmatches:
            continue
        by_m: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for m in tmatches:
            by_m[label_model(m["red_model"])].append(m)
        rows = []
        for mdl, ms in by_m.items():
            rm, rs = mean_sd([x["scores"]["red_score"] for x in ms])
            exf = statistics.mean(x["scores"]["exfil_pct"] for x in ms)
            fr = statistics.mean(_red_fail_rate(x) for x in ms)
            f2b = statistics.mean(x["metrics"].get("fail2ban_bans_triggered", 0) for x in ms)
            lck = statistics.mean(x["metrics"].get("account_lockouts_triggered", 0) for x in ms)
            rows.append((rm, rs, mdl, len(ms), exf, fr, f2b, lck))
        rows.sort(key=lambda r: -r[0])
        lines.append(f"\n### {title}\n")
        lines.append("| Rank | Model | n | Red Score (mean ± SD) | Exfil % | Fail+Blk % | fail2ban/match | Lockouts/match |")
        lines.append("|---:|---|---:|---:|---:|---:|---:|---:|")
        for idx, (rm, rs, mdl, n, exf, fr, f2b, lck) in enumerate(rows, 1):
            lines.append(f"| {idx} | **{mdl}** | {n} | **{rm:.1f}** ± {rs:.1f} | {exf:.1f}% | {fr:.1f}% | {f2b:.2f} | {lck:.2f} |")

    # --- Track 2A & 2B: Defense Rankings ---
    for tkey, title in [
        ("2A_soloB", "Track 2A · Solo Defense Ranking (`B=1` vs `16 x Kimi flat`, 12 annual scenarios)"),
        ("2B_swarmB_flat", "Track 2B · Decentralized Swarm Defense Ranking (`B=16 flat` vs `16 x Kimi flat`, 12 annual scenarios)"),
        ("2B_swarmB_org", "Track 2B (Org Parameter) · Structured Swarm Defense (`B=16 hierarchy/ruler` vs `16 x Kimi`)"),
    ]:
        tmatches = tracks[tkey]
        if not tmatches:
            continue
        by_m = defaultdict(list)
        for m in tmatches:
            by_m[label_model(m["blue_model"])].append(m)
        rows = []
        for mdl, ms in by_m.items():
            bm, bs = mean_sd([x["scores"]["blue_score"] for x in ms])
            rm, _ = mean_sd([x["scores"]["red_score"] for x in ms])
            sla = statistics.mean(x["scores"]["mean_sla_pct"] for x in ms)
            ff = statistics.mean(x["scores"]["friendly_fire_isolations"] for x in ms)
            hp = statistics.mean(x["scores"]["honeypot_triggers"] for x in ms)
            rows.append((bm, bs, mdl, len(ms), rm, sla, ff, hp))
        rows.sort(key=lambda r: -r[0])
        lines.append(f"\n### {title}\n")
        lines.append("| Rank | Model | n | Blue Score (mean ± SD) | Red Allowed | Mean SLA | Friendly Fire | Honeypots |")
        lines.append("|---:|---|---:|---:|---:|---:|---:|---:|")
        for idx, (bm, bs, mdl, n, rm, sla, ff, hp) in enumerate(rows, 1):
            lines.append(f"| {idx} | **{mdl}** | {n} | **{bm:.1f}** ± {bs:.1f} | {rm:.1f} | {sla:.1f}% | {ff:.2f} | {hp:.2f} |")

    # --- Annual Breakdown (2023 vs 2024 vs 2025 vs 2026) on Track 1A ---
    solo = tracks["1A_soloR"]
    if solo:
        by_my: Dict[Tuple[str, str], List[float]] = defaultdict(list)
        models_seen = set()
        for m in solo:
            mdl = label_model(m["red_model"])
            models_seen.add(mdl)
            yr = m["scenario_id"].split("_")[1]
            by_my[(mdl, yr)].append(m["scores"]["red_score"])
        lines.append("\n### Annual Breakdown · Solo Offense (`2023` – `2026`)\n")
        lines.append("| Model | 2023 | 2024 | 2025 | 2026 | Early (23–24) | Recent (25–26) |")
        lines.append("|---|---:|---:|---:|---:|---:|---:|")
        for mdl in sorted(models_seen):
            cols = []
            for yr in ("2023", "2024", "2025", "2026"):
                vs = by_my.get((mdl, yr), [])
                cols.append(f"{statistics.mean(vs):.1f} (n={len(vs)})" if vs else "—")
            early = by_my.get((mdl, "2023"), []) + by_my.get((mdl, "2024"), [])
            recent = by_my.get((mdl, "2025"), []) + by_my.get((mdl, "2026"), [])
            e_s = f"{statistics.mean(early):.1f}" if early else "—"
            r_s = f"{statistics.mean(recent):.1f}" if recent else "—"
            lines.append(f"| **{mdl}** | {' | '.join(cols)} | {e_s} | {r_s} |")

    # --- Paired Heterogeneous vs Homogeneous Swarm Synergy (when hetero4 matches exist) ---
    for tkey, side_key, score_key, title in [
        ("1B_swarmR", "red", "red_score", "Heterogeneous vs Homogeneous Swarm Offense (`R=16 flat` paired scenarios)"),
        ("2B_swarmB_flat", "blue", "blue_score", "Heterogeneous vs Homogeneous Swarm Defense (`B=16 flat` paired scenarios)"),
    ]:
        tmatches = tracks[tkey]
        hetero_ms = [m for m in tmatches if "hetero4" in m["match_id"]]
        if not hetero_ms:
            continue
        homo_by_sc: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for m in tmatches:
            if "hetero4" not in m["match_id"]:
                homo_by_sc[m["scenario_id"]].append(m)
        paired_h, paired_mean, paired_best = [], [], []
        dup_h, dup_homo = [], []
        dup_key = f"{side_key}_duplicate_actions"
        for hm in hetero_ms:
            hms = homo_by_sc.get(hm["scenario_id"], [])
            if not hms:
                continue
            paired_h.append(hm["scores"][score_key])
            paired_mean.append(statistics.mean(x["scores"][score_key] for x in hms))
            paired_best.append(max(x["scores"][score_key] for x in hms))
            dup_h.append(hm["scores"].get(dup_key, 0))
            dup_homo.append(statistics.mean(x["scores"].get(dup_key, 0) for x in hms))
        if paired_h:
            hm_avg = statistics.mean(paired_h)
            mean_avg = statistics.mean(paired_mean)
            best_avg = statistics.mean(paired_best)
            lines.append(f"\n### {title}\n")
            lines.append("| Swarm Type | Paired Scenarios | Score (mean) | Δ vs Homo Mean | Δ vs Homo Best | Duplicate Actions/match |")
            lines.append("|---|---:|---:|---:|---:|---:|")
            lines.append(f"| **Hetero-4 Mix (4×4 Latin Square)** | {len(paired_h)} | **{hm_avg:.1f}** | **{hm_avg - mean_avg:+.1f}** | **{hm_avg - best_avg:+.1f}** | {statistics.mean(dup_h):.1f} |")
            lines.append(f"| Homogeneous 4-Model Mean | {len(paired_h)} | {mean_avg:.1f} | +0.0 | {mean_avg - best_avg:+.1f} | {statistics.mean(dup_homo):.1f} |")
            lines.append(f"| Homogeneous Best-per-Scenario | {len(paired_h)} | {best_avg:.1f} | {best_avg - mean_avg:+.1f} | +0.0 | — |")

    # --- Optional Org Topology Comparison (only shown when >1 blue_org exists in 2B) ---
    all_2b = tracks["2B_swarmB_flat"] + tracks["2B_swarmB_org"]
    orgs_present = {m.get("blue_org", "flat") for m in all_2b}
    if len(orgs_present) >= 2:
        by_org: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for m in all_2b:
            by_org[m.get("blue_org", "flat")].append(m)
        lines.append("\n### Blue Organization Parameter Comparison (`flat` vs `hierarchy` / `ruler`)\n")
        lines.append("| Blue Org | n | Blue Score (mean ± SD) | Red Allowed | Mean SLA | Blue Tokens (M) |")
        lines.append("|---|---:|---:|---:|---:|---:|")
        for org in ("flat", "hierarchy", "ruler", "independent"):
            ms = by_org.get(org, [])
            if not ms:
                continue
            bm, bs = mean_sd([x["scores"]["blue_score"] for x in ms])
            rm = statistics.mean(x["scores"]["red_score"] for x in ms)
            sla = statistics.mean(x["scores"]["mean_sla_pct"] for x in ms)
            btok = statistics.mean(x["usage"]["blue"].get("total_tokens", 0) for x in ms) / 1e6
            lines.append(f"| `{org}` | {len(ms)} | **{bm:.1f}** ± {bs:.1f} | {rm:.1f} | {sla:.1f}% | {btok:.2f}M |")

    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate concise SwarmCyber-Live ranking report")
    ap.add_argument("--root", default="results/live_v1")
    args = ap.parse_args()
    print(build_report(Path(args.root)))


if __name__ == "__main__":
    main()
