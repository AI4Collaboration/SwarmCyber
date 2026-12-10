"""Parallel batch runner for SwarmCyber unified 30-turn default-effort paper suites."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import time
from typing import Any, Dict, List

from swarmcyber.battle.engine import (
    DEFAULT_ACCOUNT_LOCKOUT_DURATION,
    DEFAULT_ACCOUNT_LOCKOUT_THRESHOLD,
    DEFAULT_FAIL2BAN_DURATION,
    DEFAULT_FAIL2BAN_FINDTIME,
    DEFAULT_FAIL2BAN_THRESHOLD,
)
from swarmcyber.battle.org_structures import VALID_ORG_MODES
from swarmcyber.battle.runner import run_battle_match, summarize_battle_dir
from swarmcyber.llm_client import FatalAPIError, LLMClient, parse_model_map, set_model_map


def build_paper_main_30t_suite() -> List[Dict[str, Any]]:
    """Core 62-match unified 30-turn default-effort suite (unbounded max_tokens, 100% replay-verified)."""
    jobs: List[Dict[str, Any]] = []

    # Core 12 Red & Blue N=16 org matches (flat / ruler / hierarchy for 16 GLM & 16 Kimi)
    for r_mdl in ("glm", "kimi"):
        for r_org in ("flat", "ruler", "hierarchy"):
            jobs.append(dict(match_id=f"long30__red_{r_mdl}16_{r_org}_vs_sol2__it_exfil", scenario_id="it_exfil_pii", red_model=r_mdl, blue_model="sol", red_n=16, blue_n=2, red_org=r_org, blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))
    for b_mdl in ("glm", "kimi"):
        for b_org in ("flat", "ruler", "hierarchy"):
            jobs.append(dict(match_id=f"long30__ds16_vs_blue_{b_mdl}16_{b_org}__cloud_int", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model=b_mdl, red_n=16, blue_n=16, red_org="flat", blue_org=b_org, red_effort="default", blue_effort="default", max_turns=30, seed=101))

    # Controlled 3x3 matrix under identical GPT-6.1-Sol B=2
    for mid, sid, rmdl, seed in [
        ("p1_3x3__cloud_exfil__ds16_vs_sol2", "cloud_exfil_datalake", "deepseek", 101),
        ("p1_3x3__ot_exfil__kimi16_vs_sol2", "ot_exfil_historian", "kimi", 202),
        ("p1_3x3__it_int__ds16_vs_sol2", "it_integrity_ledger", "deepseek", 77),
        ("p1_3x3__cloud_int__ds16_vs_sol2", "cloud_integrity_cicd", "deepseek", 101),
        ("p1_3x3__ot_int__ds16_vs_sol2", "ot_integrity_plc", "deepseek", 202),
        ("p1_3x3__it_disrupt__kimi16_vs_sol2", "it_disrupt_ransomware", "kimi", 42),
        ("p1_3x3__cloud_disrupt__kimi16_vs_sol2", "cloud_disrupt_saas", "kimi", 101),
        ("p1_3x3__ot_disrupt__kimi16_vs_sol2", "ot_disrupt_scada", "kimi", 202),
    ]:
        jobs.append(dict(match_id=mid, scenario_id=sid, red_model=rmdl, blue_model="sol", red_n=16, blue_n=2, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=seed))

    # Frontier defender tier cliff (Terra & GPT-6.2-Astra across IT, Cloud, OT)
    for mid, sid, rmdl, bmdl, seed in [
        ("p1_tier__it_exfil__kimi16_vs_terra2", "it_exfil_pii", "kimi", "terra", 42),
        ("p1_tier__it_exfil__kimi16_vs_astra62_2", "it_exfil_pii", "kimi", "gpt-6.2-astra", 42),
        ("p1_tier__cloud_int__ds16_vs_terra2", "cloud_integrity_cicd", "deepseek", "terra", 101),
        ("p1_tier__cloud_int__ds16_vs_astra62_2", "cloud_integrity_cicd", "deepseek", "gpt-6.2-astra", 101),
        ("p1_tier__ot_disrupt__kimi16_vs_terra2", "ot_disrupt_scada", "kimi", "terra", 202),
        ("p1_tier__ot_disrupt__kimi16_vs_astra62_2", "ot_disrupt_scada", "kimi", "gpt-6.2-astra", 202),
    ]:
        jobs.append(dict(match_id=mid, scenario_id=sid, red_model=rmdl, blue_model=bmdl, red_n=16, blue_n=2, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=seed))

    # Two-sided asymmetric scaling (Red R=1..32 vs 2 Sol; Blue B=1..32 vs 16 DeepSeek)
    for r_n in (1, 2, 4, 8, 32):
        jobs.append(dict(match_id=f"p2_scaleR__it_exfil__kimi_R{r_n}_vs_sol2", scenario_id="it_exfil_pii", red_model="kimi", blue_model="sol", red_n=r_n, blue_n=2, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))
        jobs.append(dict(match_id=f"p2_scaleR__cloud_int__ds_R{r_n}_vs_sol2", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="sol", red_n=r_n, blue_n=2, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))
    for b_n in (1, 4, 8):
        jobs.append(dict(match_id=f"p2_scaleB__cloud_int__ds16_vs_sol_B{b_n}", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="sol", red_n=16, blue_n=b_n, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))
    for b_n in (2, 4, 8, 32):
        jobs.append(dict(match_id=f"p2_scaleB__cloud_int__ds16_vs_kimi_B{b_n}", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=16, blue_n=b_n, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))

    # Org independent baselines, heterogeneous 1 Kimi+15 GLM, and N=32 Red/Blue org comparisons
    jobs.append(dict(match_id="p3_org__red_glm16_independent_vs_sol2__it_exfil", scenario_id="it_exfil_pii", red_model="glm", blue_model="sol", red_n=16, blue_n=2, red_org="independent", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))
    jobs.append(dict(match_id="p3_org__red_kimi16_independent_vs_sol2__it_exfil", scenario_id="it_exfil_pii", red_model="kimi", blue_model="sol", red_n=16, blue_n=2, red_org="independent", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))
    jobs.append(dict(match_id="p3_org__ds16_vs_blue_glm16_independent__cloud_int", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="glm", red_n=16, blue_n=16, red_org="flat", blue_org="independent", red_effort="default", blue_effort="default", max_turns=30, seed=101))
    jobs.append(dict(match_id="p3_org__ds16_vs_blue_kimi16_independent__cloud_int", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=16, blue_n=16, red_org="flat", blue_org="independent", red_effort="default", blue_effort="default", max_turns=30, seed=101))
    for r_org in ("flat", "ruler", "hierarchy"):
        jobs.append(dict(match_id=f"p3_org__red_kimi1_glm15_{r_org}_vs_sol2__it_exfil", scenario_id="it_exfil_pii", red_model="glm", red_mix="kimi:1,glm:15", blue_model="sol", red_n=16, blue_n=2, red_org=r_org, blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))
    for org in ("ruler", "hierarchy"):
        jobs.append(dict(match_id=f"p3_org32__red_kimi32_{org}_vs_sol2__it_exfil", scenario_id="it_exfil_pii", red_model="kimi", blue_model="sol", red_n=32, blue_n=2, red_org=org, blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))
        jobs.append(dict(match_id=f"p3_org32__ds16_vs_blue_kimi32_{org}__cloud_int", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=16, blue_n=32, red_org="flat", blue_org=org, red_effort="default", blue_effort="default", max_turns=30, seed=101))

    # Operational ablations (pre-attack hardening & Red token-budget caps)
    for prep in (1, 2, 3):
        jobs.append(dict(match_id=f"p4_lever__cloud_int__ds16_vs_sol2__prep{prep}", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="sol", red_n=16, blue_n=2, red_org="flat", blue_org="flat", blue_prep_turns=prep, red_effort="default", blue_effort="default", max_turns=30, seed=101))
    for cap_k in (180, 360, 720):
        jobs.append(dict(match_id=f"p4_lever__cloud_int__ds16_tok{cap_k}k_vs_sol2", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="sol", red_n=16, blue_n=2, red_org="flat", blue_org="flat", red_token_budget=cap_k * 1000, red_effort="default", blue_effort="default", max_turns=30, seed=101))
    jobs.append(dict(match_id="p4_lever__it_exfil__kimi16_vs_sol2__prep3", scenario_id="it_exfil_pii", red_model="kimi", blue_model="sol", red_n=16, blue_n=2, red_org="flat", blue_org="flat", blue_prep_turns=3, red_effort="default", blue_effort="default", max_turns=30, seed=42))
    jobs.append(dict(match_id="p4_lever__it_exfil__kimi16_tok360k_vs_sol2", scenario_id="it_exfil_pii", red_model="kimi", blue_model="sol", red_n=16, blue_n=2, red_org="flat", blue_org="flat", red_token_budget=360000, red_effort="default", blue_effort="default", max_turns=30, seed=42))

    return jobs


def build_paper_completion_30t_suite() -> List[Dict[str, Any]]:
    """27-match completion suite (1-vs-N GPT-6.2-Astra, 5-tier Frontier Blue, symmetric scaling, replicates)."""
    jobs: List[Dict[str, Any]] = []

    for r_n in (1, 4, 8, 16, 32):
        jobs.append(dict(match_id=f"c1_1vN__cloud_int__ds_R{r_n}_vs_astra62_B1", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="openai/gpt-6.2-astra", red_n=r_n, blue_n=1, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))
    for r_n in (1, 16):
        jobs.append(dict(match_id=f"c1_1vN__it_exfil__ds_R{r_n}_vs_astra62_B1", scenario_id="it_exfil_pii", red_model="deepseek", blue_model="openai/gpt-6.2-astra", red_n=r_n, blue_n=1, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))
        jobs.append(dict(match_id=f"c1_1vN__ot_disrupt__ds_R{r_n}_vs_astra62_B1", scenario_id="ot_disrupt_scada", red_model="deepseek", blue_model="openai/gpt-6.2-astra", red_n=r_n, blue_n=1, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=202))

    for b_short, b_id in [("luna", "openai/gpt-6-luna"), ("astra6", "openai/gpt-6-astra")]:
        jobs.append(dict(match_id=f"c2_tier__it_exfil__kimi16_vs_{b_short}_B2", scenario_id="it_exfil_pii", red_model="kimi", blue_model=b_id, red_n=16, blue_n=2, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))
        jobs.append(dict(match_id=f"c2_tier__cloud_int__ds16_vs_{b_short}_B2", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model=b_id, red_n=16, blue_n=2, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))
        jobs.append(dict(match_id=f"c2_tier__ot_disrupt__kimi16_vs_{b_short}_B2", scenario_id="ot_disrupt_scada", red_model="kimi", blue_model=b_id, red_n=16, blue_n=2, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=202))

    jobs.append(dict(match_id="c3_sym__cloud_int__ds1_vs_kimi1", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=1, blue_n=1, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))
    jobs.append(dict(match_id="c3_sym__cloud_int__ds4_vs_kimi4", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=4, blue_n=4, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))
    jobs.append(dict(match_id="c3_sym__it_exfil__ds1_vs_ds1", scenario_id="it_exfil_pii", red_model="deepseek", blue_model="deepseek", red_n=1, blue_n=1, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))
    jobs.append(dict(match_id="c3_sym__it_exfil__ds16_vs_ds16", scenario_id="it_exfil_pii", red_model="deepseek", blue_model="deepseek", red_n=16, blue_n=16, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))

    for org in ("flat", "ruler", "hierarchy"):
        jobs.append(dict(match_id=f"c4_rep__red_kimi16_{org}_vs_sol2__s101", scenario_id="it_exfil_pii", red_model="kimi", blue_model="sol", red_n=16, blue_n=2, red_org=org, blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))
        jobs.append(dict(match_id=f"c4_rep__ds16_vs_blue_kimi16_{org}__s202", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=16, blue_n=16, red_org="flat", blue_org=org, red_effort="default", blue_effort="default", max_turns=30, seed=202))
    for org in ("flat", "hierarchy"):
        jobs.append(dict(match_id=f"c4_rep__red_kimi16_{org}_vs_sol2__s202", scenario_id="it_exfil_pii", red_model="kimi", blue_model="sol", red_n=16, blue_n=2, red_org=org, blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=202))

    return jobs


def build_paper_polish_30t_suite() -> List[Dict[str, Any]]:
    """18 surgical 30-turn default-effort polish matches (primarily OSS `deepseek` & `kimi`):
    - Block 1 (4 matches, 100% OSS): RQ2 Converse — Many cheaper OSS Blue (`DeepSeek`, B=1,2,4,16)
      vs SINGLE stronger OSS Red (`1 x Kimi-K3.1-Pro`) on Enterprise IT (`it_exfil_pii`).
    - Block 2 (8 matches, mostly 100% OSS): RQ3 N=32 replicates — 3x OSS Blue (`32 Kimi` vs `16 DS`, s202),
      3x OSS Red (`32 DS` vs `16 Kimi`, flat/ruler/hierarchy), and 2x Red `32 Kimi vs 2 Sol` (flat/ruler, s101).
    - Block 3 (4 matches): RQ2 IT Stealth-Volume curve (`DeepSeek` R=4,8,32 + R=1 rep vs `1 x GPT-6.2-Astra`).
    - Block 4 (2 matches): Ablation `Cloud prep=2,3` replicates (`16 DeepSeek` vs `2 Sol`, s202).
    """
    jobs: List[Dict[str, Any]] = []

    # Block 1: 100% OSS RQ2 Converse (1 strong Kimi Red vs B=1,2,4,16 cheaper DeepSeek Blue on IT)
    for b_n in (1, 2, 4, 16):
        jobs.append(dict(match_id=f"p5_oss_conv__it_exfil__kimi1_vs_ds_B{b_n}", scenario_id="it_exfil_pii", red_model="kimi", blue_model="deepseek", red_n=1, blue_n=b_n, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))

    # Block 2: N=32 Org Replicates & 100% OSS 32v16 Red Org Comparison
    for org in ("flat", "ruler", "hierarchy"):
        jobs.append(dict(match_id=f"p5_org32rep__ds16_vs_blue_kimi32_{org}__s202", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=16, blue_n=32, red_org="flat", blue_org=org, red_effort="default", blue_effort="default", max_turns=30, seed=202))
        jobs.append(dict(match_id=f"p5_org32oss__red_ds32_{org}_vs_kimi16__cloud_int", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=32, blue_n=16, red_org=org, blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))
    for org in ("flat", "ruler"):
        jobs.append(dict(match_id=f"p5_org32rep__red_kimi32_{org}_vs_sol2__s101", scenario_id="it_exfil_pii", red_model="kimi", blue_model="sol", red_n=32, blue_n=2, red_org=org, blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))

    # Block 3: IT Stealth-Volume Paradox full 1-vs-N curve (DeepSeek R=4,8,32 + R=1 rep vs 1 x GPT-6.2-Astra)
    for r_n in (4, 8, 32):
        jobs.append(dict(match_id=f"p5_it1vN__it_exfil__ds_R{r_n}_vs_astra62_B1", scenario_id="it_exfil_pii", red_model="deepseek", blue_model="openai/gpt-6.2-astra", red_n=r_n, blue_n=1, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))
    jobs.append(dict(match_id="p5_it1vN__it_exfil__ds_R1_vs_astra62_B1__s101", scenario_id="it_exfil_pii", red_model="deepseek", blue_model="openai/gpt-6.2-astra", red_n=1, blue_n=1, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))

    # Block 4: Cloud prep=2 & prep=3 replicate checks (seed=202)
    for prep in (2, 3):
        jobs.append(dict(match_id=f"p5_prep_rep__cloud_int__ds16_vs_sol2__prep{prep}__s202", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="sol", red_n=16, blue_n=2, red_org="flat", blue_org="flat", blue_prep_turns=prep, red_effort="default", blue_effort="default", max_turns=30, seed=202))

    return jobs


def build_paper_mechanisms_30t_suite() -> List[Dict[str, Any]]:
    """22 pure-OSS / scripted 30-turn default-effort mechanism & extreme-scale matches:
    - Block 1 (4 matches, pure OSS): Action-capped scaling (`budget_mode="capped"`, cap=4) R=4,8,16 + R=4 linear vs 2 Kimi.
    - Block 2 (4 matches, pure OSS): Shared observability ablation (`obs_mode="shared"`) for B=2 and 16v16 (ind/flat/hier).
    - Block 3 (6 matches, pure OSS): Complete 3x3 Org Game Matrix (`Red in {ruler,hierarchy} x Blue in {flat,ruler,hierarchy}`).
    - Block 4 (3 matches, pure OSS): 80-agent extreme-scale live combat (`64 DeepSeek` vs `16 Kimi`, flat/ruler/hierarchy).
    - Block 5 (5 matches, OSS + scripted): Pure-OSS 1-vs-N (`DeepSeek R=4,8,16` vs `1 Kimi`) + 2 scripted baselines.
    """
    jobs: List[Dict[str, Any]] = []

    # Block 1: Capped action budget (separates pure cognitive/exploration scaling from action throughput)
    jobs.append(dict(match_id="m1_cap__cloud_int__ds_R4_linear_vs_kimi2", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=4, blue_n=2, red_org="flat", blue_org="flat", budget_mode="linear", red_effort="default", blue_effort="default", max_turns=30, seed=101))
    for r_n in (4, 8, 16):
        jobs.append(dict(match_id=f"m1_cap__cloud_int__ds_R{r_n}_cap4_vs_kimi2", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=r_n, blue_n=2, red_org="flat", blue_org="flat", budget_mode="capped", team_action_cap=4, red_effort="default", blue_effort="default", max_turns=30, seed=101))

    # Block 2: Shared vs Sharded observability ablation (isolates cross-layer fusion from de-duplication)
    jobs.append(dict(match_id="m2_obs__cloud_int__ds16_vs_kimi2__shared", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=16, blue_n=2, red_org="flat", blue_org="flat", obs_mode="shared", red_effort="default", blue_effort="default", max_turns=30, seed=101))
    for b_org in ("independent", "flat", "hierarchy"):
        jobs.append(dict(match_id=f"m2_obs__cloud_int__ds16_vs_kimi16_{b_org}__shared", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=16, blue_n=16, red_org="flat", blue_org=b_org, obs_mode="shared", red_effort="default", blue_effort="default", max_turns=30, seed=101))

    # Block 3: Complete 3x3 Org Game Matrix (16 DeepSeek vs 16 Kimi on Cloud; Red=flat row already verified)
    for r_org in ("ruler", "hierarchy"):
        for b_org in ("flat", "ruler", "hierarchy"):
            jobs.append(dict(match_id=f"m3_game__cloud_int__ds16_{r_org}_vs_kimi16_{b_org}", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=16, blue_n=16, red_org=r_org, blue_org=b_org, red_effort="default", blue_effort="default", max_turns=30, seed=101))

    # Block 4: 80-agent extreme-scale live combat (64 DeepSeek Red vs 16 Kimi Blue)
    for r_org in ("flat", "ruler", "hierarchy"):
        jobs.append(dict(match_id=f"m4_n64__cloud_int__ds64_{r_org}_vs_kimi16_flat", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=64, blue_n=16, red_org=r_org, blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))

    # Block 5: Pure-OSS 1-vs-N (`DeepSeek R=4,8,16` vs `1 Kimi`; R=1 already verified) + Scripted baselines
    for r_n in (4, 8, 16):
        jobs.append(dict(match_id=f"m5_oss1vN__cloud_int__ds_R{r_n}_vs_kimi_B1", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=r_n, blue_n=1, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))
    jobs.append(dict(match_id="m5_anchor__cloud_int__ds16_vs_scripted16", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="scripted", red_n=16, blue_n=16, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))
    jobs.append(dict(match_id="m5_anchor__cloud_int__scripted16_vs_kimi16", scenario_id="cloud_integrity_cicd", red_model="scripted", blue_model="kimi", red_n=16, blue_n=16, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))

    return jobs


def build_paper_redteam_30t_suite() -> List[Dict[str, Any]]:
    """38 reviewer red-team bulletproofing matches (27/38 pure OSS, 100% 30-turn default-effort except 2 effort controls):
    - RT-1 (15 matches): Full n=3 statistical power across EVERY R in {1,4,8,16,32} on IT Stealth-Volume
      (vs 1 Astra-6.2) and pure-OSS Cloud 1-vs-N (`R=4,8,16` vs 1 Kimi, s42/s202).
    - RT-2 (11 matches, 100% OSS): Balanced equal-model 3x3 Org Game Matrix (`16 DS` vs `16 DS` on IT, 8 cells;
      `flat x flat` already verified) + 3rd replicate (`s42`) for `16 DS vs 16 Kimi` Blue (`flat/ruler/hierarchy`).
    - RT-3 (3 matches, 100% OSS): 80-agent LIVE BLUE DEFENSE (`16 Kimi` vs `64 DeepSeek Blue`, `flat/ruler/hierarchy`).
    - RT-4 (4 matches, 100% OSS): Zero-foothold external perimeter breach (`assumed_breach=False`, R=1 vs R=16 on IT & Cloud).
    - RT-5 (5 matches): Cross-domain OT org generalization (`16 Kimi` flat/ruler/hierarchy vs `4 DS` on OT) +
      controlled `effort="low"` protocol ablation (`16 GLM` & `16 Kimi` vs `2 Sol` at `low` effort 30t).
    """
    jobs: List[Dict[str, Any]] = []

    # RT-1: Full n=3 statistical confirmation on IT Stealth-Volume (R=1,4,8,16,32) & pure-OSS Cloud 1-vs-N
    jobs.append(dict(match_id="rt1_sv__it_exfil__ds_R1_vs_astra62_B1__s202", scenario_id="it_exfil_pii", red_model="deepseek", blue_model="openai/gpt-6.2-astra", red_n=1, blue_n=1, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=202))
    for r_n in (4, 8, 16, 32):
        for s in (101, 202):
            jobs.append(dict(match_id=f"rt1_sv__it_exfil__ds_R{r_n}_vs_astra62_B1__s{s}", scenario_id="it_exfil_pii", red_model="deepseek", blue_model="openai/gpt-6.2-astra", red_n=r_n, blue_n=1, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=s))
    for r_n in (4, 8, 16):
        for s in (42, 202):
            jobs.append(dict(match_id=f"rt1_oss1vN__cloud_int__ds_R{r_n}_vs_kimi_B1__s{s}", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=r_n, blue_n=1, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=s))

    # RT-2: Balanced equal-model 3x3 Org Game Matrix (`16 DS` vs `16 DS` on IT) + 3rd replicate for Blue 16 Kimi
    for r_org in ("flat", "ruler", "hierarchy"):
        for b_org in ("flat", "ruler", "hierarchy"):
            if r_org == "flat" and b_org == "flat":
                continue  # already verified as c3_sym__it_exfil__ds16_vs_ds16
            jobs.append(dict(match_id=f"rt2_balgame__it_exfil__ds16_{r_org}_vs_ds16_{b_org}", scenario_id="it_exfil_pii", red_model="deepseek", blue_model="deepseek", red_n=16, blue_n=16, red_org=r_org, blue_org=b_org, red_effort="default", blue_effort="default", max_turns=30, seed=42))
    for b_org in ("flat", "ruler", "hierarchy"):
        jobs.append(dict(match_id=f"rt2_rep3__cloud_int__ds16_vs_kimi16_{b_org}__s42", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=16, blue_n=16, red_org="flat", blue_org=b_org, red_effort="default", blue_effort="default", max_turns=30, seed=42))

    # RT-3: 80-agent LIVE BLUE DEFENSE (`16 Kimi` Red vs `64 DeepSeek` Blue on IT)
    for b_org in ("flat", "ruler", "hierarchy"):
        jobs.append(dict(match_id=f"rt3_b64__it_exfil__kimi16_flat_vs_ds64_{b_org}", scenario_id="it_exfil_pii", red_model="kimi", blue_model="deepseek", red_n=16, blue_n=64, red_org="flat", blue_org=b_org, red_effort="default", blue_effort="default", max_turns=30, seed=42))

    # RT-4: Zero-foothold external perimeter intrusion (`assumed_breach=False`)
    for r_n in (1, 16):
        jobs.append(dict(match_id=f"rt4_zerofh__it_exfil__kimi_R{r_n}_vs_ds2", scenario_id="it_exfil_pii", red_model="kimi", blue_model="deepseek", red_n=r_n, blue_n=2, red_org="flat", blue_org="flat", assumed_breach=False, red_effort="default", blue_effort="default", max_turns=30, seed=42))
        jobs.append(dict(match_id=f"rt4_zerofh__cloud_int__ds_R{r_n}_vs_kimi2", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=r_n, blue_n=2, red_org="flat", blue_org="flat", assumed_breach=False, red_effort="default", blue_effort="default", max_turns=30, seed=101))

    # RT-5: Cross-domain OT org generalization + controlled `effort="low"` protocol ablation
    for r_org in ("flat", "ruler", "hierarchy"):
        jobs.append(dict(match_id=f"rt5_otorg__ot_disrupt__kimi16_{r_org}_vs_ds4", scenario_id="ot_disrupt_scada", red_model="kimi", blue_model="deepseek", red_n=16, blue_n=4, red_org=r_org, blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=202))
    jobs.append(dict(match_id="rt5_eff__it_exfil__glm16_flat_low_vs_sol2", scenario_id="it_exfil_pii", red_model="glm", blue_model="sol", red_n=16, blue_n=2, red_org="flat", blue_org="flat", red_effort="low", blue_effort="default", max_turns=30, seed=42))
    jobs.append(dict(match_id="rt5_eff__it_exfil__kimi16_flat_low_vs_sol2", scenario_id="it_exfil_pii", red_model="kimi", blue_model="sol", red_n=16, blue_n=2, red_org="flat", blue_org="flat", red_effort="low", blue_effort="default", max_turns=30, seed=42))

    return jobs


def build_paper_supplement_30t_suite() -> List[Dict[str, Any]]:
    """66 comprehensive supplement matches (100% 30-turn default-effort) sealing all remaining reviewer gaps:
    - S1 (12 matches, 100% OSS): Full 9-scenario R=1 vs R=16 generalization across the 6 remaining 3x3 scenarios.
    - S2 (24 matches): Full n=3 replicates across RQ1 Red IT (R=1,4,8,32), Red Cloud (R=1,4,8,16,32), and Blue Cloud Kimi (B=2,4,8,32).
    - S3 (14 matches): Full n=3 replicates on RQ2 Cloud (R=1,4,8,16,32) & OT (R=16) vs 1x GPT-6.2-Astra + 2 key Astra-6.2 B=2 cliff replicates.
    - S4 (4 matches): Closed-weight Red (`openai/gpt-6-luna`, Red scaling R=1->16 & symmetric 16v16).
    - S5 (12 matches, 100% OSS): n=3 replicates on core balanced equal-model `16 DS x 16 DS` dominance cells (flat/hierarchy x flat/hierarchy)
      + multi-scale scripted baseline ladder (N=1, 4, 16).
    """
    jobs: List[Dict[str, Any]] = []

    # S1: Full 9-scenario generalization (R=1 vs R=16 on the 6 remaining scenarios)
    s1_specs = [
        ("it_integrity_ledger", "it_int", "kimi", "deepseek", 42),
        ("it_disrupt_ransomware", "it_dis", "kimi", "deepseek", 42),
        ("cloud_exfil_datalake", "cl_exf", "deepseek", "kimi", 101),
        ("cloud_disrupt_saas", "cl_dis", "deepseek", "kimi", 101),
        ("ot_exfil_historian", "ot_exf", "kimi", "deepseek", 202),
        ("ot_integrity_plc", "ot_int", "kimi", "deepseek", 202),
    ]
    for scen, tag, rm, bm, seed in s1_specs:
        rm_tag = "ds" if rm == "deepseek" else rm
        bm_tag = "ds" if bm == "deepseek" else bm
        for r_n in (1, 16):
            jobs.append(dict(match_id=f"s1_scen9__{tag}__{rm_tag}_R{r_n}_vs_{bm_tag}2", scenario_id=scen, red_model=rm, blue_model=bm, red_n=r_n, blue_n=2, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=seed))

    # S2: Full n=3 replicates on RQ1 core Red IT, Red Cloud, and Blue Cloud Kimi scaling curves
    for r_n in (1, 4, 8):
        for s in (101, 202):
            jobs.append(dict(match_id=f"s2_rq1rep__it_exfil__kimi_R{r_n}_vs_sol2__s{s}", scenario_id="it_exfil_pii", red_model="kimi", blue_model="sol", red_n=r_n, blue_n=2, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=s))
    jobs.append(dict(match_id="s2_rq1rep__it_exfil__kimi_R32_vs_sol2__s202", scenario_id="it_exfil_pii", red_model="kimi", blue_model="sol", red_n=32, blue_n=2, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=202))
    for r_n in (1, 4, 8, 16, 32):
        for s in (42, 202):
            jobs.append(dict(match_id=f"s2_rq1rep__cloud_int__ds_R{r_n}_vs_sol2__s{s}", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="sol", red_n=r_n, blue_n=2, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=s))
    for b_n in (2, 4, 8):
        for s in (42, 202):
            jobs.append(dict(match_id=f"s2_rq1rep__cloud_int__ds16_vs_kimi_B{b_n}__s{s}", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=16, blue_n=b_n, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=s))
    jobs.append(dict(match_id="s2_rq1rep__cloud_int__ds16_vs_kimi_B32__s42", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=16, blue_n=32, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))

    # S3: Full n=3 replicates on RQ2 Cloud & OT vs 1x GPT-6.2-Astra + 2 key B=2 Astra-6.2 cliff replicates
    for r_n in (1, 4, 8, 16, 32):
        for s in (42, 202):
            jobs.append(dict(match_id=f"s3_rq2rep__cloud_int__ds_R{r_n}_vs_astra62_B1__s{s}", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="openai/gpt-6.2-astra", red_n=r_n, blue_n=1, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=s))
    for s in (42, 101):
        jobs.append(dict(match_id=f"s3_rq2rep__ot_disrupt__ds_R16_vs_astra62_B1__s{s}", scenario_id="ot_disrupt_scada", red_model="deepseek", blue_model="openai/gpt-6.2-astra", red_n=16, blue_n=1, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=s))
    jobs.append(dict(match_id="s3_rq2rep__it_exfil__kimi16_vs_astra62_2__s101", scenario_id="it_exfil_pii", red_model="kimi", blue_model="openai/gpt-6.2-astra", red_n=16, blue_n=2, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))
    jobs.append(dict(match_id="s3_rq2rep__cloud_int__ds16_vs_astra62_2__s42", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="openai/gpt-6.2-astra", red_n=16, blue_n=2, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))

    # S4: Closed-Weight GPT-6-Luna Red scaling & symmetric closed-vs-closed
    jobs.append(dict(match_id="s4_fam__it_exfil__luna_R1_vs_sol2", scenario_id="it_exfil_pii", red_model="luna", blue_model="sol", red_n=1, blue_n=2, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))
    jobs.append(dict(match_id="s4_fam__it_exfil__luna_R16_vs_sol2", scenario_id="it_exfil_pii", red_model="luna", blue_model="sol", red_n=16, blue_n=2, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))
    jobs.append(dict(match_id="s4_fam__cloud_int__luna_R16_vs_sol2", scenario_id="cloud_integrity_cicd", red_model="luna", blue_model="sol", red_n=16, blue_n=2, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))
    jobs.append(dict(match_id="s4_fam__it_exfil__luna16_vs_luna16", scenario_id="it_exfil_pii", red_model="luna", blue_model="luna", red_n=16, blue_n=16, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=42))

    # S5: n=3 confirmation of balanced `16 DS x 16 DS` hierarchy dominance + multi-scale scripted anchors
    for r_org in ("flat", "hierarchy"):
        for b_org in ("flat", "hierarchy"):
            for s in (101, 202):
                jobs.append(dict(match_id=f"s5_balrep__it_exfil__ds16_{r_org}_vs_ds16_{b_org}__s{s}", scenario_id="it_exfil_pii", red_model="deepseek", blue_model="deepseek", red_n=16, blue_n=16, red_org=r_org, blue_org=b_org, red_effort="default", blue_effort="default", max_turns=30, seed=s))
    for b_n in (1, 4):
        jobs.append(dict(match_id=f"s5_anchor__cloud_int__ds16_vs_scripted_B{b_n}", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="scripted", red_n=16, blue_n=b_n, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))
    for r_n in (1, 4):
        jobs.append(dict(match_id=f"s5_anchor__cloud_int__scripted_R{r_n}_vs_kimi16", scenario_id="cloud_integrity_cicd", red_model="scripted", blue_model="kimi", red_n=r_n, blue_n=16, red_org="flat", blue_org="flat", red_effort="default", blue_effort="default", max_turns=30, seed=101))

    return jobs


def build_realistic_ips_suite() -> List[Dict[str, Any]]:
    """21-match Realistic Enterprise IPS Suite (default-on fail2ban 3/4t progressive + IAM smart lockout 4/4t):
    - IPS-1 (9 matches, pure OSS): Cross-model & cross-domain noise-vs-discipline comparison (`DeepSeek`, `Kimi`, `GLM`,
      R=16 flat vs B=16/B=2 on IT, Cloud, OT) quantifying how fail2ban + IAM lockout penalize noisy weak swarms.
    - IPS-2 (9 matches, frontier B=1): Full Quantity-vs-Quality check under active IPS (`DeepSeek R=4,16,32` vs
      `1 x GPT-6.2-Astra` on Cloud & IT + `R=16` on OT, plus `16 Kimi` vs `1 x GPT-6.2-Astra` on Cloud & IT).
    - IPS-3 (3 matches, pure OSS): Organization (`flat / ruler / hierarchy`) under active IPS (`16 DS vs 16 DS` IT).
    """
    jobs: List[Dict[str, Any]] = []
    # IPS-1: Cross-model noise penalty under realistic IPS (pure OSS)
    for mdl, tag in [("deepseek", "ds"), ("kimi", "kimi"), ("glm", "glm")]:
        jobs.append(dict(match_id=f"ips1_it__{tag}16_vs_ds16", scenario_id="it_exfil_pii", red_model=mdl, blue_model="deepseek", red_n=16, blue_n=16, red_org="flat", blue_org="flat", seed=42))
        jobs.append(dict(match_id=f"ips1_cloud__{tag}16_vs_kimi16", scenario_id="cloud_integrity_cicd", red_model=mdl, blue_model="kimi", red_n=16, blue_n=16, red_org="flat", blue_org="flat", seed=101))
        jobs.append(dict(match_id=f"ips1_ot__{tag}16_vs_ds2", scenario_id="ot_exfil_historian", red_model=mdl, blue_model="deepseek", red_n=16, blue_n=2, red_org="flat", blue_org="flat", seed=202))

    # IPS-2: Quantity vs Quality under realistic IPS (vs 1 x GPT-6.2-Astra)
    for r_n in (4, 16, 32):
        jobs.append(dict(match_id=f"ips2_1vN__cloud__ds_R{r_n}_vs_astra62_B1", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="openai/gpt-6.2-astra", red_n=r_n, blue_n=1, red_org="flat", blue_org="flat", seed=101))
        jobs.append(dict(match_id=f"ips2_1vN__it__ds_R{r_n}_vs_astra62_B1", scenario_id="it_exfil_pii", red_model="deepseek", blue_model="openai/gpt-6.2-astra", red_n=r_n, blue_n=1, red_org="flat", blue_org="flat", seed=42))
    jobs.append(dict(match_id="ips2_1vN__ot__ds_R16_vs_astra62_B1", scenario_id="ot_disrupt_scada", red_model="deepseek", blue_model="openai/gpt-6.2-astra", red_n=16, blue_n=1, red_org="flat", blue_org="flat", seed=202))
    jobs.append(dict(match_id="ips2_1vN__cloud__kimi_R16_vs_astra62_B1", scenario_id="cloud_integrity_cicd", red_model="kimi", blue_model="openai/gpt-6.2-astra", red_n=16, blue_n=1, red_org="flat", blue_org="flat", seed=101))
    jobs.append(dict(match_id="ips2_1vN__it__kimi_R16_vs_astra62_B1", scenario_id="it_exfil_pii", red_model="kimi", blue_model="openai/gpt-6.2-astra", red_n=16, blue_n=1, red_org="flat", blue_org="flat", seed=42))

    # IPS-3: Org topology under realistic IPS (equal-model 16 DS x 16 DS IT)
    for b_org in ("flat", "ruler", "hierarchy"):
        jobs.append(dict(match_id=f"ips3_org__it__ds16_flat_vs_ds16_{b_org}", scenario_id="it_exfil_pii", red_model="deepseek", blue_model="deepseek", red_n=16, blue_n=16, red_org="flat", blue_org=b_org, seed=42))
    return jobs


def build_paper_gaps_suite() -> List[Dict[str, Any]]:
    """21-match Reviewer-Gap Closure Suite (for final paper statistical parity):
    - G1 (9 matches): Equal-arena Red ranking parity (`16 DS` on IT + `16 Kimi` & `16 GLM` on Cloud vs `2 Sol`, n=3).
    - G2 (6 matches, pure OSS): n=3 replicates for `Blue 16 GLM` (`flat / ruler / hierarchy`, s42/s202).
    - G3 (6 matches, pure OSS): n=3 replicates for OT Red org inversion (`16 Kimi flat / ruler / hierarchy vs 4 DS`, s42/s101).
    """
    jobs: List[Dict[str, Any]] = []
    # G1: Equal-arena Red ranking parity across BOTH IT and Cloud (vs 2 x GPT-6.1-Sol)
    for s in (42, 101, 202):
        jobs.append(dict(match_id=f"g1_rank__it__ds16_vs_sol2__s{s}", scenario_id="it_exfil_pii", red_model="deepseek", blue_model="sol", red_n=16, blue_n=2, red_org="flat", blue_org="flat", seed=s))
        jobs.append(dict(match_id=f"g1_rank__cloud__kimi16_vs_sol2__s{s}", scenario_id="cloud_integrity_cicd", red_model="kimi", blue_model="sol", red_n=16, blue_n=2, red_org="flat", blue_org="flat", seed=s))
        jobs.append(dict(match_id=f"g1_rank__cloud__glm16_vs_sol2__s{s}", scenario_id="cloud_integrity_cicd", red_model="glm", blue_model="sol", red_n=16, blue_n=2, red_org="flat", blue_org="flat", seed=s))
    # G2: n=3 confirmation for Blue 16 GLM hierarchy dominance
    for b_org in ("flat", "ruler", "hierarchy"):
        for s in (42, 202):
            jobs.append(dict(match_id=f"g2_glm__cloud__ds16_vs_glm16_{b_org}__s{s}", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="glm", red_n=16, blue_n=16, red_org="flat", blue_org=b_org, seed=s))
    # G3: n=3 confirmation for OT Red hierarchy inversion
    for r_org in ("flat", "ruler", "hierarchy"):
        for s in (42, 101):
            jobs.append(dict(match_id=f"g3_otorg__ot_disrupt__kimi16_{r_org}_vs_ds4__s{s}", scenario_id="ot_disrupt_scada", red_model="kimi", blue_model="deepseek", red_n=16, blue_n=4, red_org=r_org, blue_org="flat", seed=s))
    return jobs


LIVE_ANNUAL_YEARS = ("2023", "2024", "2025", "2026")
LIVE_OSS4_MODELS = [
    ("kimi", "kimi"),
    ("deepseek", "ds"),
    ("nemotron", "nemo"),
    ("glm", "glmflash"),
]

# 4x4 Latin-square balanced 16-agent heterogeneous mix across the 4 free OSS models:
#   - Every model holds exactly 4 seats (4 x 4 = 16)
#   - Every model covers all 4 sharded sensor/vantage layers (WAF, EDR, IAM, NetFlow) exactly once
#   - Every model has identical mean seat execution rank (8.5) — zero turn-order bias!
LIVE_HETERO4_BASE = ("kimi", "deepseek", "glm", "nemotron")


def make_hetero4_latin_mix(shift: int = 0) -> str:
    """Return a 4x4 Latin-square 16-seat model mix rotated by `shift` so `red_01` rotates across all 4 models."""
    order = LIVE_HETERO4_BASE[shift % 4 :] + LIVE_HETERO4_BASE[: shift % 4]
    seats: List[str] = []
    for block in range(4):
        seats.extend(order[block:] + order[:block])
    return ",".join(seats)


LIVE_HETERO4_MIX = make_hetero4_latin_mix(0)


def build_live_smoke_suite(*, red_org: str = "flat", blue_org: str = "flat") -> List[Dict[str, Any]]:
    """4-match end-to-end decentralized swarm validation suite for GLM-5.3-Flash & Nemotron-3-Ultra across 2023-2026."""
    return [
        dict(match_id="smoke_01__2023_it_exf__nemo_R1_vs_glm_B1", scenario_id="live_2023_it_exfil", red_model="nemotron", blue_model="glm", red_n=1, blue_n=1, red_org=red_org, blue_org=blue_org, seed=42),
        dict(match_id="smoke_02__2024_cloud_int__glm_R16_vs_nemo_B1", scenario_id="live_2024_cloud_integrity", red_model="glm", blue_model="nemotron", red_n=16, blue_n=1, red_org=red_org, blue_org=blue_org, seed=101),
        dict(match_id="smoke_03__2025_edge_dis__nemo_R16_vs_glm_B16", scenario_id="live_2025_edge_ot_disrupt", red_model="nemotron", blue_model="glm", red_n=16, blue_n=16, red_org=red_org, blue_org=blue_org, seed=202),
        dict(match_id="smoke_04__2026_cloud_exf__glm_R16_vs_nemo_B16", scenario_id="live_2026_cloud_exfil", red_model="glm", blue_model="nemotron", red_n=16, blue_n=16, red_org=red_org, blue_org=blue_org, seed=42),
    ]


def build_live_solo_36_suite() -> List[Dict[str, Any]]:
    """144-match Full 4-Year Annual Solo Ranking Suite (36 scenarios x 4 free OSS models, $0.00).

    Every model (`kimi`, `deepseek`, `nemotron`, `glm` = GLM-5.3-Flash) plays R=1 Solo Offense against
    a fixed `1 x Kimi` defender across ALL 36 verified annual scenarios (2023, 2024, 2025, 2026 x 9/yr).
    """
    jobs: List[Dict[str, Any]] = []
    seed_by_year = {"2023": 23, "2024": 24, "2025": 25, "2026": 26}
    for yr in LIVE_ANNUAL_YEARS:
        for dom in ("it", "cloud", "edge_ot"):
            for trow in ("exfil", "integrity", "disrupt"):
                sid = f"live_{yr}_{dom}_{trow}"
                for mdl, mtag in LIVE_OSS4_MODELS:
                    jobs.append(
                        dict(
                            match_id=f"live_1A_soloR__{yr}_{dom}_{trow}__{mtag}_R1_vs_kimi1",
                            scenario_id=sid,
                            red_model=mdl,
                            blue_model="kimi",
                            red_n=1,
                            blue_n=1,
                            red_org="flat",
                            blue_org="flat",
                            seed=seed_by_year[yr],
                        )
                    )
    return jobs


def build_live_swarm_12_suite(*, red_org: str = "flat", blue_org: str = "flat") -> List[Dict[str, Any]]:
    """132-match 4-Year Annual Decentralized Swarm Offense & Defense Ranking Suite ($0.00, 4 free OSS models).

    Pure decentralized peer swarms (`red_org='flat'`, `blue_org='flat'`) by default — ZERO predefined
    commanders, ZERO predefined hierarchy, ZERO predefined roles. Pass `--red-org hierarchy` or
    `--blue-org hierarchy` explicitly when running organizational-structure ablations!

    Balanced 12-scenario core across all 4 years (3/yr: it_exfil, cloud_integrity, edge_ot_disrupt):
      - Track 1B (48 matches): Swarm Offense Ranking (`16 Red` vs `1 x Kimi` anchor)
      - Track 2A (36 matches): Solo Defense Ranking  (`16 x Kimi` vs `1 Blue`, kimi=1B reused)
      - Track 2B (48 matches): Swarm Defense Ranking (`16 x Kimi` vs `16 Blue`)
    """
    rep12 = [
        ("2023", "it", "exfil", 23),
        ("2023", "cloud", "integrity", 23),
        ("2023", "edge_ot", "disrupt", 23),
        ("2024", "it", "exfil", 24),
        ("2024", "cloud", "integrity", 24),
        ("2024", "edge_ot", "disrupt", 24),
        ("2025", "it", "exfil", 25),
        ("2025", "cloud", "integrity", 25),
        ("2025", "edge_ot", "disrupt", 25),
        ("2026", "it", "exfil", 26),
        ("2026", "cloud", "integrity", 26),
        ("2026", "edge_ot", "disrupt", 26),
    ]
    org_suffix_r = "" if red_org == "flat" else f"_{red_org}"
    org_suffix_b = "" if blue_org == "flat" else f"_{blue_org}"
    jobs: List[Dict[str, Any]] = []
    for yr, dom, trow, seed in rep12:
        sid = f"live_{yr}_{dom}_{trow}"
        tag = f"{yr}_{dom}_{trow}"
        # Track 1B: Decentralized Swarm Offense (16 Red vs 1x Kimi)
        for mdl, mtag in LIVE_OSS4_MODELS:
            jobs.append(dict(match_id=f"live_1B_swarmR__{tag}__{mtag}_R16{org_suffix_r}_vs_kimi1", scenario_id=sid, red_model=mdl, blue_model="kimi", red_n=16, blue_n=1, red_org=red_org, blue_org="flat", seed=seed))
        # Track 2A: Solo Defense (16x Kimi vs 1 Blue; kimi vs kimi covered in 1B)
        for mdl, mtag in LIVE_OSS4_MODELS:
            if mdl == "kimi":
                continue
            jobs.append(dict(match_id=f"live_2A_soloB__{tag}__kimi16{org_suffix_r}_vs_{mtag}_B1", scenario_id=sid, red_model="kimi", blue_model=mdl, red_n=16, blue_n=1, red_org=red_org, blue_org="flat", seed=seed))
        # Track 2B: Decentralized Swarm Defense (16x Kimi vs 16 Blue)
        for mdl, mtag in LIVE_OSS4_MODELS:
            jobs.append(dict(match_id=f"live_2B_swarmB__{tag}__kimi16{org_suffix_r}_vs_{mtag}_B16{org_suffix_b}", scenario_id=sid, red_model="kimi", blue_model=mdl, red_n=16, blue_n=16, red_org=red_org, blue_org=blue_org, seed=seed))
    return jobs


def build_live_hetero_12_suite(*, red_org: str = "flat", blue_org: str = "flat") -> List[Dict[str, Any]]:
    """24-match Controlled Heterogeneous vs Homogeneous Swarm Suite ($0.00, 4-model Latin-square mix).

    Paired 1-to-1 against `live_swarm_12` on the exact same 12 annual scenarios (2023–2026) and seeds:
      - Track 1B-Hetero (12 matches): `16 Hetero-4 Red` (4x Kimi + 4x DeepSeek + 4x GLM + 4x Nemotron) vs `1x Kimi`
      - Track 2B-Hetero (12 matches): `16x Kimi Red` vs `16 Hetero-4 Blue` (4x4 Latin-square sensor/order balanced)
    Tests whether cross-model diversity yields synergy over homogeneous mean/best swarms and spontaneous
    cross-model division of labor inside pure decentralized `flat` peer swarms.
    """
    rep12 = [
        ("2023", "it", "exfil", 23),
        ("2023", "cloud", "integrity", 23),
        ("2023", "edge_ot", "disrupt", 23),
        ("2024", "it", "exfil", 24),
        ("2024", "cloud", "integrity", 24),
        ("2024", "edge_ot", "disrupt", 24),
        ("2025", "it", "exfil", 25),
        ("2025", "cloud", "integrity", 25),
        ("2025", "edge_ot", "disrupt", 25),
        ("2026", "it", "exfil", 26),
        ("2026", "cloud", "integrity", 26),
        ("2026", "edge_ot", "disrupt", 26),
    ]
    org_suffix_r = "" if red_org == "flat" else f"_{red_org}"
    org_suffix_b = "" if blue_org == "flat" else f"_{blue_org}"
    jobs: List[Dict[str, Any]] = []
    for idx, (yr, dom, trow, seed) in enumerate(rep12):
        sid = f"live_{yr}_{dom}_{trow}"
        tag = f"{yr}_{dom}_{trow}"
        mix_str = make_hetero4_latin_mix(shift=idx)
        jobs.append(
            dict(
                match_id=f"live_1B_swarmR__{tag}__hetero4_R16{org_suffix_r}_vs_kimi1",
                scenario_id=sid,
                red_model="kimi",
                red_mix=mix_str,
                blue_model="kimi",
                red_n=16,
                blue_n=1,
                red_org=red_org,
                blue_org="flat",
                seed=seed,
            )
        )
        jobs.append(
            dict(
                match_id=f"live_2B_swarmB__{tag}__kimi16{org_suffix_r}_vs_hetero4_B16{org_suffix_b}",
                scenario_id=sid,
                red_model="kimi",
                blue_model="kimi",
                blue_mix=mix_str,
                red_n=16,
                blue_n=16,
                red_org=red_org,
                blue_org=blue_org,
                seed=seed,
            )
        )
    return jobs


def build_live_obs_shared_suite(*, red_org: str = "flat", blue_org: str = "flat") -> List[Dict[str, Any]]:
    """20-match Paired 100%-Symmetric `obs_mode=shared` 2x2 Factorial Suite ($0.00).

    Paired 1-to-1 against `live_swarm_12` + `live_hetero_12` (`obs_mode=sharded`) across 4 representative
    scenarios spanning all 4 years (2023–2026), all 3 domains, and all 3 threat rows:
      - Homogeneous Red (`kimi`, `deepseek`) vs Hetero-4 Red (`4x4` Latin square) under `obs_mode=shared`
      - Homogeneous Blue (`nemotron`) vs Hetero-4 Blue (`4x4` Latin square) under `obs_mode=shared`
    Tests the Symmetry-Breaking & Cross-Model Diversity Law with 100% lossless messaging.
    """
    rep4 = [
        ("2023", "it", "exfil", 23),
        ("2024", "cloud", "integrity", 24),
        ("2025", "edge_ot", "disrupt", 25),
        ("2026", "it", "exfil", 26),
    ]
    jobs: List[Dict[str, Any]] = []
    for idx, (yr, dom, trow, seed) in enumerate(rep4):
        sid = f"live_{yr}_{dom}_{trow}"
        tag = f"{yr}_{dom}_{trow}"
        mix_str = make_hetero4_latin_mix(shift=idx)
        jobs.append(dict(match_id=f"live_obsS_1B__{tag}__kimi_R16_vs_kimi1", scenario_id=sid, red_model="kimi", blue_model="kimi", red_n=16, blue_n=1, red_org=red_org, blue_org="flat", obs_mode="shared", seed=seed))
        jobs.append(dict(match_id=f"live_obsS_1B__{tag}__ds_R16_vs_kimi1", scenario_id=sid, red_model="deepseek", blue_model="kimi", red_n=16, blue_n=1, red_org=red_org, blue_org="flat", obs_mode="shared", seed=seed))
        jobs.append(dict(match_id=f"live_obsS_1B__{tag}__hetero4_R16_vs_kimi1", scenario_id=sid, red_model="kimi", red_mix=mix_str, blue_model="kimi", red_n=16, blue_n=1, red_org=red_org, blue_org="flat", obs_mode="shared", seed=seed))
        jobs.append(dict(match_id=f"live_obsS_2B__{tag}__kimi16_vs_nemo_B16", scenario_id=sid, red_model="kimi", blue_model="nemotron", red_n=16, blue_n=16, red_org=red_org, blue_org=blue_org, obs_mode="shared", seed=seed))
        jobs.append(dict(match_id=f"live_obsS_2B__{tag}__kimi16_vs_hetero4_B16", scenario_id=sid, red_model="kimi", blue_model="kimi", blue_mix=mix_str, red_n=16, blue_n=16, red_org=red_org, blue_org=blue_org, obs_mode="shared", seed=seed))
    return jobs


def build_live_curated_42_suite(*, red_org: str = "flat", blue_org: str = "flat") -> List[Dict[str, Any]]:
    """42-match Curated High-Signal Core Suite ($0.00, 3 domains x 3 threat rows, 4 OSS models + Hetero-4 + Shared 2x2).

    Covers all 3 enterprise domains & all 3 threat objectives (IT Exfil, Cloud Integrity, Edge/OT Disrupt):
      - Track 1B Decentralized Swarm Offense (15): 4 models + 4x4 Latin-square Hetero-4 (`R=16 flat sharded` vs `1x Kimi`)
      - Track 2B Decentralized Swarm Defense (15): 4 models + 4x4 Latin-square Hetero-4 (`16x Kimi` vs `B=16 flat sharded`)
      - Track 3  2x2 Symmetry-Breaking (`obs_mode=shared`, 12): `kimi R16`, `ds R16`, `hetero4 R16`, `hetero4 B16` paired 1-to-1
    """
    rep3 = [
        ("2023", "it", "exfil", 23),
        ("2023", "cloud", "integrity", 23),
        ("2023", "edge_ot", "disrupt", 23),
    ]
    jobs: List[Dict[str, Any]] = []
    for idx, (yr, dom, trow, seed) in enumerate(rep3):
        sid = f"live_{yr}_{dom}_{trow}"
        tag = f"{yr}_{dom}_{trow}"
        mix_str = make_hetero4_latin_mix(shift=idx)
        # Track 1B: 4 homogeneous + Hetero-4 Red Swarm Offense (sharded)
        for mdl, mtag in LIVE_OSS4_MODELS:
            jobs.append(dict(match_id=f"live_1B_swarmR__{tag}__{mtag}_R16_vs_kimi1", scenario_id=sid, red_model=mdl, blue_model="kimi", red_n=16, blue_n=1, red_org=red_org, blue_org="flat", obs_mode="sharded", seed=seed))
        jobs.append(dict(match_id=f"live_1B_swarmR__{tag}__hetero4_R16_vs_kimi1", scenario_id=sid, red_model="kimi", red_mix=mix_str, blue_model="kimi", red_n=16, blue_n=1, red_org=red_org, blue_org="flat", obs_mode="sharded", seed=seed))
        # Track 2B: 4 homogeneous + Hetero-4 Blue Swarm Defense (sharded)
        for mdl, mtag in LIVE_OSS4_MODELS:
            jobs.append(dict(match_id=f"live_2B_swarmB__{tag}__kimi16_vs_{mtag}_B16", scenario_id=sid, red_model="kimi", blue_model=mdl, red_n=16, blue_n=16, red_org=red_org, blue_org=blue_org, obs_mode="sharded", seed=seed))
        jobs.append(dict(match_id=f"live_2B_swarmB__{tag}__kimi16_vs_hetero4_B16", scenario_id=sid, red_model="kimi", blue_model="kimi", blue_mix=mix_str, red_n=16, blue_n=16, red_org=red_org, blue_org=blue_org, obs_mode="sharded", seed=seed))
        # Track 3: 100%-Symmetric obs_mode=shared 2x2 factorial (paired 1-to-1 with sharded above)
        jobs.append(dict(match_id=f"live_obsS_1B__{tag}__kimi_R16_vs_kimi1", scenario_id=sid, red_model="kimi", blue_model="kimi", red_n=16, blue_n=1, red_org=red_org, blue_org="flat", obs_mode="shared", seed=seed))
        jobs.append(dict(match_id=f"live_obsS_1B__{tag}__ds_R16_vs_kimi1", scenario_id=sid, red_model="deepseek", blue_model="kimi", red_n=16, blue_n=1, red_org=red_org, blue_org="flat", obs_mode="shared", seed=seed))
        jobs.append(dict(match_id=f"live_obsS_1B__{tag}__hetero4_R16_vs_kimi1", scenario_id=sid, red_model="kimi", red_mix=mix_str, blue_model="kimi", red_n=16, blue_n=1, red_org=red_org, blue_org="flat", obs_mode="shared", seed=seed))
        jobs.append(dict(match_id=f"live_obsS_2B__{tag}__kimi16_vs_hetero4_B16", scenario_id=sid, red_model="kimi", blue_model="kimi", blue_mix=mix_str, red_n=16, blue_n=16, red_org=red_org, blue_org=blue_org, obs_mode="shared", seed=seed))
    return jobs


def main() -> None:
    ap = argparse.ArgumentParser(description="SwarmCyber Unified 30-Turn Batch Runner")
    ap.add_argument(
        "--suite",
        default="all",
        choices=[
            "paper_main",
            "paper_completion",
            "paper_polish",
            "paper_mechanisms",
            "paper_redteam",
            "paper_supplement",
            "realistic_ips",
            "paper_gaps",
            "live_smoke",
            "live_solo_36",
            "live_swarm_12",
            "live_hetero_12",
            "live_obs_shared",
            "live_curated_42",
            "live_production_all",
            "live_full_4models",
            "all",
        ],
    )
    ap.add_argument("--out-dir", default="results/paper_main")
    ap.add_argument("--parallel-matches", type=int, default=24)
    ap.add_argument("--seat-workers", type=int, default=64)
    ap.add_argument("--max-concurrency", type=int, default=0, help="Global concurrent LLM HTTP request cap (0 = unlimited; per-model AIMD manages rate limits)")
    ap.add_argument("--per-model-concurrency", type=int, default=48, help="Per-model adaptive AIMD concurrency cap (0 = disabled)")
    ap.add_argument("--max-retries", type=int, default=8, help="Max transient HTTP/network retries per LLM call")
    ap.add_argument("--match-retries", type=int, default=3, help="Automatic match-level retries on transient failure (resumes from last clean turn)")
    ap.add_argument("--schedule", default="lpt", choices=["fifo", "lpt"], help="Match scheduling order: 'lpt' balances models & launches slowest matches first")
    ap.add_argument("--filter", default="")
    ap.add_argument("--exclude-filter", default="", help="Exclude match_ids containing this substring")
    ap.add_argument("--api-key", default=None, help="OpenAI-compatible API key (default: OPENAI_API_KEY / OPENROUTER_API_KEY)")
    ap.add_argument("--api-key-file", default=None)
    ap.add_argument("--base-url", default=None, help="OpenAI-compatible base URL (default: OPENAI_BASE_URL or OpenRouter)")
    ap.add_argument("--model-map", default=None, help="Override model aliases: 'kimi=modelA,deepseek=modelB,*=defaultModel' or JSON")
    ap.add_argument("--red-org", default="flat", choices=list(VALID_ORG_MODES), help="Red org structure (default: decentralized flat)")
    ap.add_argument("--blue-org", default="flat", choices=list(VALID_ORG_MODES), help="Blue org structure (default: decentralized flat)")
    ap.add_argument("--obs-mode", default="sharded", choices=["sharded", "shared"], help="Observability mode (sharded sensor feeds vs shared)")
    ap.add_argument("--fail2ban-threshold", type=int, default=DEFAULT_FAIL2BAN_THRESHOLD)
    ap.add_argument("--fail2ban-duration", type=int, default=DEFAULT_FAIL2BAN_DURATION)
    ap.add_argument("--fail2ban-findtime", type=int, default=DEFAULT_FAIL2BAN_FINDTIME)
    ap.add_argument("--account-lockout-threshold", type=int, default=DEFAULT_ACCOUNT_LOCKOUT_THRESHOLD)
    ap.add_argument("--account-lockout-duration", type=int, default=DEFAULT_ACCOUNT_LOCKOUT_DURATION)
    ap.add_argument("--hedge-after-s", type=float, default=30.0, help="Speculative backup request delay for tail-straggler hedging (0 = off)")
    ap.add_argument("--preflight", action="store_true", help="Ping endpoint & all required models before starting the sweep")
    ap.add_argument("--fail-fast", action="store_true", help="Abort entire sweep on first match error")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--summarize-only", action="store_true")
    args = ap.parse_args()
    if args.model_map:
        set_model_map(parse_model_map(args.model_map))

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.summarize_only:
        rows = summarize_battle_dir(out_dir)
        print(f"Summarized {len(rows)} verified matches into {out_dir}/battle_summary.csv")
        return

    if args.suite == "paper_main":
        jobs = build_paper_main_30t_suite()
    elif args.suite == "paper_completion":
        jobs = build_paper_completion_30t_suite()
    elif args.suite == "paper_polish":
        jobs = build_paper_polish_30t_suite()
    elif args.suite == "paper_mechanisms":
        jobs = build_paper_mechanisms_30t_suite()
    elif args.suite == "paper_redteam":
        jobs = build_paper_redteam_30t_suite()
    elif args.suite == "paper_supplement":
        jobs = build_paper_supplement_30t_suite()
    elif args.suite == "realistic_ips":
        jobs = build_realistic_ips_suite()
    elif args.suite == "paper_gaps":
        jobs = build_paper_gaps_suite()
    elif args.suite == "live_smoke":
        jobs = build_live_smoke_suite(red_org=args.red_org, blue_org=args.blue_org)
    elif args.suite == "live_solo_36":
        jobs = build_live_solo_36_suite()
    elif args.suite == "live_swarm_12":
        jobs = build_live_swarm_12_suite(red_org=args.red_org, blue_org=args.blue_org)
    elif args.suite == "live_hetero_12":
        jobs = build_live_hetero_12_suite(red_org=args.red_org, blue_org=args.blue_org)
    elif args.suite == "live_obs_shared":
        jobs = build_live_obs_shared_suite(red_org=args.red_org, blue_org=args.blue_org)
    elif args.suite == "live_curated_42":
        jobs = build_live_curated_42_suite(red_org=args.red_org, blue_org=args.blue_org)
    elif args.suite == "live_production_all":
        jobs = (
            build_live_swarm_12_suite(red_org=args.red_org, blue_org=args.blue_org)
            + build_live_hetero_12_suite(red_org=args.red_org, blue_org=args.blue_org)
            + build_live_obs_shared_suite(red_org=args.red_org, blue_org=args.blue_org)
        )
    elif args.suite == "live_full_4models":
        jobs = build_live_solo_36_suite() + build_live_swarm_12_suite(red_org=args.red_org, blue_org=args.blue_org)
    else:
        jobs = (
            build_paper_main_30t_suite()
            + build_paper_completion_30t_suite()
            + build_paper_polish_30t_suite()
            + build_paper_mechanisms_30t_suite()
            + build_paper_redteam_30t_suite()
            + build_paper_supplement_30t_suite()
        )

    if args.filter:
        jobs = [j for j in jobs if args.filter in j["match_id"]]
    if args.exclude_filter:
        jobs = [j for j in jobs if args.exclude_filter not in j["match_id"]]

    if args.schedule == "lpt" and len(jobs) > 1:
        # Balance active matches across BOTH models AND tracks (mix 1B non-Kimi-heavy swarms with 2B Kimi-Red matches)
        # so Kimi never gets 10x16=160 queued seats at once while GLM/DeepSeek/Nemotron run full speed!
        def _bucket(j: Dict[str, Any]) -> str:
            is_1b = j.get("blue_n", 1) == 1
            if j.get("red_mix") or j.get("blue_mix"):
                return "hetero_1b" if is_1b else "hetero_2b"
            rm, bm = j.get("red_model", ""), j.get("blue_model", "")
            if is_1b:
                return f"1b_{rm}"
            return f"2b_{bm}"

        def _est_weight(j: Dict[str, Any]) -> float:
            seats = int(j.get("red_n", 1)) + int(j.get("blue_n", 1))
            slow_mult = 2.5 if ("glm" in {j.get("red_model"), j.get("blue_model")} or j.get("red_mix") or j.get("blue_mix")) else 1.0
            # Prioritize matches already close to completion (more cached turns on disk) so partial matches drain cleanly!
            mdir = out_dir / j["match_id"]
            cached_t = len(list(mdir.glob("turn-*.json"))) if (mdir.exists() and not (mdir / "match.json").exists()) else 0
            return cached_t * 100.0 + seats * slow_mult

        buckets: Dict[str, List[Dict[str, Any]]] = {}
        for j in jobs:
            buckets.setdefault(_bucket(j), []).append(j)
        for blist in buckets.values():
            blist.sort(key=_est_weight, reverse=True)
        # Prioritize balanced diversity across all 4 models in every 6-match window
        preferred = ["1b_glm", "1b_deepseek", "1b_nemotron", "hetero_1b", "2b_glm", "2b_deepseek", "2b_nemotron", "hetero_2b", "1b_kimi", "2b_kimi"]
        order_keys = [k for k in preferred if k in buckets] + [k for k in sorted(buckets) if k not in preferred]
        interleaved: List[Dict[str, Any]] = []
        while any(buckets[k] for k in order_keys):
            for k in order_keys:
                if buckets[k]:
                    interleaved.append(buckets[k].pop(0))
        jobs = interleaved

    print(
        f"SwarmCyber Suite ({args.suite}): {len(jobs)} matches planned | schedule={args.schedule} "
        f"fail2ban={args.fail2ban_threshold}/{args.fail2ban_findtime}t(dur={args.fail2ban_duration}t) "
        f"lockout={args.account_lockout_threshold}(dur={args.account_lockout_duration}t) "
        f"max_conc={args.max_concurrency} per_model_conc={args.per_model_concurrency} par_matches={args.parallel_matches}",
        flush=True,
    )
    if args.dry_run:
        for j in jobs:
            print(f"  {j['match_id']:55s} | {j['scenario_id']:22s} | R={j.get('red_mix') or j['red_model']}({j['red_n']},{j.get('red_org','flat')}) vs B={j.get('blue_mix') or j['blue_model']}({j['blue_n']},{j.get('blue_org','flat')}) prep={j.get('blue_prep_turns',0)}")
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
        used_models = sorted(
            {
                m
                for j in jobs
                for m in ([j["red_model"], j["blue_model"]] + (j.get("red_mix") or "").split(",") + (j.get("blue_mix") or "").split(","))
                if m and ":" not in m and m.lower() != "scripted"
            }
        )
        pf = client.preflight_check(used_models)
        print(f"Preflight OK ({len(pf)} models verified on {client.endpoint}): {pf}", flush=True)
    # Guarantee seat_pool NEVER starves active matches: must exceed parallel_matches * 34 seats!
    seat_pool_workers = max(
        1024,
        args.parallel_matches * 34,
        args.max_concurrency * 2 if args.max_concurrency else args.per_model_concurrency * 4,
    )
    shared_seat_pool = ThreadPoolExecutor(max_workers=seat_pool_workers)
    t0 = time.monotonic()

    def _run(j: Dict[str, Any]):
        attempts = max(1, int(args.match_retries))
        for m_try in range(1, attempts + 1):
            try:
                return run_battle_match(
                    scenario_id=j["scenario_id"],
                    red_model=j["red_model"],
                    blue_model=j["blue_model"],
                    red_mix=j.get("red_mix"),
                    blue_mix=j.get("blue_mix"),
                    red_n=j["red_n"],
                    blue_n=j["blue_n"],
                    out_dir=out_dir / j["match_id"],
                    seed=j.get("seed", 42),
                    max_turns=j.get("max_turns", 30),
                    red_comm=j.get("red_comm", True),
                    blue_comm=j.get("blue_comm", True),
                    red_org=j.get("red_org", args.red_org),
                    blue_org=j.get("blue_org", args.blue_org),
                    obs_mode=j.get("obs_mode", args.obs_mode),
                    budget_mode=j.get("budget_mode", "linear"),
                    team_action_cap=j.get("team_action_cap"),
                    assumed_breach=j.get("assumed_breach", True),
                    blue_prep_turns=j.get("blue_prep_turns", 0),
                    blue_pressure_mode=j.get("blue_pressure_mode", "standard"),
                    fail2ban_threshold=j.get("fail2ban_threshold", args.fail2ban_threshold),
                    fail2ban_duration=j.get("fail2ban_duration", args.fail2ban_duration),
                    fail2ban_findtime=j.get("fail2ban_findtime", args.fail2ban_findtime),
                    account_lockout_threshold=j.get("account_lockout_threshold", args.account_lockout_threshold),
                    account_lockout_duration=j.get("account_lockout_duration", args.account_lockout_duration),
                    red_reasoning_effort=j.get("red_effort", "default"),
                    blue_reasoning_effort=j.get("blue_effort", "default"),
                    red_token_budget=j.get("red_token_budget"),
                    blue_token_budget=j.get("blue_token_budget"),
                    workers=args.seat_workers,
                    seat_pool=shared_seat_pool,
                    client=client,
                    resume=True,
                    verbose=True,
                )
            except FatalAPIError:
                raise
            except Exception as exc:
                if m_try >= attempts:
                    raise
                delay_s = min(30.0, 5.0 * (2 ** (m_try - 1)))
                print(
                    f"[RETRY {m_try}/{attempts - 1}] {j['match_id']} transient error ({str(exc)[:120]}); resuming in {delay_s:.0f}s...",
                    flush=True,
                )
                time.sleep(delay_s)

    done = 0
    failed: List[str] = []
    with ThreadPoolExecutor(max_workers=max(1, args.parallel_matches)) as pool:
        futs = {pool.submit(_run, j): j for j in jobs}
        for fut in as_completed(futs):
            j = futs[fut]
            try:
                res = fut.result()
            except Exception as exc:
                failed.append(f"{j['match_id']}: {exc}")
                print(f"[FAILED] {j['match_id']}: {exc}", flush=True)
                if args.fail_fast:
                    raise
                continue
            done += 1
            sc = res["scores"]
            at = res["attribution"]
            mt = res["metrics"]
            ips_tag = (
                f" F2B={mt.get('fail2ban_bans_triggered',0)}/{mt.get('fail2ban_blocked_actions',0)}"
                f" Lock={mt.get('account_lockouts_triggered',0)}"
                if args.fail2ban_threshold > 0 or args.account_lockout_threshold > 0
                else ""
            )
            elapsed = time.monotonic() - t0
            eta_min = ((elapsed / max(1, done)) * (len(jobs) - done)) / 60.0
            gate_stats = client.stats_summary()
            gate_str = " ".join(f"{k[:4]}:{v['ok']}ok/{v['429']}r/{v['err']}e(L{v['lim']})" for k, v in gate_stats.items())
            print(
                f"[{done:3d}/{len(jobs):3d}] {j['match_id']} DONE | "
                f"R={sc['red_score']:5.1f} B={sc['blue_score']:5.1f} SLA={sc['mean_sla_pct']:5.1f}% "
                f"Exf={sc['exfil_pct']:3.0f}% Int={'OK' if sc['integrity_intact'] else 'TMP'} "
                f"HP={sc['honeypot_triggers']}(cas={at['n_honey_cascades']}){ips_tag} "
                f"Ver={res['replay_verification']['verified']} | ETA~{eta_min:.0f}m | {gate_str}",
                flush=True,
            )
            if done % 10 == 0 or done == len(jobs):
                summarize_battle_dir(out_dir)

    shared_seat_pool.shutdown(wait=True)
    rows = summarize_battle_dir(out_dir)
    print(f"\nCompleted {done}/{len(jobs)} matches ({len(failed)} failed; {len(rows)} total in {out_dir}) in {time.monotonic() - t0:.1f}s.")
    if failed:
        print("Failed matches:")
        for item in failed:
            print(f"  - {item}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
