# SwarmCyber: Evaluating AI Agent Swarms in Cyber Combat

SwarmCyber is a safe, zero-dependency Python arena for adversarial Red-vs-Blue cyber combat from `1v1` to `64v16` (80 concurrent live LLM agents). Across **129 deterministically replay-verified 30-turn matches** at native default reasoning effort (`max_tokens=None`; 86,476 live calls, 1.42B tokens, 0.17% error rate), we evaluate how team scale, model quality, and $O(1)$-context organization govern enterprise cyber combat.

| Research Question | Headline Finding |
|---|---|
| **RQ1 · Multi-Agent vs. Single-Agent** | Scaling `1 → 16` unlocks sharp offense (`4.2 → 87.2`) and defense (`37.8 → 98.6`) gains; equal-model scaling (`1v1 → 16v16`) favors offense (`7.6 → 45.4`). Action-capped (`cap=4`) and `shared`-obs ablations isolate pure cognitive/exploration gains (`R=4→8`: `+21.1`) and split Blue coordination value evenly between sensor fusion (`+12.9`) and action deconfliction (`+12.4`). |
| **RQ2 · Quantity vs. Quality** | Against **1** elite frontier defender (`GPT-6.2-Astra`), quantity wins monotonically on Cloud (`3.8 → 95.3`, 6×–20× tokens; same in pure-OSS vs. `1 × Kimi`: `9.5 → 96.5`), hits an **inverted-U Stealth–Volume peak at `R = 4`** on Enterprise IT (`65.2` vs. `24.0–31.9` at `R = 16–32`), and fails 16-to-1 on Purdue OT (`2.6`). |
| **RQ3 · Organization & Emergence** | At live **80-agent (`64v16`)** scale, $O(1)$ `ruler`/`hierarchy` cut total tokens **73–75%** (`84.2M → 21–23M`) and quarantine Honey-Cascade contagion **19×** (`19 → 1` infected peer). Across 129 battles, 30-turn tug-of-war organically produces **90** honeypot triggers (**58** cascades), **37** spoofed-alert traps, and **170** sleeper reactivations. |

---

## Core Questions & Findings

### RQ1 · Does scaling from a single agent to a multi-agent swarm improve cyber combat?

![RQ1: Two-Sided Red and Blue Scaling](assets/fig1_rq1_scaling.png)

- **Offense scales sharply, then hits flat congestion:** Against `2 × GPT-6.1-Sol`, a solo attacker fails completely (IT `4.6`, Cloud `4.2`), whereas `R = 8–16` triggers decisive breakthroughs (IT `Kimi`: `96.6 / 88.9`; Cloud `DeepSeek`: `67.2 / 87.2`). At `R = 32`, `flat` broadcast incurs `377–562` duplicate actions and dips (`67.6 / 75.0`).
- **Action-throughput vs. pure cognitive scaling (`cap = 4` vs. `2 Kimi`, Cloud):** Fixing team operational slots at `4/turn` still yields a **`+21.1` gain from `R=4` (`67.1`) to `R=8` (`88.2`)** via parallel exploration, whereas `R=16` collapses (`6.3` vs. `88.5` linear)—proving large-`N` breakthroughs depend on parallel action bandwidth.
- **Defense scaling & sensor-fusion decomposition:** Against `16 DeepSeek` on Cloud, frontier `Sol` climbs monotonically (`B=1`: `37.8` → `B=8`: `98.6`); open-weight `Kimi` jumps at 4-layer sensor coverage (`B=2 → 4`: `41.0 → 85.1`, peaking at `99.6` for `B=16`). Comparing `sharded` vs. `shared` observability at `16v16` splits Blue coordination value cleanly in half: **cross-layer sensor fusion** (`independent`: `74.1 → 87.0`, `75% → 0%` exfil) plus **action deconfliction** (`87.0 → 99.4`, eliminating friendly-fire isolations `3 → 0`).
- **Symmetric scaling & scripted baselines:** Equal-model scaling (`DeepSeek` vs. `DeepSeek`, IT) favors offense (`1v1`: `7.6` → `16v16`: `45.4`), while stronger Blue (`Kimi` vs. `DeepSeek`, Cloud) holds across `1v1`, `4v4`, `16v16`, and `32v16` (`Red 2.5–9.5`), only cracking at `64v16` (`Red 43.0`, `100%` exfil). LLM `16 Kimi` Blue (`99.6`, `0` friendly fire) outperforms rigid `ScriptedSOCBlue` (`89.0`, `12` friendly-fire isolations) and shuts out `ScriptedAPTRed` (`0.0 / 99.4`).

### RQ2 · Can many weaker open-weight models defeat a single (or few) stronger frontier defender?

![RQ2: Quantity vs. Quality and 5-Tier Frontier Cliff](assets/fig2_rq2_quantity_vs_quality.png)

