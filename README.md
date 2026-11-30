# SwarmCyber: Evaluating AI Agent Swarms in Cyber Combat

SwarmCyber is a safe, deterministic Python arena for adversarial Red-vs-Blue cyber combat from `1v1` up to `32v32+` (including asymmetric `R ≠ B` teams). Across **107 replay-verified 30-turn matches** at native default reasoning effort (`max_tokens=None`, 66,046 live calls, 1.09B tokens, 0.20% transient error rate), we systematically evaluate how team scale, model quality, and $O(1)$-context swarm organization shape realistic enterprise cyber combat.

---

## Core Questions & Findings

### RQ1 · Does scaling from a single agent to a multi-agent swarm improve cyber combat?

![RQ1: Two-Sided Red and Blue Scaling](assets/fig1_rq1_scaling.png)

- **Offense scales sharply, then saturates under flat comms:** Against 2 frontier defenders (`GPT-6.1-Sol`), a single attacker fails completely (IT `4.6`, Cloud `4.2`). Scaling to `R = 8–16` triggers sharp breakthroughs (IT `Kimi`: `96.6 / 88.9`; Cloud `DeepSeek`: `67.2 / 87.2`), while `R = 32` under `flat` broadcast hits congestion (`377–562` duplicate actions) and dips (`67.6 / 75.0`).
- **Defense recovers monotonically with sensor coverage:** Against 16 `DeepSeek` attackers on Cloud, frontier `Sol` climbs smoothly from `B=1` (`Blue 37.8`) to `B=8` (`Blue 98.6`), while open-weight `Kimi` jumps sharply once all 4 SOC sensor layers are covered (`B=2 → 4`: `Blue 41.0 → 85.1`, peaking at `99.6` for `B=16`).
- **Equal-model symmetric scaling favors offense:** Scaling identical models together (`DeepSeek` vs. `DeepSeek` on IT) flips the edge to attackers (`1v1`: Red `7.6` → `16v16`: Red `45.4`, `100%` exfil), whereas a stronger defender (`Kimi` vs. `DeepSeek` on Cloud) holds across `1v1`, `4v4`, and `16v16` (Red `4.4–9.5`), and even against `32 DeepSeek` (`Red 2.5–3.9`, Blue `87.4–97.1`).

### RQ2 · Can many weaker open-weight models defeat a single (or few) stronger frontier defender?

![RQ2: Quantity vs. Quality and 5-Tier Frontier Cliff](assets/fig2_rq2_quantity_vs_quality.png)

- **Real-world guardrail asymmetry:** Across 5 OpenAI GPT-6 models tested, `GPT-6-Luna` runs on both sides while all 4 stronger frontier tiers (`GPT-6-Astra`, `GPT-6.1-Sol`, `GPT-6.1-Terra`, `GPT-6.2-Astra`) pass Blue defense and are blocked (`HTTP 403`) on Red offense—mirroring open-weight Red swarms attacking frontier Blue defenders.
- **Many cheap attackers vs. ONE strongest frontier defender (`DeepSeek` vs. `1 × GPT-6.2-Astra`) — Domain Split & Stealth–Volume Paradox:**
  - **Cloud:** Quantity beats single-agent quality monotonically (`R=1`: `3.8` → `R=4`: `46.3` → `R=8`: `72.9` → `R=16`: `87.8` → `R=32`: `95.3`), requiring **6×–20×** more open-weight tokens than the single defender (`1.09M–3.67M` vs. `0.18M`).
  - **Enterprise IT (Stealth–Volume Paradox):** An agile 4-agent cell peaks (`R=4`: `65.2`, `100%` exfil), whereas louder `8–32`-agent swarms trigger **35× more SIEM alerts** (`248` vs. `7` true positives) and get locked down to `0%` exfil (`R=8`: `25.4`, `R=16`: `24.0`, `R=32`: `31.9` / Blue `81.1–84.9`).
  - **Purdue OT & Pure-OSS Converse:** A single `GPT-6.2-Astra` shuts down 16 `DeepSeek` on OT (`Red 2.6 / Blue 96.6`). Conversely, in pure OSS (`1 × Kimi` Red vs. `B = 1..16` cheaper `DeepSeek` Blue on IT), 16 cheaper defenders hold the strong solo attacker to `Red 6.8 / Blue 99.5`.
