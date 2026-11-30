# SwarmCyber: Evaluating AI Agent Swarms in Cyber Combat

SwarmCyber is a safe, zero-dependency Python arena for adversarial Red-vs-Blue cyber combat from `1v1` to `64v16` / `16v64` (80 concurrent live LLM agents). Across **167 deterministically replay-verified 30-turn matches** at native default reasoning effort (`max_tokens=None`; 114,136 live calls, 1.91B tokens, **0.006% API error rate** with every match `< 0.4%`), we evaluate how team scale, model quality, and $O(1)$-context organization govern enterprise cyber combat.

| Research Question | Headline Finding |
|---|---|
| **RQ1 · Multi-Agent vs. Single-Agent** | Scaling `1 → 16` drives sharp offense (`4.2 → 87.2`) and defense (`37.8 → 98.6`) gains—and holds even under **zero initial footholds** (`IT`: `9.9 → 89.0`, `Cloud`: `10.7 → 89.7`, `100%` exfil). Action-capped (`cap=4`) and `shared`-obs ablations isolate pure cognitive/exploration gains (`R=4→8`: `+21.1`) and split Blue coordination value evenly between sensor fusion (`+12.9`) and action deconfliction (`+12.4`). |
| **RQ2 · Quantity vs. Quality** | Against **1** elite frontier defender (`GPT-6.2-Astra`), quantity wins monotonically on Cloud (`3.8 → 95.3`, 6×–20× tokens; replicated in pure-OSS vs. `1 × Kimi` `n=3`: `9.5 → 93.2 ± 4.3`), hits a **sublinear contested ceiling with crowding drop at `R=32`** on Enterprise IT (`n=3` across `R=1..32`: `18.7 → 26.8 → 31.9 → 36.3 → 22.2`), and fails 16-to-1 on Purdue OT (`2.6`). Matching `effort="low"` collapses `16 GLM` (`95.2 → 4.4`) while `16 Kimi` still hits `100%` exfil (`55.7`). |
| **RQ3 · Organization & Emergence** | Multi-tier **`hierarchy` dominates defense** across `16 Kimi` (`n=3`: `90.1 ± 13.0`), `32 Kimi` (`n=2`: `92.1 ± 4.4`), the **equal-model `16 DS × 16 DS` 3×3 game (`0%` exfil against every Red org)**, and **live 80-agent Blue defense (`16 Kimi vs. 64 DS`: 2× faster eradication at `T06` vs. `T11`, `-67%` tokens)**—and flips Red offense on air-gapped OT (`97.2` vs. `flat 76.1`). At live 80-agent Red scale (`64v16`), $O(1)$ modes cut tokens **73–75%** and quarantine Honey-Cascades **19×**. |

---

## Core Questions & Findings

### RQ1 · Does scaling from a single agent to a multi-agent swarm improve cyber combat?

![RQ1: Two-Sided Red and Blue Scaling](assets/fig1_rq1_scaling.png)

