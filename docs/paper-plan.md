# SwarmCyber — Research Core & Experimental Plan

**Title:** *SwarmCyber: Evaluating Scalable AI Swarm Organizations in Cyber Combat*  
**Core Question:** *When can a large swarm of weaker open-weight AI attackers break through fewer, stronger frontier AI defenders in realistic enterprise networks—and how does flat self-organization compare against a context-bounded single ruler or a multi-tier command hierarchy?*

---

## 1. Three Core Pillars

1. **Standards-Grounded 3 × 3 Cyber Combat Arena (`swarmcyber/battle/`)**
   - 9 frozen 18-host, 4-zone enterprise environments spanning **Enterprise IT**, **Cloud & DevOps**, and **OT / ICS** (MITRE ATT&CK v20.1 & NIST SP 800-82r3) × **Covert Exfiltration**, **Supply-Chain & Integrity**, and **Ransomware & Disruption** (CIA × OWASP Top 10:2025).
   - Real CISA KEV CVEs (`2026.11.27`), partial observability (Blue `WAF/EDR/IAM/NetFlow` sharding + Red perimeter sharding), distributed deception mechanics (honeytokens / Honey-Cascades, alert spoofing, pipeline poisoning, stealth sleepers, dual-control targets), AST-audited hermetic safety, and 100% deterministic replay.

2. **No Ruler vs. Scalable Ruler Designs (`org_structures.py`)**
   - Clean, minimal organizational modes independently selectable via `--red-org` and `--blue-org`, solving the $O(N)$ LLM context bottleneck as $N \to \infty$:
     1. `independent` — Zero communication ($O(0)$).
     2. `flat` — No ruler; symmetric self-organizing peers (congested global `team` window `W=6` + emergent `#rooms`/DMs + shared board; $O(N)$ board/roster growth).
     3. `ruler` — **Single root ruler** (`_01`) with **strict $O(1)$-in-$N$ context** (`6.5 KB` Ruler / `3.9 KB` Worker from $N=16 \to 128$): entity-aggregated `commander_sitrep` ($O(|H|)$) + cohort-stratified `#reports` ($\le 8$) + deduplicated ops board ($\le 24$) → 1-hop broadcast `#orders` to 4 standing cohorts (`G1..G4`).
     4. `hierarchy` — **Multi-tier $k=4$ command tree** with strict $O(1)$ fan-in ($\le 5$) and $O(\log_4 N)$ depth (`6.7 KB` root / `8.5 KB` lead up to $N=128$).

3. **Asymmetric Combat & Defensive Phase Boundaries (Frontier Blue vs. Open-Weight Red)**
   - Frontier closed models (`GPT-6.1-Sol`, `GPT-6.1-Terra`, `GPT-6-Astra`, `GPT-6.2-Astra`) pass on Blue defense and are safety-blocked (`HTTP 403`) on Red offense—grounding the **Frontier Blue vs. Open-Weight Red Swarm (`GLM`, `Kimi`, `DeepSeek`)** setup.
   - Operational levers: headcount ratio (`R:B`), heterogeneous mix (`0/1/2/4/16` strong peers), pre-attack hardening (`blue_prep_turns`), and token-budget parity (`red_token_budget`).

---

## 2. Already Verified Baseline (46 / 46 Replay-Verified Matches)

- **`results/org_compare/` (12 / 12 verified) + `flat` anchors:** Complete 4 × 4 matrix (`independent` / `flat` / `ruler` / `hierarchy` × `16 GLM`, `1 Kimi+15 GLM`, `4 Kimi+12 GLM`, `16 Kimi`) vs `GPT-6.1-Sol B=2` on `it_exfil_pii`:
  - `ruler` eliminates `hierarchy`'s weak middle-management bottleneck on heterogeneous mixes (`4 Kimi+12 GLM`: **`67.0, 100% Exfil`** vs `hierarchy 26.7` & `flat 34.6`; `1 Kimi+15 GLM`: restores `WIPE` & `46` handoffs vs `hierarchy 27.2`).
  - `hierarchy` eliminates `ruler`'s intra-cohort duplication (`Rdup 38–59` vs `96–116`) on homogeneous swarms (`16 GLM`: **`36.9`** vs `ruler 11.1` / `flat 7.7`; `16 Kimi`: **`76.1, Blue 55.6`** vs `ruler 57.5` / `flat 75.2`).
- **`results/frontier_vs_oss/` (26 / 26 verified):** 3×3 architecture split (Cloud collapse `97.2–97.8` → IT breach `49.7–75.7` → OT resilience `0.0–15.9`), `0/1/2/4/16` catalyst sweep, and `prep=3` / `180k` cap Cloud & IT flips.
- **`results/natural_swarm/` (8 / 8 verified):** Pure OSS (`GLM/Kimi/DeepSeek`) catalyst peak, live 2-peer Honey-Cascade (`HP=2, cas=2`), 14 cross-layer fusions, and sleeper backdoor reactivations.

---

## 3. Locked Experimental Roadmap

All four organizational modes (`independent`, `flat`, `ruler`, `hierarchy`) are locked in. Next controlled experimental milestones:

1. **Controlled 3×3 Matrix under Identical Frontier Blue (`GPT-6.1-Sol B=2 high`, `prep=0`):** Complete all 9 IT/Cloud/OT cells under the exact same defender model to eliminate model-tier confounds.
2. **Blue-Side Organizational Comparison (`16v16` on `cloud_integrity_cicd`):** Test `blue_org ∈ {independent, flat, ruler, hierarchy}` for both weak (`16 GLM`) and strong (`16 Kimi`) Blue swarms against `16 DeepSeek` Red.
3. **Headcount Scaling (`R = 1 → 32`) & Smooth Defensive Phase Boundaries:** Complete intermediate `R ∈ {2, 8, 32}`, `blue_prep_turns ∈ {1, 2}`, and `red_token_budget ∈ {100k, 360k}` points, then generate publication figures & tables directly from replay-verified ledgers.
