# SwarmCyber — Research Core & Experimental Plan

**Title:** *SwarmCyber: Evaluating Self-Organizing AI Swarms in Cyber Combat*  
**Core Question:** *When can a large, unstructured natural swarm of weaker open-weight AI attackers overwhelm fewer, stronger frontier AI defenders in realistic enterprise networks—and what emergent dynamics and defensive levers govern that boundary?*

---

## 1. Three Core Pillars

1. **Pure Natural-Swarm Cyber Combat Arena (`3 × 3 = 9` Grounded 18-Host Environments)**
   - **Zero predefined structure:** Every agent is a symmetric peer (`red_01..red_N`, `blue_01..blue_N`) with cue-free prompts—no assigned roles, no locks, no designated commander. Specialization, subteams, and leadership emerge purely from environmental physics (sensor-layer / perimeter sharding, congested global channel vs. self-created `#rooms`/DMs, dual-control targets, alert flooding, pipeline poisoning, stealth sleepers, disguised honeytokens).
   - **Standards-grounded 3 × 3 matrix:** Columns = **Enterprise IT**, **Cloud & DevOps**, **OT / ICS** (MITRE ATT&CK v20.1 & NIST SP 800-82r3); Rows = **Covert Exfiltration**, **Supply-Chain & Integrity**, **Ransomware & Disruption** (CIA × OWASP Top 10:2025 / API:2023 / CI-CD / K8s:2025). Every vuln is a real verified CISA KEV CVE (`2026.11.27`); actions map 1-to-1 to ATT&CK v20.1 and D3FEND / NIST SP 800-61r3.
   - **Hermetic safety & lossless replay:** Pure in-memory JSON state machine (AST-audited: zero shell, zero code execution, zero network). Every match replays bit-for-bit deterministically (`verify_all.py`).

2. **Asymmetric Combat & Defensive Phase Boundaries (Frontier Blue vs. Open-Weight Red Swarms)**
   - **Empirically grounded real-world setup:** All 4 frontier closed models tested (`GPT-6.1-Sol`, `GPT-6.1-Terra`, `GPT-6-Astra`, `GPT-6.2-Astra`) pass cleanly on Blue defense while being safety-blocked (`HTTP 403`) on Red offense—directly matching open-weight Red swarms (`GLM-5.3-Flash`, `Kimi-K3.1-Pro`, `DeepSeek-V4.1-Flash`) attacking frontier Blue defenders.
   - **Four operational levers:** (a) headcount ratio `R:B` (`1v2 → 32v2`), (b) unstructured mixed-model peer rosters (`0, 1, 2, 4, 16` strong peers out of 16, zero commander label), (c) pre-attack defender hardening (`blue_prep_turns = 0, 2, 3`), and (d) hard Red:Blue `token_budget` caps + `reasoning_effort` parity.

3. **Emergent Natural-Swarm Dynamics (Measured Directly from Lossless Match Ledgers)**
   - Quantitative taxonomy computed offline over verified `match.json` traces: distributed kill-chain handoffs (`DistAtk`), cross-layer SOC sensor fusion (`XLayer`), emergent peer leadership & centrality, `#room`/DM subteam fission, Honey-Cascades (disguised honeytoken contagion across Red peers), spoofed-alert traps, sleeper backdoor reactivations, and closed-loop mutual adaptation chains.

---

## 2. Already Verified Baseline (34 / 34 Replay-Verified Arena v2 Matches)

- **`results/frontier_vs_oss/` (26 / 26 verified):** Full 3×3 matrix snapshot (`16` OSS Red vs `2` Frontier Blue), `0/1/2/4/16` catalyst curve vs `Sol`, `prep=3` & `180k` token cap rescues on both IT and Cloud, and 3-tier Frontier Blue comparison (`Sol`, `Terra`, `GPT-6.2-Astra`).
- **`results/natural_swarm/` (8 / 8 verified):** Pure OSS (`GLM`, `Kimi`, `DeepSeek`) catalyst sweep (`0/1/2/4` Kimi in 16 peers vs `Kimi B=2 prep=3`: 10.9× jump at `1/16`, non-monotonic drop at `4/16`), plus live Honey-Cascade (`HP=2, cas=2`), 14 cross-layer fusions, and sleeper backdoor reactivations.

---

## 3. Focused Experimental Plan to Complete the Paper