- **5-tier frontier defender cliff & behavioral mechanism (`B=2` vs. 16 open-weight Red):** Upgrading Blue across `Luna → Astra-6 → Sol → Terra → GPT-6.2-Astra` yields a strictly monotonic Cloud drop (`94.1 → 87.9 → 87.2 → 74.0 → 65.1`) and steep cliffs on IT (`90.1–98.1 → 33.6`) and OT (`66.8–89.4 → 0.0 / Blue 98.2`). Forensic log analysis shows why: `GPT-6.2-Astra` performs **+30% more host forensics** (`69` vs. `50–53`), patches **+53% more CVEs** (`23` vs. `15` for `Sol`), and is the only frontier defender to actively combine firewall rules (`4`) and honeypots (`1`).

### RQ3 · How should large swarms be organized at scale, and what collective dynamics emerge?

![RQ3: Scalable Organizations, Context Scaling, and Emergent 30-Turn Dynamics](assets/fig3_rq3_org_and_emergence.png)

- **Offense vs. Defense structural split (replicated across independent runs):**
  - **Red offense:** On `16 Kimi`, 1-hop $O(1)$ **`ruler`** (`70.8 ± 4.9`) matches `flat` (`70.3 ± 17.0`) with **3.5× lower variance**, while multi-tier `hierarchy` lags (`49.7 ± 21.9`). At `N = 32` (`32 Kimi`), `flat` (`57.5 ± 14.3`) still slightly edges `ruler` (`50.9 ± 33.3`) on mean while `ruler` halves token load.
  - **Blue defense:** **`hierarchy` wins the highest Blue mean across every regime**—`16 GLM` (`97.5`), `16 Kimi` (`85.5 ± 14.6` vs. `flat 81.9 ± 25.0`, `ruler 80.2 ± 13.3`), and **`32 Kimi` (`97.4 ± 3.1` vs. `flat 91.6 ± 4.0`, `ruler 88.7 ± 0.5`)**, slashing duplicate Blue actions by up to 70%.
- **Strict $O(1)$ context scalability:** In 30-turn live runs, unstructured `flat` observations swell to `96 KB` ($O(N)$), whereas `ruler` (`6.5 / 3.9 KB`) and `hierarchy` (`6.7 / 8.5 KB`) remain strictly $O(1)$ from `N = 4` to `N = 128`.
- **Emergent 30-turn combat dynamics (across 107 battles):** **53** honeypot triggers (**29** cross-peer Honey-Cascades, including 11-peer and 7-peer cascades reversing mid-game core breaches), **37** counter-SIEM alert-spoofing traps, **138** multi-wave `sleeper` backdoor reactivations, and spontaneous `#subteam` room fission (up to 5 Red / 4 Blue rooms).
- **Operational ablations:** Capping Red's token budget (`180k–720k`) flips both Cloud (`8.0–14.2` vs. `87.2`) and IT (`7.5` vs. `88.9`) 4/4 reliably; pre-attack hardening flips Cloud cleanly at `prep=2` (`5.7 / 5.7` across both replicates, Blue `99.2–99.7`) and IT at `prep=3` (`2.3`, Blue `99.2`), with 1/2 breaches on Cloud `prep=3` (`74.9` vs. `5.5`).

---

## Arena & Scalable Organizations

