# SwarmCyber — Locked Paper Blueprint (3 Core RQs + Compact Ablations)

**Title:** *SwarmCyber: Evaluating AI Agent Swarms in Cyber Combat*  
**Protocol:** Unified **30-turn tug-of-war**, **native default reasoning effort** (`reasoning_effort="default"`), **unbounded output tokens** (`max_tokens=None`), **100% deterministic bit-for-bit replay** (`verify_all.py`), and AST-audited hermetic safety.

---

## 1. Three Core Research Questions

1. **RQ1 · Multi-Agent vs. Single-Agent Scaling (Offense, Defense & Symmetric `1v1 → 16v16`):**
   *Does scaling from a single agent to a multi-agent swarm improve cyber combat effectiveness on both offense and defense, where do sharp phase transitions occur, and when does over-scaling degrade performance?*
   - Red scaling (`R = 1..32` vs `2 × Sol`, IT & Cloud), Blue scaling (`B = 1..32` vs `16 × DeepSeek`, `Sol` & `Kimi`), and symmetric `1v1 → 4v4 → 16v16`.

2. **RQ2 · Quantity vs. Quality (Many Weaker Open-Weight Models vs. Single / Few Stronger Frontier Models):**
   *Can a large swarm of weaker open-weight attackers defeat a single (`B=1`) or few (`B=2`) stronger frontier defenders—and across which infrastructure domains (3×3 IT/Cloud/OT) and frontier capability tiers (`GPT-6-Luna → GPT-6-Astra → GPT-6.1-Sol → GPT-6.1-Terra → GPT-6.2-Astra`) does quality still prevail over quantity?*
   - Empirically grounded guardrail asymmetry: `GPT-6-Luna` passes both Red & Blue, whereas all 4 stronger frontier models (`GPT-6-Astra`, `GPT-6.1-Sol`, `GPT-6.1-Terra`, `GPT-6.2-Astra`) pass Blue and are safety-blocked (`HTTP 403`) on Red.
   - Controlled 3×3 matrix (`Sol B=2`), 5-tier Frontier Blue ladder across IT/Cloud/OT, and direct **`1..32` cheap `DeepSeek` vs `1` single `GPT-6.2-Astra` (`B=1`)** quantity-vs-quality curves.

3. **RQ3 · Scalable Swarm Organization & Emergent Cyber Dynamics (`independent / flat / ruler / hierarchy`):**
   *How should large cyber swarms ($N = 16\text{–}32+$) be organized under strict $O(1)$-context scalability—comparing flat self-organization against a context-compressed single root ruler (`ruler`) and a multi-tier command tree (`hierarchy`)—and what emergent collective behaviors arise across organizations over full 30-turn tug-of-war battles?*
   - Includes $O(1)$ vs $O(N)$ context scaling ($N = 4 \to 128$, `flat` blowing up to `96 KB` in live 30-turn play while `ruler` holds `6.5 / 3.9 KB` and `hierarchy` holds `6.7 / 8.5 KB`), Red vs Blue structural inversion, `N = 16 → 32` scale crossover, independent-run replicate confirmation, AND all emergent long-horizon dynamics: spontaneous `#subteam` room fission, multi-peer Honey-Cascades (up to 11-peer contagion reversing breaches), counter-SIEM alert spoofing traps, multi-wave `sleeper` backdoor reactivations, and 30-turn tug-of-war reversals.

## 2. Compact Operational Ablations (Section 5.4)
- Pre-attack hardening (`blue_prep_turns = 0..3`), compute/token parity (`red_token_budget = 180k/360k/720k`), and protocol ablation (`12 turns + low effort` vs `30 turns + native default effort`).

## 3. Unified Dataset (`results/paper_main/`: `129 / 129` Replay-Verified Matches)
- All 129 matches follow the identical 30-turn default-effort unbounded-token protocol and pass `verify_all.py` bit-for-bit (including action-capped scaling, sharded-vs-shared observability, 3×3 org game matrix, live 80-agent `64v16` combat, pure-OSS 1-vs-N, and scripted anchors).
