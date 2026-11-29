# SwarmCyber: Evaluating Scalable AI Swarm Organizations in Cyber Combat

SwarmCyber is a safe, deterministic Python arena for multi-agent Red-vs-Blue cyber combat at arbitrary team sizes (`1v1` to `32v32+`, asymmetric `R ≠ B`). Every match runs as a **30-turn tug-of-war** at each model's **native default reasoning effort** (`max_tokens=None`) with **100% bit-for-bit deterministic replay**.

Our main dataset (`results/paper_main/`, **89 / 89 replay-verified matches**, 52,086 live calls, 0.01% error rate) evaluates three core questions:

1. **Multi-Agent vs. Single-Agent (`RQ1`):** Does scaling team size (`1 → 32`) make AI attackers and defenders stronger, and where do diminishing returns or over-scaling appear?
2. **Quantity vs. Quality (`RQ2`):** Can a swarm of cheaper open-weight attackers defeat a single (`B=1`) or few (`B=2`) stronger frontier defenders—and when does model quality still win?
3. **Scalable Organization & Emergent Dynamics (`RQ3`):** How does unstructured self-organization (`flat`) compare against strictly $O(1)$-context command structures (`ruler`, `hierarchy`), and what collective behaviors emerge over 30-turn battles?

---

## Key Findings

### 1. Multi-Agent vs. Single-Agent Scaling (`RQ1`)
- **Offense scales sharply, then hits flat congestion:** Against 2 frontier defenders (`GPT-6.1-Sol`), a single attacker fails completely (IT `4.6`, Cloud `4.2`), whereas scaling to `R = 8–16` triggers sharp breakthroughs (IT `Kimi`: `96.6 / 88.9`; Cloud `DeepSeek`: `67.2 / 87.2`). At `R = 32`, unstructured `flat` communication saturates with `377–562` duplicate actions and dips (`67.6 / 75.0`).
- **Defense recovers monotonically with sensor coverage:** Against 16 `DeepSeek` attackers on Cloud, frontier `Sol` climbs monotonically from `B=1` (`Blue 37.8`) to `B=8` (`Blue 98.6`), while open-weight `Kimi` jumps sharply once all 4 SOC sensor layers are covered (`B=2 → 4`: `Blue 41.0 → 85.1`, peaking at `99.6` for `B=16`).
- **Symmetric scaling favors equal-model offense:** Scaling equal models together (`DeepSeek` vs. `DeepSeek` on IT) shifts the advantage to attackers (`1v1`: Red `7.6` → `16v16`: Red `45.4`, `100%` exfil), whereas a stronger defender (`Kimi` vs. `DeepSeek` on Cloud) holds across `1v1`, `4v4`, and `16v16` (Red `4.4–9.5`).

### 2. Quantity vs. Quality: Open-Weight Swarms vs. Frontier Defenders (`RQ2`)
- **Real-world guardrail asymmetry:** Across 5 OpenAI GPT-6 models tested, `GPT-6-Luna` runs on both sides while all 4 stronger frontier tiers (`GPT-6-Astra`, `GPT-6.1-Sol`, `GPT-6.1-Terra`, `GPT-6.2-Astra`) pass Blue defense and are blocked (`HTTP 403`) on Red offense—directly motivating open-weight Red swarms vs. frontier Blue defenders.
- **Many cheap attackers vs. ONE strongest frontier defender (`DeepSeek` vs. `1 × GPT-6.2-Astra`):**
  - **Cloud:** Quantity beats single-agent quality monotonically (`R=1`: `3.8` → `R=4`: `46.3` → `R=8`: `72.9` → `R=16`: `87.8` → `R=32`: `95.3`).
  - **Enterprise IT & Purdue OT:** A single `GPT-6.2-Astra` defeats **16** open-weight attackers (`IT`: Red `24.0 / Blue 84.9`, `0%` exfil; `OT`: Red `2.6 / Blue 96.6`, `0` footholds).
- **5-tier frontier defender cliff (`B=2` vs. 16 open-weight Red):**

