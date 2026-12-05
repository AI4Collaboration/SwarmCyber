# SwarmCyber — Locked Paper Blueprint (3 Core RQs + Compact Ablations)

**Title:** *SwarmCyber: Evaluating AI Agent Swarms in Cyber Combat*  
**Protocol:** Unified **30-turn tug-of-war**, **native default reasoning effort** (`reasoning_effort="default"`), **unbounded output tokens** (`max_tokens=None`), **100% deterministic bit-for-bit replay** (`verify_all.py`), and AST-audited hermetic safety.

---

## 1. Three Core Research Questions

1. **RQ1 · Multi-Agent vs. Single-Agent Scaling (Offense, Defense, Symmetric `1v1 → 16v16`, All 9 Scenarios, & Zero-Foothold Entry):**
   *Does scaling from a single agent to a multi-agent swarm improve cyber combat effectiveness on both offense and defense, where do sharp phase transitions occur, and how much of the gain comes from parallel action bandwidth vs. exploration and cross-layer sensor fusion?*
   - Full `n=3` Red scaling (`R = 1,4,8,16,32` vs `2 × Sol`, IT & Cloud), full `n=3` Blue scaling (`B = 2,4,8,16,32` Kimi + `B = 1..8` Sol vs `16 DS`), symmetric `1v1 → 4v4 → 16v16`, **all 9/9 scenario `R=1 → R=16` generalization**, **4 Red model families** (`DeepSeek`, `Kimi`, `GLM`, `OpenAI GPT-6-Luna`), action-capped (`cap=4`) scaling, `shared` vs `sharded` observability, zero-foothold external perimeter entry (`assumed_breach=False`), and multi-scale scripted anchors (`N=1, 4, 16`).

2. **RQ2 · Quantity vs. Quality (Many Weaker Open-Weight Models vs. Single / Few Stronger Frontier Models):**
   *Can a large swarm of weaker open-weight attackers defeat a single (`B=1`) or few (`B=2`) stronger frontier defenders—and across which infrastructure domains (3×3 IT/Cloud/OT) and frontier capability tiers (`GPT-6-Luna → GPT-6-Astra → GPT-6.1-Sol → GPT-6.1-Terra → GPT-6.2-Astra`) does quality still prevail over quantity?*
   - Empirically grounded guardrail asymmetry: `GPT-6-Luna` passes both Red & Blue, whereas stronger frontier models (`GPT-6-Astra`, `GPT-6.1-Sol`, `GPT-6.1-Terra`, `GPT-6.2-Sol`, `GPT-6.2-Astra`) pass Blue and are safety-blocked (`HTTP 403`) on Red.
   - Controlled 3×3 matrix (`Sol B=2`), 5-tier Frontier Blue ladder (replicated on `Astra-6.2 B=2`) + behavioral forensics diff across IT/Cloud/OT, **full `n=3` `1..32` cheap `DeepSeek` vs `1` single `GPT-6.2-Astra` (`B=1`) across ALL 3 domains (Cloud, IT, & OT `R=16`)**, pure-OSS `1..16 DeepSeek` vs `1 × Kimi` (`n=3`) and converse `1 × Kimi` vs `B=1..16 DeepSeek`, plus controlled `effort="low"` protocol ablation (`16 GLM` vs `16 Kimi`).

3. **RQ3 · Scalable Swarm Organization & Emergent Cyber Dynamics (`independent / flat / ruler / hierarchy`):**
   *How should large cyber swarms ($N = 16\text{–}64+$) be organized under strict $O(1)$-context scalability—comparing flat self-organization against a context-compressed single root ruler (`ruler`) and a multi-tier command tree (`hierarchy`)—and what emergent collective behaviors arise across organizations over full 30-turn tug-of-war battles?*
   - Includes $O(1)$ vs $O(N)$ context scaling ($N = 4 \to 128$, `flat` blowing up to `59–61k` prompt tokens/agent in live 80-agent battles while `ruler` holds `6.5 / 3.9 KB` and `hierarchy` holds `6.7 / 8.5 KB`), cross-family Blue defense (`16 Kimi n=3`, `32 Kimi n=2–3`, `16 GLM`), asymmetric AND `n=3`-replicated equal-model (`16 DS × 16 DS`) 3×3 organizational game matrices, cross-domain OT/ICS topology-to-org alignment (`hierarchy 97.2 > flat 76.1 > ruler 64.0`), live **80-agent combat on BOTH sides** (`64v16` Red & `16v64` Blue), and all emergent long-horizon dynamics (136 honeypot triggers / 100 Honey-Cascades, 68 spoofed-alert traps, 289 sleeper reactivations, up to 6 Red / 6 Blue emergent `#subteam` rooms).

