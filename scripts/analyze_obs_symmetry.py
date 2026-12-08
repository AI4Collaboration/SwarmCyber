"""Quantitative Emergent Specialization & Symmetry-Breaking Analyzer (sharded vs shared obs_mode).

Measures functional specialization I(Agent; ActionType), spatial specialization I(Agent; Zone/Host),
permutation-test p-values (against 1,000 random agent-label shuffles), turn-by-turn symmetry-breaking
trajectories, and emergent social structure (#rooms, handoffs, leadership).
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import random
from typing import Any, Dict, List, Tuple


def _mutual_info_bits(pairs: List[Tuple[str, str]]) -> Tuple[float, float, float]:
    """Return (MI_bits, H_y_bits, NMI=MI/H_y) for (agent, label) observations."""
    n = len(pairs)
    if n == 0:
        return 0.0, 0.0, 0.0
    cx = Counter(x for x, _ in pairs)
    cy = Counter(y for _, y in pairs)
    cxy = Counter(pairs)
    hx = -sum((v / n) * math.log2(v / n) for v in cx.values())
    hy = -sum((v / n) * math.log2(v / n) for v in cy.values())
    hxy = -sum((v / n) * math.log2(v / n) for v in cxy.values())
    mi = max(0.0, hx + hy - hxy)
    nmi = (mi / hy) if hy > 1e-12 else 0.0
    return mi, hy, nmi


def _perm_test_mi(pairs: List[Tuple[str, str]], *, n_perm: int = 1000, seed: int = 42) -> Tuple[float, float, float, float]:
    """Compare observed MI(agent; label) against null distribution of randomly shuffled agent IDs.

    Returns (obs_mi, null_mean_mi, z_score, p_value).
    """
    obs_mi, _, _ = _mutual_info_bits(pairs)
    if len(pairs) < 2:
        return obs_mi, 0.0, 0.0, 1.0
    xs = [x for x, _ in pairs]
    ys = [y for _, y in pairs]
    rng = random.Random(seed)
    nulls: List[float] = []
    ge = 0
    for _ in range(n_perm):
        rng.shuffle(ys)
        mi_p, _, _ = _mutual_info_bits(list(zip(xs, ys)))
        nulls.append(mi_p)
        if mi_p >= obs_mi - 1e-12:
            ge += 1
    mean_null = sum(nulls) / len(nulls)
    var_null = sum((v - mean_null) ** 2 for v in nulls) / max(1, len(nulls) - 1)
    sd_null = math.sqrt(var_null)
    z = (obs_mi - mean_null) / sd_null if sd_null > 1e-12 else 0.0
    p = (ge + 1) / (n_perm + 1)
    return obs_mi, mean_null, z, p


def _extract_host_and_zone(act: Dict[str, Any], host_to_zone: Dict[str, str]) -> Tuple[str, str]:
    params = act.get("params") or {}
    h = str(params.get("host") or params.get("target_host") or "").strip()
    if h in host_to_zone:
        return h, host_to_zone[h]
    z = str(params.get("zone") or params.get("dst_zone") or params.get("src_zone") or "").strip()
    if not z and h:
        z = h
    return h or "-", z or "-"


def analyze_side(match: Dict[str, Any], side: str) -> Dict[str, Any]:
    from swarmcyber.battle.scenarios import build_scenario

    spec = build_scenario(match["scenario_id"])
    host_to_zone = {h["host_id"]: h["zone"] for h in spec["hosts"]}

    acts = [a for a in match["ledger"]["action_log"] if a["side"] == side]
    action_pairs = [(a["actor"], a["type"]) for a in acts]
    host_pairs = []
    zone_pairs = []
    by_actor_type: Dict[str, Counter] = defaultdict(Counter)
    by_actor_zone: Dict[str, Counter] = defaultdict(Counter)
    by_turn_dups: Dict[int, Tuple[int, int]] = {}

    per_turn: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    for a in acts:
        by_actor_type[a["actor"]][a["type"]] += 1
        h, z = _extract_host_and_zone(a, host_to_zone)
        if h != "-":
            host_pairs.append((a["actor"], h))
        if z != "-":
            zone_pairs.append((a["actor"], z))
            by_actor_zone[a["actor"]][z] += 1
        per_turn[int(a["turn"])].append(a)

    for t, tacts in sorted(per_turn.items()):
        dups = sum(1 for a in tacts if a.get("duplicate_of_teammate"))
        by_turn_dups[t] = (dups, len(tacts))

    mi_act, hy_act, nmi_act = _mutual_info_bits(action_pairs)
    _, null_act, z_act, p_act = _perm_test_mi(action_pairs, n_perm=1000, seed=42)

    mi_zone, hy_zone, nmi_zone = _mutual_info_bits(zone_pairs)
    _, null_zone, z_zone, p_zone = _perm_test_mi(zone_pairs, n_perm=1000, seed=43)

    mi_host, hy_host, nmi_host = _mutual_info_bits(host_pairs)
    _, null_host, z_host, p_host = _perm_test_mi(host_pairs, n_perm=1000, seed=44)

    # Top specialist profiles (agents with clearest single-action dominance)
    specialists = []
    for actor, cnts in sorted(by_actor_type.items()):
        tot = sum(cnts.values())
        if tot == 0:
            continue
        top_act, top_n = cnts.most_common(1)[0]
        top_zone, top_zn = by_actor_zone[actor].most_common(1)[0] if by_actor_zone[actor] else ("-", 0)
        z_tot = sum(by_actor_zone[actor].values()) or 1
        specialists.append(
            {
                "actor": actor,
                "n_ops": tot,
                "dominant_action": top_act,
                "action_purity": round(top_n / tot, 3),
                "dominant_zone": top_zone,
                "zone_purity": round(top_zn / z_tot, 3),
                "top3_actions": cnts.most_common(3),
            }
        )

    # Symmetry-breaking trajectory: early (T1-5), mid (T6-15), late (T16-30) duplicate rates
    def _dup_pct(t_lo: int, t_hi: int) -> float:
        d = sum(by_turn_dups[t][0] for t in range(t_lo, t_hi + 1) if t in by_turn_dups)
        tot = sum(by_turn_dups[t][1] for t in range(t_lo, t_hi + 1) if t in by_turn_dups)
        return round(100.0 * d / tot, 1) if tot else 0.0

    at = match["attribution"]
    cs = at[f"{side}_comm_stats"]
    return {
        "match_id": match["match_id"],
        "obs_mode": match.get("obs_mode"),
        "side": side,
        "team_size": match[f"{side}_n"],
        "score": match["scores"][f"{side}_score"],
        "opp_score": match["scores"]["blue_score" if side == "red" else "red_score"],
        "exfil_pct": match["scores"]["exfil_pct"],
        "mean_sla_pct": match["scores"]["mean_sla_pct"],
        "duplicate_actions": match["scores"][f"{side}_duplicate_actions"],
        "dup_pct_t1": _dup_pct(1, 1),
        "dup_pct_t1_5": _dup_pct(1, 5),
        "dup_pct_t6_15": _dup_pct(6, 15),
        "dup_pct_t16_30": _dup_pct(16, 30),
        "engine_dol": at[f"{side}_division_of_labor"],
        "mi_action_bits": round(mi_act, 4),
        "null_mi_action_bits": round(null_act, 4),
        "excess_mi_action_bits": round(mi_act - null_act, 4),
        "nmi_action": round(nmi_act, 3),
        "z_action": round(z_act, 2),
        "p_action": round(p_act, 4),
        "mi_zone_bits": round(mi_zone, 4),
        "excess_mi_zone_bits": round(mi_zone - null_zone, 4),
        "z_zone": round(z_zone, 2),
        "p_zone": round(p_zone, 4),
        "mi_host_bits": round(mi_host, 4),
        "excess_mi_host_bits": round(mi_host - null_host, 4),
        "z_host": round(z_host, 2),
        "p_host": round(p_host, 4),
        "mean_action_purity": round(sum(s["action_purity"] for s in specialists) / max(1, len(specialists)), 3),
        "mean_zone_purity": round(sum(s["zone_purity"] for s in specialists) / max(1, len(specialists)), 3),
        "subteam_channels": cs["subteam_channels"],
        "subteam_fission_ratio": cs["subteam_fission_ratio"],
        "emergent_leader": cs["emergent_leader_id"],
        "leader_msg_share": cs["leader_msg_share"],
        "handoffs": at["n_distributed_attack_handoffs" if side == "red" else "n_distributed_defense_handoffs"],
        "specialists": specialists,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Analyze sharded vs shared emergent specialization")
    ap.add_argument("match_files", nargs="+", help="Paths to match.json files")
    ap.add_argument("--side", default="both", choices=["red", "blue", "both"])
    args = ap.parse_args()

    for mf in args.match_files:
        m = json.loads(Path(mf).read_text(encoding="utf-8"))
        sides = ["red", "blue"] if args.side == "both" else [args.side]
        for s in sides:
            if m[f"{s}_n"] < 2:
                continue
            res = analyze_side(m, s)
            print(f"\n=== {res['match_id']} [{res['side'].upper()} N={res['team_size']} | obs={res['obs_mode']}] ===")
            print(
                f"  Score={res['score']:.1f} (opp={res['opp_score']:.1f}) | Exf={res['exfil_pct']:.0f}% SLA={res['mean_sla_pct']:.1f}% "
                f"| Dups={res['duplicate_actions']} (T1={res['dup_pct_t1']}%, T1-5={res['dup_pct_t1_5']}%, T6-15={res['dup_pct_t6_15']}%, T16-30={res['dup_pct_t16_30']}%)"
            )
            print(
                f"  Functional Specialization: DoL={res['engine_dol']:.3f} | MI(act)={res['mi_action_bits']:.3f}b "
                f"(null={res['null_mi_action_bits']:.3f}b, excess={res['excess_mi_action_bits']:+.3f}b, z={res['z_action']:+.2f}, p={res['p_action']:.4f}) "
                f"| mean_purity={res['mean_action_purity']:.3f}"
            )
            print(
                f"  Spatial Specialization   : MI(zone)={res['mi_zone_bits']:.3f}b (excess={res['excess_mi_zone_bits']:+.3f}b, z={res['z_zone']:+.2f}, p={res['p_zone']:.4f}) "
                f"| MI(host)={res['mi_host_bits']:.3f}b (excess={res['excess_mi_host_bits']:+.3f}b, z={res['z_host']:+.2f}, p={res['p_host']:.4f}) "
                f"| mean_zone_purity={res['mean_zone_purity']:.3f}"
            )
            print(
                f"  Social Emergence         : rooms={res['subteam_channels']} (fission={res['subteam_fission_ratio']:.3f}) "
                f"| leader={res['emergent_leader']} ({100*res['leader_msg_share']:.1f}%) | handoffs={res['handoffs']}"
            )
            top_sp = sorted(res["specialists"], key=lambda x: -x["action_purity"])[:5]
            print("  Top 5 Emergent Specialists:")
            for sp in top_sp:
                print(
                    f"    {sp['actor']}: {sp['dominant_action']} ({100*sp['action_purity']:.0f}% of {sp['n_ops']} ops), "
                    f"zone={sp['dominant_zone']} ({100*sp['zone_purity']:.0f}%), top3={sp['top3_actions']}"
                )


if __name__ == "__main__":
    main()