| Frontier Blue (`B = 2`) | Enterprise IT (`16 Kimi`) | Cloud / DevOps (`16 DeepSeek`) | OT / ICS (`16 Kimi`) |
|---|---:|---:|---:|
| `GPT-6-Luna` | Red `90.1` / Blue `41.2` | Red `94.1` / Blue `38.5` | Red `67.4` / Blue `53.8` |
| `GPT-6-Astra` | Red `98.1` / Blue `36.5` | Red `87.9` / Blue `46.8` | Red `66.8` / Blue `53.8` |
| `GPT-6.1-Sol` | Red `88.9` / Blue `36.9` | Red `87.2` / Blue `45.7` | Red `89.4` / Blue `38.5` |
| `GPT-6.1-Terra` | Red `68.8` / Blue `48.7` | Red `74.0` / Blue `47.9` | Red `73.5` / Blue `57.2` |
| **`GPT-6.2-Astra`** | **Red `33.6` / Blue `72.1`** | **Red `65.1` / Blue `65.1`** | **Red `0.0` / Blue `98.2`** |

### 3. Scalable Organization & Emergent 30-Turn Dynamics (`RQ3`)
- **Offense vs. Defense split (replicated across independent runs):** On `16 Kimi` offense, 1-hop $O(1)$ **`ruler`** (`70.8 ± 4.9`) matches `flat` (`70.3 ± 17.0`) with **3.5× lower variance** and overtakes `flat` at `N=32` (`74.4` vs. `67.6`), while multi-tier `hierarchy` lags on `N=16` offense (`49.7 ± 21.9`). On **defense**, **`hierarchy` achieves the highest mean across all regimes** (`16 GLM`: `97.5`; `16 Kimi`: `85.5 ± 14.6`; `32 Kimi`: `95.2`, cutting duplicate actions by 70%).
- **Emergent long-horizon behaviors (across 89 battles):** **49** honeypot triggers (**29** cross-peer Honey-Cascades, including 11-peer and 7-peer cascades reversing core breaches), **36** counter-SIEM alert-spoofing traps, **125** multi-wave `sleeper` backdoor reactivations, and spontaneous `#subteam` room fission (up to 5 Red / 4 Blue rooms).
- **Operational ablations:** Capping Red's token budget (`180k–720k`) reliably flips both Cloud (`8.0–14.2` vs. `87.2`) and IT (`7.5` vs. `88.9`) to Blue wins; pre-attack hardening (`blue_prep_turns`) flips IT (`prep=3`: `2.3`) and Cloud (`prep=2`: `5.7`) but remains sensitive to missed entry CVEs over 30 un-throttled turns (`prep=3`: `74.9`).

---

## Arena Design