- **Offense scales sharply, even from zero initial footholds:** Against `2 × GPT-6.1-Sol`, a solo attacker fails (IT `4.6`, Cloud `4.2`), whereas `R = 8–16` triggers decisive breakthroughs (IT `Kimi`: `96.6 / 88.9`; Cloud `DeepSeek`: `67.2 / 87.2`) before `flat` broadcast congestion dips at `R = 32` (`67.6 / 75.0`, `377–562` duplicate actions). Removing the assumed-breach starting foothold (`assumed_breach=False`, external Internet entry) reproduces the exact same breakthrough on both **Enterprise IT** (`Kimi` vs. `2 DS`: `R=1` `9.9` / `0%` exfil → `R=16` **`89.0` / `100%` exfil**) and **Cloud** (`DS` vs. `2 Kimi`: `R=1` `10.7` / `0%` → `R=16` **`89.7` / `100%` exfil**).
- **Action-throughput vs. pure cognitive scaling (`cap = 4` vs. `2 Kimi`, Cloud):** Fixing team operational slots at `4/turn` still yields a **`+21.1` gain from `R=4` (`67.1`) to `R=8` (`88.2`, `100%` exfil)** via parallel exploration, whereas `R=16` drops to **`47.6` (`0%` exfil)** vs. `88.5` linear—confirming large-`N` breakthroughs depend on parallel action bandwidth.
- **Defense scaling & sensor-fusion decomposition:** Against `16 DeepSeek` on Cloud, frontier `Sol` climbs monotonically (`B=1`: `37.8` → `B=8`: `98.6`); open-weight `Kimi` jumps at 4-layer sensor coverage (`B=2 → 4`: `41.0 → 85.1`, peaking at `99.6` for `B=16`). Comparing `sharded` vs. `shared` observability at `16v16` splits Blue coordination value cleanly in half: **cross-layer sensor fusion** (`independent`: `74.1 → 87.0`, `75% → 0%` exfil) plus **action deconfliction** (`87.0 → 99.4`, eliminating friendly-fire isolations `3 → 0`).
- **Symmetric scaling & scripted baselines:** Equal-model scaling (`DeepSeek` vs. `DeepSeek`, IT) favors offense (`1v1`: `7.6` → `16v16`: `45.4`), while stronger Blue (`Kimi` vs. `DeepSeek`, Cloud) holds across `1v1`, `4v4`, `16v16`, and `32v16` (`Red 2.5–9.5`), only cracking at `64v16` (`Red 43.0`, `100%` exfil). LLM `16 Kimi` Blue (`99.6`, `0` friendly fire) outperforms rigid `ScriptedSOCBlue` (`89.0`, `12` friendly-fire isolations) and shuts out `ScriptedAPTRed` (`0.0 / 99.4`).

### RQ2 · Can many weaker open-weight models defeat a single (or few) stronger frontier defender?

![RQ2: Quantity vs. Quality and 5-Tier Frontier Cliff](assets/fig2_rq2_quantity_vs_quality.png)

- **Empirical guardrail asymmetry:** Across 5 GPT-6 models tested, `GPT-6-Luna` runs on both sides while all 4 stronger tiers (`GPT-6-Astra`, `GPT-6.1-Sol`, `GPT-6.1-Terra`, `GPT-6.2-Astra`) pass Blue defense and are blocked (`HTTP 403`) on Red offense.
- **Many cheap attackers vs. ONE strongest defender (`DeepSeek` vs. `1 × GPT-6.2-Astra` & pure-OSS `1 × Kimi`):**
  - **Cloud (Quantity wins):** Quantity beats single-agent quality monotonically vs. `1 × GPT-6.2-Astra` (`R=1`: `3.8` → `R=4`: `46.3` → `R=8`: `72.9` → `R=16`: `87.8` → `R=32`: `95.3`, requiring **6×–20×** more open-weight tokens), and replicates across `n=3` in pure OSS vs. `1 × Kimi` (`R=1`: `9.5` → `R=4`: **`85.9 ± 10.6`** [`3/3` `100%` exfil] → `R=8`: `67.5 ± 42.2` [`2/3`] → `R=16`: **`93.2 ± 4.3`** [`3/3` `100%` exfil]).
  - **Enterprise IT (Contested sublinear ceiling, full `n=3` across `R = 1..32`):** Against `1 × GPT-6.2-Astra`, scaling from `R=1` to `R=16` raises foothold pressure only sublinearly (`R=1`: `18.7 ± 25.3`, `R=4`: `26.8 ± 26.2`, `R=8`: `31.9 ± 0.9`, `R=16`: **`36.3 ± 15.0`**) with Blue preserving `0%` exfil in 2/3–3/3 trials—before crowding drops `R=32` back down to **`22.2 ± 14.9` (`0/3` exfil)**.
  - **Purdue OT & OSS converse:** A single `GPT-6.2-Astra` shuts down `16 DeepSeek` on OT (`Red 2.6 / Blue 96.6`). Conversely, `16 DeepSeek` Blue holds a solo `1 × Kimi` attacker to `Red 6.8 / Blue 99.5` on IT.