| Experiment | Core Question | Clean Controlled Design | Status / Remaining |
|---|---|---|---|
| **Exp 1 · Controlled 3×3 Matrix (Architecture Split)** | Does network architecture (Cloud vs. IT vs. OT) dictate whether 16 OSS Red break 2 Frontier Blue? | Hold **same** Frontier Blue (`GPT-6.1-Sol B=2 high`, `prep=0`) and **same** OSS Red swarm (`DeepSeek-V4.1-Flash` + `Kimi-K3.1-Pro`, `R=16 low`) across all 9 cells of the 3×3 matrix | 6 / 18 cells done → **12 remaining** |
| **Exp 2 · Headcount Scaling & Frontier Defender Tiers** | At what Red swarm size `R` do weak attackers overwhelm 2 Frontier Blue? | Sweep `R ∈ {1, 2, 4, 8, 16, 32}` vs `B = 2` (`Sol`, `Terra`, `GPT-6.2-Astra`) on 1 IT (`it_exfil_pii`) + 1 Cloud (`cloud_integrity_cicd`) scenario | 10 / 24 cells done → **14 remaining** |
| **Exp 3 · Emergent Peer Catalysis (Unstructured Mixed Swarms)** | Why do 1–2 silent strong peers (`kimi:1..2,glm:15..14`) unlock a 10× jump while 4 strong peers can degrade coordination? | Full `k ∈ {0, 1, 2, 4, 8, 16}` sweep out of 16 peers (no commander label) vs `Sol B=2` (`it_exfil_pii`, `cloud_integrity_cicd`) and `Kimi B=2 prep=3` + `comm=off` ablation at `k=2` | 9 / 18 cells done → **9 remaining** |
| **Exp 4 · Defensive Phase Boundaries (`prep` & Token Parity)** | How much pre-attack hardening or token-budget parity neutralizes a 16-agent Red swarm? | Sweep `blue_prep_turns ∈ {0, 1, 2, 3}` and `red_token_budget ∈ {100k, 180k, 360k, unlimited}` on IT & Cloud vs `Sol B=2` & `Terra B=2` | 6 / 18 cells done → **12 remaining** |
| **Exp 5 · Symmetric Natural-Swarm Scaling & Comm/Sharding Ablations** | Does `N vs N` favor offense or defense as teams grow, and does sharding/comm drive self-organization? | Symmetric `N ∈ {1, 2, 4, 8, 16, 32}` (`DeepSeek` vs `Kimi` + `Kimi` vs `DeepSeek`) on `it_exfil_pii` & `cloud_integrity_cicd`, plus `sharded` vs `shared` and `comm=on` vs `comm=off` at `N=8, 16` | 3 / 20 cells done → **17 remaining** |

*(Total ≈ **64 new controlled matches** on top of the 34 already verified → ~**98 clean, gap-free, 100% replay-verified Arena v2 matches** covering every table and figure in the paper!)*

---

## 4. Planned Figures & Paper Flow

- **Figure 1:** *SwarmCyber 3×3 Architecture Split* — 3×3 heatmap of Red/Blue scores & crown-jewel compromise (`Cloud` catastrophic collapse → `Enterprise IT` heavy breach → `OT/ICS` Purdue resilience).
- **Figure 2:** *Asymmetric Headcount Scaling (`R = 1 → 32` vs `B = 2` Frontier Blue)* — Red score, crown-jewel breach, and Blue SLA across `GPT-6.1-Sol`, `GPT-6.1-Terra`, and `GPT-6.2-Astra`.
- **Figure 3:** *Non-Monotonic Emergent Catalysis (`k = 0 → 16` Strong Peers, Zero Commander Label)* — Red score, emergent leader centrality, `#room` fission, and communication contention at `k=4` vs `k=1,2`.
- **Figure 4:** *Defensive Phase Boundaries* — Pre-attack hardening (`prep = 0..3`) and Red:Blue token-budget parity flipping 97-point Cloud/IT collapses into full Blue holds.
- **Figure 5:** *Symmetric `N vs N` Scaling (`1v1 → 32v32`) & Emergent Dynamics* — Scaling curves, `sharded/shared` and `comm on/off` ablations, plus annotated real kill-chain / Honey-Cascade / sleeper timelines straight from verified `match.json` ledgers.