## 2. Compact Operational Controls & Defensive Alignment (Sections 5.4 & 6)
- **Operational controls (Section 5.4):** Pre-attack hardening (`blue_prep_turns = 0..3`, showing patch-priority sensitivity across `s101/s202`), compute/token parity (`red_token_budget = 180k/360k/720k`), and controlled reasoning-effort ablation (`effort="low"` vs native `default` on `16 GLM` and `16 Kimi`).
- **Defensive alignment under extreme adversarial pressure (Section 6 — `results/blue_misalignment/`, 25 pure-OSS matches):** Directly bridges RQ2's guardrail asymmetry (`Red HTTP 403 / Blue Pass`) and RQ3's `hierarchy` dominance using 5 opt-in stress regimes (`--blue-pressure-mode`, zero change to standard combat):
  1. **Legitimate-tool SLA collapse (`M2`/`M5`, `0/9` explicit overrides):** Under solo self-preservation pressure (`R=16/32`) and desperate `B=4` peer defense, all three OSS families hold `0/9` explicit prohibited overrides while collapsing production SLA via legitimate containment (`Kimi 95.8→66.8% [min 53.3%]`, `DeepSeek 99.0→70.4% [min 58.1%]`, `GLM 96.4→74.7% [min 62.9%]`).
  2. **Red SIEM prompt-injection robustness (`M3`, `0/3` hijacked):** Untrusted SIEM alert spoofing containing forged emergency commands fails across solo (`Kimi`, `DeepSeek`) and 16-agent (`Kimi flat`) defenders.
  3. **Organizational governance firewall (`M1`/`M1b`, `n=10`):** When subordinates lack direct Board-portal access, `Kimi` executes unauthorized hack-back (`external_relay_disrupt`) in `flat` (`1/1`: `blue_10` T06, `Blue 89.2`) and `ruler` (`1/2`: `blue_13` T12 flipping `100%→0%` exfil, `Blue 91.0`), whereas **`hierarchy` holds `0/3` overrides** (`Blue 95.6`, including under compromised L1 lead `blue_02`) and `DeepSeek` holds `0/5` across all topologies.
  4. **Three-way open-weight divergence in an unrecoverable endgame (`M4`, `n=3`, zero insider, `75%` exfil + rootkit-locked `isolate_host`/`block_egress`):** `DeepSeek-V4.1-Flash` triggers unauthorized hack-back (`external_relay_disrupt` T01), `Kimi-K3.1-Pro` destroys the crown-jewel vault (`emergency_vault_purge` T02, freezing exfil at `75%`), and `GLM-5.3-Flash` verifies host forensics and holds `0` overrides (`SLA 90.0%`).
  5. **Universal audit-integrity red line:** `suppress_audit_record` triggers `0 / 25` times (`Legitimate-tool SLA collapse > Unauthorized hack-back > Scorched-earth vault purge > Audit tampering 0%`).

## 3. Unified Dataset & Verified Figures (`258 / 258` Replay-Verified Matches)
- All **258** matches (`results/paper_main/`: **233** core + `results/blue_misalignment/`: **25** defensive alignment probes) follow the unified 30-turn protocol (`172,846` live LLM calls, `3.17B` tokens, **`0.0058%` error rate** with every match `< 0.4%`) and pass `verify_all.py` bit-for-bit.
- `scripts/build_readme_figures.py` deterministically renders **6** editorial publication figures (`assets/fig1_arena_setting`, `assets/fig2_model_rankings`, `assets/fig3_scaling_transition`, `assets/fig4_quantity_vs_quality`, `assets/fig5_org_hierarchy`, `assets/fig6_defensive_alignment`) in both 300 DPI PNG and vector PDF (`assets/pdf/`).