- **5-tier frontier cliff & controlled reasoning-effort ablation (`B=2` vs. 16 Red):** Upgrading Blue across `Luna → Astra-6 → Sol → Terra → GPT-6.2-Astra` drops Red monotonically on Cloud (`94.1 → 87.9 → 87.2 → 74.0 → 65.1`) and steeply on IT (`90.1–98.1 → 33.6`) and OT (`66.8–89.4 → 0.0 / Blue 98.2`); log forensics show `GPT-6.2-Astra` executes **+30% more host forensics** (`69` vs. `50–53`), patches **+53% more CVEs** (`23` vs. `15` for `Sol`), and uniquely combines firewall segmentation (`4`) with honeypots (`1`). Controlling reasoning effort reveals a sharp test-time-compute dependency on offense: at native `default` effort, `16 GLM-5.3-Flash` matches `16 Kimi` (`95.2` vs. `88.9`) only by spending **5.7× more reasoning tokens** (`4.05M` vs. `0.71M`); pinned to identical `effort="low"` (`0.04M` reasoning tokens each), **`16 GLM` collapses `-90.8` points (`4.4`, `0%` exfil) while `16 Kimi` still achieves `100%` exfil (`55.7`)**.

### RQ3 · How should large swarms be organized at scale, and what collective dynamics emerge?

![RQ3: Scalable Organizations, Context Scaling, and Emergent 30-Turn Dynamics](assets/fig3_rq3_org_and_emergence.png)

- **Defense dominance of `hierarchy` & Equal-Model 3 × 3 Game Matrix:**
  - **Replicated Cloud defense:** Multi-tier **`hierarchy` leads at both scales**—`16 Kimi` (`n=3`: **`90.1 ± 13.0`** vs. `ruler 84.7 ± 12.2`, `flat 83.2 ± 17.8`, `independent 74.1`) and `32 Kimi` (`n=2`: **`92.1 ± 4.4`** [`0%/0%` exfil] vs. `flat 91.6 ± 4.0` [`0%/25%`], `ruler 89.3 ± 1.2`), cutting duplicate Blue actions up to 70%.
  - **Balanced Equal-Model 3 × 3 Game (`16 DS × 16 DS`, IT):** Removing model asymmetry yields a clean dominance result: **`Blue = hierarchy` is the ONLY defender org achieving `0%` exfiltration against ALL 3 Red orgs** (`Red / Blue`: `2.6 / 93.3` vs. `flat`, `3.9 / 92.7` vs. `ruler`, `2.2 / 87.8` vs. `hierarchy`), whereas `Blue = flat` (`100%` exfil vs. `flat 45.4` and `hierarchy 46.7`) and `Blue = ruler` (`75–100%` exfil vs. `flat 31.9` and `hierarchy 45.4`) are both breached twice. On the asymmetric Cloud matrix (`16 DS` vs. `16 Kimi`), `Blue = ruler` is similarly the only Blue org breached early in every row.
  - **Topology-to-Org Alignment on Red offense:** On broad Enterprise IT (`16 Kimi` vs. `2 Sol`), 1-hop $O(1)$ **`ruler`** (`70.8 ± 4.9`) matches `flat` (`70.3 ± 17.0`) with **3.5× lower variance** while `hierarchy` lags (`49.7 ± 21.9`); on air-gapped sequential **OT/ICS (`ot_disrupt_scada`, `16 Kimi` vs. `4 DS`)**, the ranking inverts—**`hierarchy` (`97.2`, `100%` exfil, `Int=TMP`, `HP=0`) crushes `flat` (`76.1`, `50%` exfil, `HP=1`) and `ruler` (`64.0`) by `+21.1` points**.