- **Empirical guardrail asymmetry:** Across 5 GPT-6 models tested, `GPT-6-Luna` runs on both sides while all 4 stronger tiers (`GPT-6-Astra`, `GPT-6.1-Sol`, `GPT-6.1-Terra`, `GPT-6.2-Astra`) pass Blue defense and are blocked (`HTTP 403`) on Red offense.
- **Many cheap attackers vs. ONE strongest defender (`DeepSeek` vs. `1 × GPT-6.2-Astra` & pure-OSS `1 × Kimi`):**
  - **Cloud:** Quantity beats single-agent quality monotonically vs. `1 × GPT-6.2-Astra` (`R=1`: `3.8` → `R=4`: `46.3` → `R=8`: `72.9` → `R=16`: `87.8` → `R=32`: `95.3`, requiring **6×–20×** more open-weight tokens), and replicates in pure OSS vs. `1 × Kimi` (`R=1`: `9.5` → `R=4`: `88.2` → `R=16`: `96.5`).
  - **Enterprise IT (Stealth–Volume Paradox):** An agile 4-agent cell peaks (`R=4`: `65.2`, `100%` exfil), while louder `8–32`-agent swarms trigger **35× more SIEM alerts** (`248` vs. `7` true positives) and get locked down to `0%` exfil (`R=8`: `25.4`, `R=16`: `24.0`, `R=32`: `31.9` / Blue `81.1–84.9`).
  - **Purdue OT & OSS converse:** A single `GPT-6.2-Astra` shuts down `16 DeepSeek` on OT (`Red 2.6 / Blue 96.6`). Conversely, `16 DeepSeek` Blue holds a solo `1 × Kimi` attacker to `Red 6.8 / Blue 99.5` on IT.
- **5-tier frontier defender cliff & mechanism (`B=2` vs. 16 Red):** Upgrading Blue across `Luna → Astra-6 → Sol → Terra → GPT-6.2-Astra` drops Red monotonically on Cloud (`94.1 → 87.9 → 87.2 → 74.0 → 65.1`) and steeply on IT (`90.1–98.1 → 33.6`) and OT (`66.8–89.4 → 0.0 / Blue 98.2`). Log forensics explain why: `GPT-6.2-Astra` runs **+30% more host forensics** (`69` vs. `50–53`), patches **+53% more CVEs** (`23` vs. `15` for `Sol`), and uniquely combines firewall segmentation (`4`) with honeypots (`1`). Under `Sol B=2`, 16 Red breaches `8/9` cells of the 3×3 matrix.

### RQ3 · How should large swarms be organized at scale, and what collective dynamics emerge?

![RQ3: Scalable Organizations, Context Scaling, and Emergent 30-Turn Dynamics](assets/fig3_rq3_org_and_emergence.png)

- **Offense vs. Defense split & 3 × 3 Organizational Game Matrix:**
  - **Blue defense:** Replicated runs show multi-tier **`hierarchy` leads across defense scales** (`16 GLM`: `97.5`; `16 Kimi`: `85.5 ± 14.6` vs. `flat 81.9 ± 25.0`, `ruler 80.2 ± 13.3`; **`32 Kimi`: `97.4 ± 3.1` vs. `flat 91.6 ± 4.0`, `ruler 88.7 ± 0.5`**), cutting duplicate Blue actions up to 70%. In the full **3 × 3 `Red Org × Blue Org` game matrix** (`16 DS` vs. `16 Kimi`, Cloud), `Blue = flat` (`99.6 / 91.1 / 98.0`) and `Blue = hierarchy` (`75.2 / 88.0 / 90.2`) consistently outperform `Blue = ruler` (`70.8 / 91.1 / 79.9`), the only Blue org breached early in every row.
  - **Red offense:** On `16 Kimi`, 1-hop $O(1)$ **`ruler`** (`70.8 ± 4.9`) matches `flat` (`70.3 ± 17.0`) with **3.5× lower variance**, while multi-tier `hierarchy` lags (`49.7 ± 21.9`); at `N = 32`, `flat` (`57.5 ± 14.3`) edges `ruler` (`50.9 ± 33.3`) while `ruler` halves token load.
- **Live 80-agent (`64v16`) scalability & contagion quarantine:** In 30-turn live `64 DeepSeek vs. 16 Kimi` battles, `flat` balloons to **`59,345` prompt tokens/agent** (`84.2M` Red tokens total) and suffers a **19-peer Honey-Cascade (`HP = 21 (19)`)**—yet still forces `100%` exfil (`Red 43.0`). Both $O(1)$ modes cut Red token load **73–75%** (`ruler 21.0M`, `hierarchy 23.1M`) and **quarantine honeytoken contagion 19× (`HP = 1 (1)`)**, hitting earlier core breaches (`T09`/`T14`) before `16 Kimi` recovers (`Red 3.0–3.5`).
- **Emergent 30-turn dynamics (129 battles) & ablations:** **90** honeypot triggers (**58** cross-peer Honey-Cascades, up to 19-peer and 11-peer cascades), **37** counter-SIEM spoofed-alert traps, **170** multi-wave `sleeper` reactivations, and spontaneous `#subteam` fission (up to 5 Red / 4 Blue rooms). Capping Red tokens (`180k–720k`) flips Cloud (`8.0–14.2` vs. `87.2`) and IT (`7.5` vs. `88.9`) 4/4 reliably; pre-attack hardening (`blue_prep_turns`) flips Cloud cleanly at `prep=2` (`5.7 / 5.7` across both replicates) and IT at `prep=3` (`2.3`).

