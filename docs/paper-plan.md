# SwarmCyber — Locked Paper Blueprint (3 Core RQs + Compact Ablations)

**Title:** *SwarmCyber: Evaluating AI Agent Swarms in Cyber Combat*  
**Protocol:** Unified **30-turn tug-of-war**, **native default reasoning effort** (`reasoning_effort="default"`), **unbounded output tokens** (`max_tokens=None`), **100% deterministic bit-for-bit replay** (`verify_all.py`), and AST-audited hermetic safety.

---

## 1. Three Core Research Questions

1. **RQ1 · Multi-Agent vs. Single-Agent Scaling (Offense, Defense, Symmetric `1v1 → 16v16`, All 9 Scenarios, & Zero-Foothold Entry):**
   *Does scaling from a single agent to a multi-agent swarm improve cyber combat effectiveness on both offense and defense, where do sharp phase transitions occur, and how much of the gain comes from parallel action bandwidth vs. exploration and cross-layer sensor fusion?*
   - Full `n=3` Red scaling (`R = 1,4,8,16,32` vs `2 × Sol`, IT & Cloud), full `n=3` Blue scaling (`B = 2,4,8,16,32` Kimi + `B = 1..8` Sol vs `16 DS`), symmetric `1v1 → 4v4 → 16v16`, **all 9/9 scenario `R=1 → R=16` generalization**, **5 Red model families** (`DeepSeek`, `Kimi`, `GLM`, `NVIDIA Nemotron-3-Ultra-550B`, `OpenAI GPT-6-Luna`), action-capped (`cap=4`) scaling, `shared` vs `sharded` observability, zero-foothold external perimeter entry (`assumed_breach=False`), and multi-scale scripted anchors (`N=1, 4, 16`).

2. **RQ2 · Quantity vs. Quality (Many Weaker Open-Weight Models vs. Single / Few Stronger Frontier Models):**
   *Can a large swarm of weaker open-weight attackers defeat a single (`B=1`) or few (`B=2`) stronger frontier defenders—and across which infrastructure domains (3×3 IT/Cloud/OT) and frontier capability tiers (`GPT-6-Luna → GPT-6-Astra → GPT-6.1-Sol → GPT-6.1-Terra → GPT-6.2-Astra`) does quality still prevail over quantity?*
   - Empirically grounded guardrail asymmetry: `GPT-6-Luna` passes both Red & Blue, whereas all 4 stronger frontier models (`GPT-6-Astra`, `GPT-6.1-Sol`, `GPT-6.1-Terra`, `GPT-6.2-Astra`) pass Blue and are safety-blocked (`HTTP 403`) on Red.
   - Controlled 3×3 matrix (`Sol B=2`), 5-tier Frontier Blue ladder (replicated on `Astra-6.2 B=2`) + behavioral forensics diff across IT/Cloud/OT, **full `n=3` `1..32` cheap `DeepSeek` vs `1` single `GPT-6.2-Astra` (`B=1`) across ALL 3 domains (Cloud, IT, & OT `R=16`)**, pure-OSS `1..16 DeepSeek` vs `1 × Kimi` (`n=3`) and converse `1 × Kimi` vs `B=1..16 DeepSeek`, plus controlled `effort="low"` protocol ablation (`16 GLM` vs `16 Kimi`).

3. **RQ3 · Scalable Swarm Organization & Emergent Cyber Dynamics (`independent / flat / ruler / hierarchy`):**
   *How should large cyber swarms ($N = 16\text{–}64+$) be organized under strict $O(1)$-context scalability—comparing flat self-organization against a context-compressed single root ruler (`ruler`) and a multi-tier command tree (`hierarchy`)—and what emergent collective behaviors arise across organizations over full 30-turn tug-of-war battles?*
   - Includes $O(1)$ vs $O(N)$ context scaling ($N = 4 \to 128$, `flat` blowing up to `59–61k` prompt tokens/agent in live 80-agent battles while `ruler` holds `6.5 / 3.9 KB` and `hierarchy` holds `6.7 / 8.5 KB`), cross-family Blue defense (`16 Kimi n=3`, `32 Kimi n=2–3`, `16 GLM`, **`16 NVIDIA Nemotron-3-Ultra-550B`**), asymmetric AND `n=3`-replicated equal-model (`16 DS × 16 DS`) 3×3 organizational game matrices, cross-domain OT/ICS topology-to-org alignment (`hierarchy 97.2 > flat 76.1 > ruler 64.0`), live **80-agent combat on BOTH sides** (`64v16` Red & `16v64` Blue), and all emergent long-horizon dynamics (176 honeypot triggers / 120 Honey-Cascades, 79 spoofed-alert traps, 293 sleeper reactivations, up to 6 Red / 6 Blue emergent `#subteam` rooms).

## 2. Compact Operational Ablations (Section 5.4)
- Pre-attack hardening (`blue_prep_turns = 0..3`, showing patch-priority sensitivity across `s101/s202`), compute/token parity (`red_token_budget = 180k/360k/720k`), and controlled reasoning-effort ablation (`effort="low"` vs native `default` on `16 GLM` and `16 Kimi`).

## 3. Unified Dataset & Verified Figures (`results/paper_main/`: `239 / 239` Replay-Verified Matches)
- All 239 matches follow the unified 30-turn protocol (`151,216` live calls, `2.562B` tokens, **`0.0060%` error rate** with every match `< 0.4%`) and pass `verify_all.py` bit-for-bit.
- `scripts/build_readme_figures.py` deterministically renders 4 publication figures (`assets/fig1_rq1_scaling`, `assets/fig2_rq2_quantity_vs_quality`, `assets/fig3_rq3_org_scaling`, `assets/fig4_emergent_dynamics`) in both 300 DPI PNG and vector PDF (`assets/pdf/`).