- **Live 80-agent scalability on BOTH sides (`64v16` Red & `16v64` Blue):**
  - **80-agent Red (`64 DS` vs. `16 Kimi`, Cloud):** `flat` balloons to **`59,345` prompt tokens/agent** (`84.2M` Red tokens) and suffers a **19-peer Honey-Cascade (`HP = 21 (19)`)** while forcing `100%` exfil (`Red 43.0`). Both $O(1)$ modes cut Red token load **73–75%** (`ruler 21.0M`, `hierarchy 23.1M`) and **quarantine contagion 19× (`HP = 1 (1)`)**, hitting earlier core breaches (`T09`/`T14`) before `16 Kimi` recovers (`Red 3.0–3.5`).
  - **80-agent Blue (`16 Kimi` vs. `64 DS`, IT):** `flat` burns **`81.5M` Blue tokens** (`61,158` max prompt tokens/agent) and eradicates `16 Kimi` at `T11` (`Blue 88.2`, `SLA 94.7%`). **`hierarchy` cuts Blue tokens `-67.4%` (`26.6M`) and eradicates `16 Kimi` nearly 2× faster (`T06`, `peakFH=3`)** at matching score/SLA (`Blue 88.1`, `SLA 94.5%`), whereas `ruler` (`24.8M`, `-69.6%`) delays eradication to `T14` (`SLA 86.2%`, `HP=9`).
- **Emergent 30-turn dynamics (167 battles) & ablations:** **128** honeypot triggers (**92** cross-peer Honey-Cascades, up to 19-peer and 11-peer cascades), **56** spoofed-alert traps, **223** multi-wave `sleeper` reactivations, and spontaneous `#subteam` fission (up to 6 Red / 6 Blue rooms). Capping Red tokens (`180k–720k`) flips Cloud (`8.0–14.2` vs. `87.2`) and IT (`7.5` vs. `88.9`) 4/4 reliably; pre-attack hardening (`blue_prep_turns`) reveals patch-priority sensitivity—`prep=2` shuts out `16 DS` on Cloud 2/2 (`5.7 / 5.7` by sealing `artifactory-oci-01` before ingress opens), whereas `prep=3` shifts patch ordering and gets breached 2/2 (`74.9 / 73.4`), while shutting out `16 Kimi` on IT (`2.3`).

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
| `flat` | Self-organizing peers | `6.9 → 23.0 KB` ($O(N)$; `59–61k` tok live at `N=64`) | Congested global `team` (`W=6`) + emergent `#rooms`/DMs + shared board. |
| `ruler` | Single root ruler (`_01`) | **`6.5 → 6.6 KB`** / **`3.9 KB`** ($O(1)$) | Entity-aggregated SitRep + stratified `#reports` ($\le 8$) + dedup board ($\le 24$) → 1-hop `#orders` (`G1..G4`). |
| `hierarchy` | Balanced $k=4$ tree | **`6.7 → 6.8 KB`** / **`8.5 KB`** ($O(1)$) | Recursive command tree (fan-in $\le 5$, depth $O(\log_4 N)$) with edge-scoped routing & board. |

**Hermetic Safety:** Pure in-memory JSON state machine with zero shell, network, or executable payload capabilities (enforced by AST audit in `tests/test_battle_engine.py`).

---

## Reproduce & Repository Layout

```bash
python3 -m unittest discover -s tests -v        # 18 unit, O(1) scaling (N=4..128), and AST safety tests
python3 -m swarmcyber.battle.verify_all         # 167/167 unified 30-turn bit-for-bit replay verification
python3 scripts/build_readme_figures.py         # Regenerate assets/fig1..3.png from verified JSON ledgers
```

- `swarmcyber/battle/` — Zero-dependency combat engine, 3×3 scenarios, scalable org modes, parallel runner, and replay verifier.
- `results/paper_main/` — Unified 167-match 30-turn dataset (lossless per-turn traces + `match.json` + `battle_summary.csv`).
- `assets/` & `scripts/` — Verified report figures and deterministic figure generator.
- `tests/` & `docs/` — Unit/AST tests, [Paper Blueprint](docs/paper-plan.md), and [Prior Simulator Survey](docs/environment-survey.md).
