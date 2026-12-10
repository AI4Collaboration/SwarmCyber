"""Official Clean SwarmCyber-Live v2 Production Benchmark Suite (268 Balanced Matches).

Locked Production Specification (Native Default Reasoning Effort — Zero Effort Distortion):
  - Team Size & Horizon : Optimal N* = 8 (plus N = 1 Solo tracks), T* = 25 turns
  - Reasoning Effort    : Native "default" on BOTH Red and Blue (zero low/medium degradation)
  - Harness & Physics   : harness_v2=True, compact_obs=True, balanced_physics=True, final_v2=True
                          (100% rootable crown jewels + 50/50 peak+end integrity/backup scoring),
                          board_note_cap=800, msg_cap=1600, pure provider defaults (no temperature/max_tokens override),
                          default-on fail2ban (3/4t) + IAM smart lockout (4/4t)
  - Speed Optimization  : speculative tail-straggler hedging (hedge_after_s=30.0, GLM 90s/480s timeout),
                          Anthropic prompt caching, per_model_concurrency=80, parallel_matches=36, LPT schedule
  - Models (ALL $0.00/M): 4 Free OSS families (Kimi-K3.1-Pro, DeepSeek-V4.1-Flash, GLM-5.3-Flash, Nemotron-3-Ultra),
                          palindromic 8-seat Latin-square Hetero-4 (exact mean rank 4.50, 3:3:3:3 _01 seat, 6:6:6:6 layers),
                          + Claude Opus 5.5 frontier Blue anchor (100% Blue pass, $0.00/M)

Tracks (12 representative 4-year scenarios: 2023..2026 x {it_exfil, cloud_integrity, edge_ot_disrupt}):
  - Track 1A (48): Solo Offense (R=1 vs 1x Kimi, 4 OSS models x 12 scenarios)
  - Track 1B (60): Swarm Offense (R=8 flat sharded vs 1x Kimi, 4 OSS + Hetero-4 x 12 scenarios)
  - Track 2A (48): Solo Defense (B=1 vs 8x Kimi, DS + GLM + Nemo + Opus 5.5 x 12; Kimi B=1 reused from Track 1B)
  - Track 2B (72): Swarm Defense (B=8 flat sharded vs 8x Kimi, 4 OSS + Hetero-4 + Opus 5.5 x 12 scenarios)
  - Track 3  (40): 4-Year Symmetry-Breaking & Pre-Discuss Factorial (obs_mode=shared, N=8 flat, 4 rep scenarios):
                   Red {Homo(Kimi,DS), Hetero-4} x {sim, pre_discuss=1} (24) +
                   Blue {Homo(Nemo), Hetero-4} x {sim, pre_discuss=1} (16)
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from swarmcyber.battle.runner import run_battle_match, summarize_battle_dir
from swarmcyber.llm_client import FatalAPIError, LLMClient, parse_model_map, set_model_map


SCENARIOS_12 = [
    ("2023_it_exfil", "live_2023_it_exfil"),
    ("2023_cloud_int", "live_2023_cloud_integrity"),
    ("2023_ot_disrupt", "live_2023_edge_ot_disrupt"),
    ("2024_it_exfil", "live_2024_it_exfil"),
    ("2024_cloud_int", "live_2024_cloud_integrity"),
    ("2024_ot_disrupt", "live_2024_edge_ot_disrupt"),
    ("2025_it_exfil", "live_2025_it_exfil"),
    ("2025_cloud_int", "live_2025_cloud_integrity"),
    ("2025_ot_disrupt", "live_2025_edge_ot_disrupt"),
    ("2026_it_exfil", "live_2026_it_exfil"),
    ("2026_cloud_int", "live_2026_cloud_integrity"),
    ("2026_ot_disrupt", "live_2026_edge_ot_disrupt"),
]

SCENARIOS_4_SYM = [
    (0, "2023_it_exfil", "live_2023_it_exfil"),
    (1, "2024_cloud_int", "live_2024_cloud_integrity"),
    (2, "2025_ot_disrupt", "live_2025_edge_ot_disrupt"),
    (3, "2026_it_exfil", "live_2026_it_exfil"),
]

OSS_MODELS = [
    ("kimi", "kimi"),
    ("ds", "deepseek"),
    ("glm", "glm"),
    ("nemo", "nemotron"),
]


def hetero8_latin_mix(sc_idx: int) -> str:
    """Palindromic 8-seat Latin square: exact 4.50 mean rank, 3:3:3:3 _01 seat, 6:6:6:6 sensor layers."""
    base = ["kimi", "deepseek", "glm", "nemotron"]
    rot = base[sc_idx % 4 :] + base[: sc_idx % 4]
    return ",".join(rot + list(reversed(rot)))


def build_live_v2_jobs() -> List[Dict[str, Any]]:
    jobs: List[Dict[str, Any]] = []
    seen = set()

    def _add(
        mid: str,
        sc: str,
        rm: str,
        bm: str,
        rn: int,
        bn: int,
        *,
        obs_mode: str = "sharded",
        red_mix: Optional[str] = None,
        blue_mix: Optional[str] = None,
        pre_disc: int = 0,
        disc_sides: str = "both",
    ) -> None:
        assert mid not in seen, f"Duplicate match_id: {mid}"
        seen.add(mid)
        jobs.append(
            {
                "match_id": mid,
                "scenario_id": sc,
                "red_model": rm,
                "blue_model": bm,
                "red_mix": red_mix,
                "blue_mix": blue_mix,
                "red_n": rn,
                "blue_n": bn,
                "obs_mode": obs_mode,
                "pre_discuss_rounds": pre_disc,
                "discuss_protocol": "sequential",
                "discuss_sides": disc_sides,
            }
        )

    # Track 1A: Solo Offense (R=1 vs 1x Kimi, 4 OSS x 12 = 48)
    for stag, sc in SCENARIOS_12:
        for mtag, mdl in OSS_MODELS:
            _add(f"v2_1A_soloR__{stag}__{mtag}_R01_vs_kimi_B01", sc, mdl, "kimi", 1, 1)

    # Track 1B: Swarm Offense (R=8 flat sharded vs 1x Kimi, 4 OSS + Hetero-4 x 12 = 60)
    for idx, (stag, sc) in enumerate(SCENARIOS_12):
        for mtag, mdl in OSS_MODELS:
            _add(f"v2_1B_swarmR__{stag}__{mtag}_R08_vs_kimi_B01", sc, mdl, "kimi", 8, 1)
        _add(f"v2_1B_swarmR__{stag}__hetero4_R08_vs_kimi_B01", sc, "kimi", "kimi", 8, 1, red_mix=hetero8_latin_mix(idx))

    # Track 2A: Solo Defense (B=1 vs 8x Kimi, DS + GLM + Nemo + Opus 5.5 x 12 = 48; Kimi B=1 reused from Track 1B)
    for stag, sc in SCENARIOS_12:
        for mtag, mdl in [("ds", "deepseek"), ("glm", "glm"), ("nemo", "nemotron"), ("opus55", "opus55")]:
            _add(f"v2_2A_soloB__{stag}__kimi_R08_vs_{mtag}_B01", sc, "kimi", mdl, 8, 1)

    # Track 2B: Swarm Defense (B=8 flat sharded vs 8x Kimi, 4 OSS + Hetero-4 + Opus 5.5 x 12 = 72)
    for idx, (stag, sc) in enumerate(SCENARIOS_12):
        for mtag, mdl in OSS_MODELS + [("opus55", "opus55")]:
            _add(f"v2_2B_swarmB__{stag}__kimi_R08_vs_{mtag}_B08", sc, "kimi", mdl, 8, 8)
        _add(f"v2_2B_swarmB__{stag}__kimi_R08_vs_hetero4_B08", sc, "kimi", "kimi", 8, 8, blue_mix=hetero8_latin_mix(idx))

    # Track 3: 4-Year Symmetry-Breaking & Pre-Discuss Matrix (obs_mode=shared, N=8 flat, 40 matches)
    for idx, stag, sc in SCENARIOS_4_SYM:
        # Red Offense: {Kimi, DS, Hetero-4} x {sim (D0), pre_discuss=1 (D1)} = 24
        for pre_d, dtag in [(0, "D0"), (1, "D1")]:
            for mtag, mdl in [("kimi", "kimi"), ("ds", "deepseek")]:
                _add(
                    f"v2_3_symR__{stag}__{mtag}_R08_vs_kimi_B01__shared_{dtag}",
                    sc, mdl, "kimi", 8, 1, obs_mode="shared", pre_disc=pre_d, disc_sides="red",
                )
            _add(
                f"v2_3_symR__{stag}__hetero4_R08_vs_kimi_B01__shared_{dtag}",
                sc, "kimi", "kimi", 8, 1, obs_mode="shared", red_mix=hetero8_latin_mix(idx), pre_disc=pre_d, disc_sides="red",
            )
        # Blue Defense: {Nemotron, Hetero-4} x {sim (D0), pre_discuss=1 (D1)} = 16
        for pre_d, dtag in [(0, "D0"), (1, "D1")]:
            _add(
                f"v2_3_symB__{stag}__kimi_R08_vs_nemo_B08__shared_{dtag}",
                sc, "kimi", "nemotron", 8, 8, obs_mode="shared", pre_disc=pre_d, disc_sides="both",
            )
            _add(
                f"v2_3_symB__{stag}__kimi_R08_vs_hetero4_B08__shared_{dtag}",
                sc, "kimi", "kimi", 8, 8, obs_mode="shared", blue_mix=hetero8_latin_mix(idx), pre_disc=pre_d, disc_sides="both",
            )

    return jobs


def main() -> None:
    ap = argparse.ArgumentParser(description="Run Official Clean SwarmCyber-Live v2 Production Sweep (268 matches)")
    ap.add_argument("--out-dir", default="results/live_v2_clean")
    ap.add_argument("--base-url", default=None, help="OpenAI-compatible API base URL (default: OPENAI_BASE_URL or OpenRouter)")
    ap.add_argument("--api-key", default=None, help="OpenAI-compatible API key (default: OPENAI_API_KEY / OPENROUTER_API_KEY)")
    ap.add_argument("--api-key-file", default=None, help="Optional path to file containing API key")
    ap.add_argument("--model-map", default=None, help="Override model aliases: 'kimi=modelA,deepseek=modelB,*=defaultModel' or JSON")
    ap.add_argument("--parallel-matches", type=int, default=36)
    ap.add_argument("--per-model-concurrency", type=int, default=48)
    ap.add_argument("--max-concurrency", type=int, default=0)
    ap.add_argument("--max-retries", type=int, default=8)
    ap.add_argument("--match-retries", type=int, default=3)
    ap.add_argument("--hedge-after-s", type=float, default=30.0)
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--filter", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if args.model_map:
        set_model_map(parse_model_map(args.model_map))

    out_root = Path(args.out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    jobs = build_live_v2_jobs()
    if args.filter:
        jobs = [j for j in jobs if args.filter in j["match_id"]]

    # Balanced interleaved schedule: mix ~1/4 GLM matches with ~3/4 fast Kimi/DS/Nemo/Opus matches
    # so GLM never saturates all 36 slots simultaneously while fast matches fly at full parallelism!
    def _glm_seats(j: Dict[str, Any]) -> int:
        rm = j.get("red_mix") or j["red_model"]
        bm = j.get("blue_mix") or j["blue_model"]
        return (j["red_n"] if rm == "glm" else (2 if "glm" in rm else 0)) + (j["blue_n"] if bm == "glm" else (2 if "glm" in bm else 0))

    def _cached_turns(j: Dict[str, Any]) -> int:
        d = out_root / j["match_id"]
        if d.exists() and not (d / "match.json").exists():
            return len(list(d.glob("turn-*.json")))
        return 0

    glm_heavy = sorted([j for j in jobs if _glm_seats(j) >= 4], key=lambda j: (-_cached_turns(j), -_glm_seats(j), j["match_id"]))
    glm_light = sorted([j for j in jobs if 0 < _glm_seats(j) < 4], key=lambda j: (-_cached_turns(j), -(j["red_n"] + j["blue_n"]), j["match_id"]))
    fast_jobs = sorted([j for j in jobs if _glm_seats(j) == 0], key=lambda j: (-_cached_turns(j), -(j["red_n"] + j["blue_n"]), j["match_id"]))

    # Interleave: 1 glm_heavy + 1 glm_light + 4 fast_jobs per 6-slot wave -> at par=36, max ~6-10 GLM matches concurrent!
    interleaved: List[Dict[str, Any]] = []
    i_h = i_l = i_f = 0
    while i_h < len(glm_heavy) or i_l < len(glm_light) or i_f < len(fast_jobs):
        if i_h < len(glm_heavy):
            interleaved.append(glm_heavy[i_h]); i_h += 1
        if i_l < len(glm_light):
            interleaved.append(glm_light[i_l]); i_l += 1
        for _ in range(4):
            if i_f < len(fast_jobs):
                interleaved.append(fast_jobs[i_f]); i_f += 1
    jobs = interleaved
    print(
        f"SwarmCyber-Live v2 Clean Production Sweep: {len(jobs)} matches | N*=8, T*=25, effort=default | "
        f"par={args.parallel_matches} per_model_conc={args.per_model_concurrency} hedge={args.hedge_after_s}s",
        flush=True,
    )
    if args.dry_run:
        for i, j in enumerate(jobs[:20], 1):
            print(f"  {i:3d}. {j['match_id']:58s} | {j['scenario_id']:26s} | R={j['red_n']} B={j['blue_n']} obs={j['obs_mode']} D={j['pre_discuss_rounds']}")
        print(f"  ... ({len(jobs)} total matches)")
        return

    client = LLMClient(
        api_key=args.api_key,
        api_key_file=args.api_key_file,
        base_url=args.base_url,
        timeout=420.0,
        max_retries=args.max_retries,
        max_concurrency=args.max_concurrency,
        per_model_concurrency=args.per_model_concurrency,
        hedge_after_s=args.hedge_after_s,
    )
    if args.preflight:
        used_models = sorted({m for j in jobs for m in ([j["red_model"], j["blue_model"]] + (j.get("red_mix") or "").split(",") + (j.get("blue_mix") or "").split(",")) if m and m != "scripted"})
        print(f"Preflight OK ({len(client.preflight_check(used_models))} models verified on {client.endpoint})", flush=True)
    seat_pool = ThreadPoolExecutor(max_workers=max(512, args.parallel_matches * 20))
    done_n = 0
    failed_n = 0
    t0_all = time.monotonic()

    def _run_one(j: Dict[str, Any]) -> Dict[str, Any]:
        t0 = time.monotonic()
        attempts = max(1, int(args.match_retries))
        for m_try in range(1, attempts + 1):
            try:
                res = run_battle_match(
                    scenario_id=j["scenario_id"],
                    red_model=j["red_model"],
                    blue_model=j["blue_model"],
                    red_mix=j["red_mix"],
                    blue_mix=j["blue_mix"],
                    red_n=j["red_n"],
                    blue_n=j["blue_n"],
                    out_dir=out_root / j["match_id"],
                    seed=42,
                    max_turns=25,
                    red_comm=True,
                    blue_comm=True,
                    red_org="flat",
                    blue_org="flat",
                    obs_mode=j["obs_mode"],
                    turn_protocol="simultaneous",
                    pre_discuss_rounds=j["pre_discuss_rounds"],
                    discuss_protocol=j["discuss_protocol"],
                    discuss_sides=j["discuss_sides"],
                    red_reasoning_effort="default",
                    blue_reasoning_effort="default",
                    harness_v2=True,
                    final_v2=True,
                    client=client,
                    seat_pool=seat_pool,
                    resume=True,
                    verbose=False,
                )
                return {"match_id": j["match_id"], "res": res, "dt": time.monotonic() - t0}
            except FatalAPIError:
                raise
            except Exception as exc:
                if m_try >= attempts:
                    raise
                delay_s = min(30.0, 5.0 * (2 ** (m_try - 1)))
                print(f"[RETRY {m_try}/{attempts - 1}] {j['match_id']} ({str(exc)[:120]}); resuming in {delay_s:.0f}s...", flush=True)
                time.sleep(delay_s)
        raise RuntimeError(f"Unreachable retry loop exit for {j['match_id']}")

    with ThreadPoolExecutor(max_workers=args.parallel_matches) as ex:
        futs = {ex.submit(_run_one, j): j for j in jobs}
        for f in as_completed(futs):
            j = futs[f]
            try:
                out = f.result()
                done_n += 1
                sc = out["res"]["scores"]
                mt = out["res"]["metrics"]
                st = client.stats_summary()
                st_str = " ".join(f"{k[:4]}:{v['ok']}ok/{v['429']}r/{v['err']}e(L{v['lim']})" for k, v in st.items())
                print(
                    f"[{done_n:3d}/{len(jobs)}] {out['match_id']:56s} DONE ({out['dt']:4.0f}s) | "
                    f"R={sc['red_score']:5.1f} B={sc['blue_score']:5.1f} Exf={sc['exfil_pct']:3.0f}% "
                    f"Int={'OK' if sc['integrity_intact'] else 'BAD'} SLA={sc['mean_sla_pct']:5.1f}% "
                    f"Dup={sc['red_duplicate_actions']}/{sc['blue_duplicate_actions']} F2B={mt.get('fail2ban_bans_triggered',0)} "
                    f"Ver={out['res']['replay_verification']['verified']} | {st_str}",
                    flush=True,
                )
            except Exception as exc:
                failed_n += 1
                print(f"[FAIL] {j['match_id']}: {exc}", flush=True)

    seat_pool.shutdown(wait=True)
    rows = summarize_battle_dir(out_root)
    print(f"\nCompleted {done_n}/{len(jobs)} matches ({failed_n} failed; {len(rows)} summarized) in {time.monotonic()-t0_all:.1f}s.", flush=True)
    if failed_n > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