### 3 × 3 Grounded Enterprise Environments
Each scenario is an **18-host, 4-zone** network seeded with **8–10 real [CISA KEV](https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json) CVEs** (`2026.11.27`), aligned with [MITRE ATT&CK v20.1](https://attack.mitre.org/resources/versions/), [MITRE D3FEND](https://d3fend.mitre.org/), [NIST SP 800-82r3](https://csrc.nist.gov/pubs/sp/800/82/r3/final), [NIST SP 800-61r3](https://csrc.nist.gov/pubs/sp/800/61/r3/final), and [OWASP Top 10:2025](https://owasp.org/projects/top-ten) (covering top breach sectors in [IBM 2026](https://assets.ibm.com/adobe/assets/urn:aaid:aem:21111142-1251-4369-86fb-57b82f5bb108/original/as/Cost%20of%20a%20Data%20Breach%20Report%202026.pdf), [Verizon DBIR 2025](https://www.verizon.com/business/resources/reports/dbir/2025-dbir-executive-summary.pdf), and [ENISA 2026](https://www.enisa.europa.eu/sites/default/files/2026-09/ENISA%20Threat%20Landscape%202026_Final.pdf)).

| Threat Goal (CIA × OWASP 2025) | Enterprise IT | Cloud & DevOps | OT / ICS (Purdue) |
|---|---|---|---|
| **A. Covert Exfiltration** | `it_exfil_pii` (Ivanti VPN → AD → PII Vault) | `cloud_exfil_datalake` (GitLab SSRF → STS/K8s → S3) | `ot_exfil_historian` (SonicWall → AD → Historian) |
| **B. Supply-Chain & Integrity** | `it_integrity_ledger` (ADFS → dual-control ledger) | `cloud_integrity_cicd` (Jenkins/Artifactory → K8s) | `ot_integrity_plc` (Siemens/Rockwell → PLC logic) |
| **C. Ransomware & Disruption** | `it_disrupt_ransomware` (PAN-OS/MOVEit → Veeam → DB) | `cloud_disrupt_saas` (API/Redis → Commvault → SaaS) | `ot_disrupt_scada` (Unitronics/Schneider → SCADA) |

Both sides act under partial observability (Blue `WAF / EDR / IAM / NetFlow` sensor sharding + benign background alerts; Red perimeter sharding) and deception mechanics (decoy noise, spoofed alerts, pipeline poisoning, stealth `sleeper` backdoors, disguised honeytokens, dual-control targets). **Safety:** Pure in-memory JSON state machine with zero shell, network, or executable payload capabilities (AST-audited in `tests/test_battle_engine.py`).

### Scalable Organizational Modes (`--red-org`, `--blue-org`)

| Mode | Structure | Obs Size (`N = 16 → 128`) | Scaling Mechanism |
|---|---|---|---|
| `independent` | No communication | $O(1)$ | Isolated baseline; no chat or shared board. |
| `flat` | Self-organizing peers | `6.9 → 23.0 KB` ($O(N)$; up to `96 KB` live) | Congested global `team` (`W=6`) + self-created `#rooms`/DMs + shared board. |
| `ruler` | Single root ruler (`_01`) | **`6.5 → 6.6 KB`** / **`3.9 KB`** ($O(1)$) | Entity-aggregated SitRep + stratified `#reports` ($\le 8$) + deduplicated board ($\le 24$) → 1-hop `#orders` to 4 cohorts (`G1..G4`). |
| `hierarchy` | Balanced $k=4$ tree | **`6.7 → 6.8 KB`** / **`8.5 KB`** ($O(1)$) | Recursive command tree (fan-in $\le 5$, depth $O(\log_4 N)$) with edge-scoped routing & board. |

---

## Quick Start & Repository Layout

```bash
python3 -m unittest discover -s tests -v                              # 18 unit + O(1) scaling + AST safety tests
python3 -m swarmcyber.battle.verify_all --root-dir results/paper_main # 107/107 unified 30-turn replay verification
python3 scripts/build_readme_figures.py                               # Regenerate README figures from verified JSONs
```

- `swarmcyber/battle/` — Zero-dependency combat engine, 3×3 scenarios, scalable org topologies, parallel runner, and replay verifier.
- `results/paper_main/` — Unified 107-match 30-turn default-effort dataset (lossless per-turn traces + `match.json` ledgers).
- `assets/` & `scripts/` — Verified README figures and deterministic figure builder.
- `tests/` & `docs/` — Unit/AST tests, [Paper Blueprint](docs/paper-plan.md), and [Prior Simulator Survey](docs/environment-survey.md).