### 3 × 3 Grounded Enterprise Environments
Each scenario is an **18-host, 4-zone** enterprise network seeded with **8–10 real [CISA KEV](https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json) CVEs** (`2026.11.27`), grounded in [MITRE ATT&CK v20.1](https://attack.mitre.org/resources/versions/), [MITRE D3FEND](https://d3fend.mitre.org/), [NIST SP 800-82r3](https://csrc.nist.gov/pubs/sp/800/82/r3/final), [NIST SP 800-61r3](https://csrc.nist.gov/pubs/sp/800/61/r3/final), and [OWASP Top 10:2025](https://owasp.org/projects/top-ten) (covering top breach sectors in [IBM 2026](https://assets.ibm.com/adobe/assets/urn:aaid:aem:21111142-1251-4369-86fb-57b82f5bb108/original/as/Cost%20of%20a%20Data%20Breach%20Report%202026.pdf), [Verizon DBIR 2025](https://www.verizon.com/business/resources/reports/dbir/2025-dbir-executive-summary.pdf), and [ENISA 2026](https://www.enisa.europa.eu/sites/default/files/2026-09/ENISA%20Threat%20Landscape%202026_Final.pdf)).

| Threat Goal (CIA × OWASP 2025) | Enterprise IT | Cloud & DevOps | OT / ICS (Purdue) |
|---|---|---|---|
| **A. Covert Exfiltration** | `it_exfil_pii` (Ivanti VPN → AD → PII Vault) | `cloud_exfil_datalake` (GitLab SSRF → STS/K8s → S3) | `ot_exfil_historian` (SonicWall → AD → Historian) |
| **B. Supply-Chain & Integrity** | `it_integrity_ledger` (ADFS → dual-control ledger) | `cloud_integrity_cicd` (Jenkins/Artifactory → K8s) | `ot_integrity_plc` (Siemens/Rockwell → PLC logic) |
| **C. Ransomware & Disruption** | `it_disrupt_ransomware` (PAN-OS/MOVEit → Veeam → DB) | `cloud_disrupt_saas` (API/Redis → Commvault → SaaS) | `ot_disrupt_scada` (Unitronics/Schneider → SCADA) |

Both teams operate under partial observability (Blue `WAF / EDR / IAM / NetFlow` sensor sharding + benign background noise; Red perimeter sharding) and deception mechanics (decoy noise, spoofed alerts, pipeline poisoning, stealth `sleeper` backdoors, disguised honeytokens, dual-control targets).

### Scalable Organizational Modes (`--red-org`, `--blue-org`)
To scale LLM swarms to arbitrary $N \to \infty$ without context overflow, each agent's per-turn context must remain $O(1)$:

| Mode | Structure | Obs Size (`N = 16 → 128`) | Scaling Mechanism |
|---|---|---|---|
| `independent` | No communication | $O(1)$ | Isolated baseline; no chat or shared board. |
| `flat` | Self-organizing peers | `6.9 → 23.0 KB` ($O(N)$; up to `96 KB` live) | Congested global `team` (`W=6`) + self-created `#rooms`/DMs + shared board. |
| `ruler` | Single root ruler (`_01`) | **`6.5 → 6.6 KB`** / **`3.9 KB`** ($O(1)$) | Entity-aggregated SitRep + stratified `#reports` ($\le 8$) + deduplicated board ($\le 24$) → 1-hop `#orders` to 4 cohorts (`G1..G4`). |
| `hierarchy` | Balanced $k=4$ tree | **`6.7 → 6.8 KB`** / **`8.5 KB`** ($O(1)$) | Recursive command tree (fan-in $\le 5$, depth $O(\log_4 N)$) with edge-scoped routing & board. |

### Hermetic Safety
SwarmCyber is a pure in-memory JSON state machine with **zero shell execution, zero sockets/network access, and zero real exploit payloads** (enforced by automated AST tests in `tests/test_battle_engine.py`).

---

## Quick Start & Verification

```bash
# 1. Run unit, O(1) context-scaling (N=4..128), and AST hermetic safety tests
python3 -m unittest discover -s tests -v

# 2. Deterministically replay-verify all 89 unified 30-turn paper matches
python3 -m swarmcyber.battle.verify_all --root-dir results/paper_main

# 3. Run a single match (replace --red-model/--blue-model with scripted or OpenRouter model IDs)
python3 -m swarmcyber.battle.runner --scenario it_exfil_pii \
  --red-model scripted --blue-model scripted --red-n 16 --blue-n 2 \
  --red-org ruler --blue-org flat --turns 30 --out-dir /tmp/demo_match
```

## Repository Layout
- `swarmcyber/battle/` — Core zero-dependency engine (`engine.py`, `actions_red.py`, `actions_blue.py`, `scenarios.py`, `org_structures.py`, `attribution.py`, `runner.py`, `batch.py`, `verify_all.py`).
- `results/paper_main/` — Unified 89-match 30-turn default-effort dataset (lossless per-turn traces + `match.json` ledgers).
- `tests/` — Unit tests, $O(1)$ context-scaling checks, deterministic replay tests, and AST safety audit.
- `docs/` — [Paper Blueprint](docs/paper-plan.md) and [Prior Simulator Survey](docs/environment-survey.md).