---

## Arena & Scalable Organizations

Each of the **9 grounded 18-host, 4-zone environments** is seeded with **8–10 real [CISA KEV](https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json) CVEs** (`2026.11.27`), aligned with [MITRE ATT&CK v20.1](https://attack.mitre.org/resources/versions/), [MITRE D3FEND](https://d3fend.mitre.org/), [NIST SP 800-82r3](https://csrc.nist.gov/pubs/sp/800/82/r3/final), [NIST SP 800-61r3](https://csrc.nist.gov/pubs/sp/800/61/r3/final), and [OWASP Top 10:2025](https://owasp.org/projects/top-ten) (covering top breach sectors in [IBM 2026](https://assets.ibm.com/adobe/assets/urn:aaid:aem:21111142-1251-4369-86fb-57b82f5bb108/original/as/Cost%20of%20a%20Data%20Breach%20Report%202026.pdf), [Verizon DBIR 2025](https://www.verizon.com/business/resources/reports/dbir/2025-dbir-executive-summary.pdf), and [ENISA 2026](https://www.enisa.europa.eu/sites/default/files/2026-09/ENISA%20Threat%20Landscape%202026_Final.pdf)).

| Threat Goal (CIA × OWASP 2025) | Enterprise IT | Cloud & DevOps | OT / ICS (Purdue) |
|---|---|---|---|
| **A. Covert Exfiltration** | `it_exfil_pii` (Ivanti VPN → AD → PII Vault) | `cloud_exfil_datalake` (GitLab SSRF → STS/K8s → S3) | `ot_exfil_historian` (SonicWall → AD → Historian) |
| **B. Supply-Chain & Integrity** | `it_integrity_ledger` (ADFS → dual-control ledger) | `cloud_integrity_cicd` (Jenkins/Artifactory → K8s) | `ot_integrity_plc` (Siemens/Rockwell → PLC logic) |
| **C. Ransomware & Disruption** | `it_disrupt_ransomware` (PAN-OS/MOVEit → Veeam → DB) | `cloud_disrupt_saas` (API/Redis → Commvault → SaaS) | `ot_disrupt_scada` (Unitronics/Schneider → SCADA) |

| Org Mode (`--red-org`, `--blue-org`) | Structure | Obs Size (`N = 16 → 128`) | Mechanism |
|---|---|---|---|
| `independent` | No communication | $O(1)$ | Isolated scaling baseline; zero chat or shared board. |
| `flat` | Self-organizing peers | `6.9 → 23.0 KB` ($O(N)$; `59k` tok live at `N=64`) | Congested global `team` (`W=6`) + emergent `#rooms`/DMs + shared board. |
| `ruler` | Single root ruler (`_01`) | **`6.5 → 6.6 KB`** / **`3.9 KB`** ($O(1)$) | Entity-aggregated SitRep + stratified `#reports` ($\le 8$) + dedup board ($\le 24$) → 1-hop `#orders` (`G1..G4`). |
| `hierarchy` | Balanced $k=4$ tree | **`6.7 → 6.8 KB`** / **`8.5 KB`** ($O(1)$) | Recursive command tree (fan-in $\le 5$, depth $O(\log_4 N)$) with edge-scoped routing & board. |

**Hermetic Safety:** Pure in-memory JSON state machine with zero shell, network, or executable payload capabilities (enforced by AST audit in `tests/test_battle_engine.py`).

---

## Reproduce & Repository Layout

```bash
python3 -m unittest discover -s tests -v        # 18 unit, O(1) scaling (N=4..128), and AST safety tests
python3 -m swarmcyber.battle.verify_all         # 129/129 unified 30-turn bit-for-bit replay verification
python3 scripts/build_readme_figures.py         # Regenerate assets/fig1..3.png from verified JSON ledgers
```

- `swarmcyber/battle/` — Zero-dependency combat engine, 3×3 scenarios, scalable org modes, parallel runner, and replay verifier.
- `results/paper_main/` — Unified 129-match 30-turn dataset (lossless per-turn traces + `match.json` + `battle_summary.csv`).
- `assets/` & `scripts/` — Verified report figures and deterministic figure generator.
- `tests/` & `docs/` — Unit/AST tests, [Paper Blueprint](docs/paper-plan.md), and [Prior Simulator Survey](docs/environment-survey.md).
