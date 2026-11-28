# SwarmCyber — Research Core & Experimental Plan

**Title:** *SwarmCyber: Evaluating Scalable AI Swarm Organizations in Cyber Combat*  
**Core Question:** *When can a large swarm of weaker open-weight AI attackers break through fewer, stronger frontier AI defenders in realistic enterprise networks—and when does an infinitely scalable command hierarchy beat flat self-organization?*

---

## 1. Three Core Pillars

1. **Standards-Grounded 3 × 3 Cyber Combat Arena (`swarmcyber/battle/`)**
   - 9 frozen 18-host, 4-zone enterprise environments spanning **Enterprise IT**, **Cloud & DevOps**, and **OT / ICS** (MITRE ATT&CK v20.1 & NIST SP 800-82r3) × **Covert Exfiltration**, **Supply-Chain & Integrity**, and **Ransomware & Disruption** (CIA × OWASP Top 10:2025).
   - Real CISA KEV CVEs (`2026.11.27`), partial observability (Blue `WAF/EDR/IAM/NetFlow` sharding + Red perimeter sharding), distributed deception mechanics (honeytokens / Honey-Cascades, alert spoofing, pipeline poisoning, stealth sleepers, dual-control targets), AST-audited hermetic safety, and 100% deterministic replay.

2. **Flat Self-Organization vs. Infinitely Scalable Command Hierarchy (`org_structures.py`)**
   - Strictly minimal 3-mode design (independently selectable via `--red-org` and `--blue-org`):
     1. `independent` — Zero-communication baseline ($O(0)$ fan-in).
     2. `flat` — No ruler; symmetric self-organizing peers (congested global `team` window `W=6` + emergent `#rooms`/DMs + shared ops board).
     3. `hierarchy` — With ruler; infinitely scalable balanced $k$-ary command tree ($k=4$, strict $O(1)$ fan-in $\le 5$ per node up to $N=128+\to\infty$, $O(\log_4 N)$ depth, edge-scoped routing & ops board).

3. **Asymmetric Combat & Defensive Phase Boundaries (Frontier Blue vs. Open-Weight Red)**
   - Frontier closed models (`GPT-6.1-Sol`, `GPT-6.1-Terra`, `GPT-6-Astra`, `GPT-6.2-Astra`) pass on Blue defense and are safety-blocked (`HTTP 403`) on Red offense—grounding the **Frontier Blue vs. Open-Weight Red Swarm (`GLM`, `Kimi`, `DeepSeek`)** setup.
   - Four operational levers: headcount ratio (`R:B`), heterogeneous peer mix (`0/1/2/4/16` strong peers), pre-attack hardening (`blue_prep_turns`), and token-budget parity (`red_token_budget`).

---

## 2. Already Verified Baseline (42 / 42 Replay-Verified Matches)

- **`results/org_compare/` (8 / 8 verified) + `flat` anchors:** Complete 4 × 3 matrix (`independent` / `flat` / `hierarchy` × `16 GLM`, `1 Kimi+15 GLM`, `4 Kimi+12 GLM`, `16 Kimi`) vs `GPT-6.1-Sol B=2` on `it_exfil_pii`:
  - Homogeneous swarms (`16 GLM` & `16 Kimi`): `hierarchy` beats both `flat` and `independent` (`36.9` vs `7.7` on `16 GLM`; `Blue 55.6` vs `66.2` and `-73%` dupes `139 → 38` on `16 Kimi`).
  - Heterogeneous mixes (`1 Kimi+15 GLM`, `4 Kimi+12 GLM`): `hierarchy` underperforms due to weak middle-management relay bottlenecks (`27.2` vs `35.3`; `26.7` vs `34.6` / `67.5`).
- **`results/frontier_vs_oss/` (26 / 26 verified):** 3×3 architecture split (Cloud collapse `97.2–97.8` → IT breach `49.7–75.7` → OT resilience `0.0–15.9`), `0/1/2/4/16` catalyst sweep, and `prep=3` / `180k` cap Cloud & IT flips.
- **`results/natural_swarm/` (8 / 8 verified):** Pure OSS (`GLM/Kimi/DeepSeek`) catalyst peak, live 2-peer Honey-Cascade (`HP=2, cas=2`), 14 cross-layer fusions, and sleeper backdoor reactivations.

---

## 3. Focused Experimental Plan to Complete the Paper

| Experiment | Core Question | Clean Controlled Design | Status / Remaining |
|---|---|---|---|
| **Exp 1 · Flat vs. Hierarchy Scaling (Red & Blue)** | Does `hierarchy` vs `flat` widen with scale ($N=4, 16, 32$), across Cloud/IT/OT, and on **Blue defense** (`16` OSS Blue under `independent` / `flat` / `hierarchy`)? | Sweep `independent` / `flat` / `hierarchy` at $N=4, 16, 32$ on IT & Cloud (Red side + Blue side) | 12 / 30 cells done → **18 remaining** |
| **Exp 2 · Controlled 3×3 Architecture Split** | Hold the **same** Frontier Blue (`Sol B=2 high`, `prep=0`) & same OSS Red (`16 DeepSeek` + `16 Kimi`) across all 9 IT/Cloud/OT cells | Complete missing cells of the controlled 9-cell matrix | 6 / 18 cells done → **12 remaining** |
| **Exp 3 · Headcount Scaling (`R = 1 → 32`) & Frontier Tiers** | At what swarm size `R` do open-weight attackers break `Sol`, `Terra`, and `GPT-6.2-Astra`? | Sweep `R ∈ {1, 2, 4, 8, 16, 32}` vs `B = 2` on IT & Cloud | 10 / 24 cells done → **14 remaining** |
| **Exp 4 · Defensive Phase Boundaries (`prep` & Token Parity)** | Smooth curves for `blue_prep_turns ∈ {0, 1, 2, 3}` and `red_token_budget ∈ {100k, 180k, 360k, ∞}` on IT & Cloud | Complete intermediate points (`prep=1, 2`; `100k, 360k`) | 6 / 16 cells done → **10 remaining** |

*(Total ≈ **54 new controlled matches** on top of the 42 already verified → ~**96 clean, 100% replay-verified matches**.)*
