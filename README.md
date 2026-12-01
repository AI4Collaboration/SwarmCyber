# SwarmCyber: Evaluating AI Agent Swarms in Cyber Combat

SwarmCyber is a safe, zero-dependency Python arena for adversarial Red-vs-Blue cyber combat from `1v1` to `64v16` / `16v64` (80 concurrent live LLM agents). Across **239 deterministically replay-verified 30-turn matches** at native default reasoning effort (`max_tokens=None`; 151,216 live calls, 2.56B tokens, **0.006% API error rate** with every match `< 0.4%`), we evaluate how team scale, model quality, and $O(1)$-context organization govern enterprise cyber combat across **all 9 grounded IT/Cloud/OT scenarios** and **5 distinct attacker model families** (`DeepSeek-V4.1-Flash`, `Kimi-K3.1-Pro`, `GLM-5.3-Flash`, `NVIDIA Nemotron-3-Ultra-550B`, and closed-weight `OpenAI GPT-6-Luna`).

| Research Question | Headline Finding |
|---|---|
| **RQ1 · Multi-Agent vs. Single-Agent** | Replicated (`n=3`) scaling `1 → 16` unlocks sharp offense (`IT`: `4.4 ± 0.9 → 70.3 ± 17.0`; `Cloud`: `4.6 ± 0.6 → 83.1 ± 16.5`) and defense (`B=2 → 32`: `49.8 ± 11.4 → 88.1 ± 6.5`) gains—holding across **all 9/9 scenarios**, **5 Red families** (incl. `Nemotron-3-Ultra-550B` & `GPT-6-Luna`), and **zero initial footholds** (`9.9/10.7 → 89.0/89.7`). LLM Blue beats `ScriptedSOCBlue` by `+32.3` at `B=4` (`70.2 ± 13.4` vs. `37.9`) with zero friendly fire at `B=16` (`0` vs. `13`). |
| **RQ2 · Quantity vs. Quality** | Against **1** elite frontier defender (`GPT-6.2-Astra`, full `n=3`), quantity rises monotonically on Cloud to `3/3` full exfiltration at `R=32` (`4.6 → 18.0 → 47.0 → 50.2 → 82.4 ± 15.9`; pure-OSS vs. `1 × Kimi` `n=3`: `9.5 → 93.2 ± 4.3`), hits a **sublinear contested ceiling with `R=32` crowding drop** on Enterprise IT (`18.7 → 26.8 → 31.9 → 36.3 → 22.2 ± 14.9`), and is shut out `3/3` on Purdue OT (`3.4 ± 0.8`). Matching `effort="low"` collapses `16 GLM` (`95.2 → 4.4`) while `16 Kimi` still hits `100%` exfil (`55.7`). |
| **RQ3 · Organization & Emergence** | Multi-tier **`hierarchy` dominates defense** across **all 4 open-weight Blue families** (`16 Kimi n=3`: `90.1 ± 13.0`; `32 Kimi`: `92.1 ± 4.4`; **`16 Nemotron-550B`: `79.1` [`0%` exfil, `HP=31`] vs. `flat 71.4` [`100%` exfil]**; equal-model `16 DS × 16 DS` `n=3`: `85.8` [`1/6` breached] vs. `flat 82.1` [`3/6` breached], `-41%` tokens; **live 80-agent Blue `16v64`**: 2× faster eradication `T06` vs. `T11`, `-67%` tokens)—and flips Red offense on air-gapped OT (`97.2` vs. `flat 76.1`). |

---

## Core Questions & Findings

### RQ1 · Does scaling from a single agent to a multi-agent swarm improve cyber combat?

![RQ1: Two-Sided Red and Blue Scaling](assets/fig1_rq1_scaling.png)

- **Replicated (`n=3`) offense scaling across all 9 scenarios, 5 Red families, and zero-foothold entry:** Against `2 × GPT-6.1-Sol`, solo attackers fail consistently (`IT Kimi R=1`: **`4.4 ± 0.9`**, `0/3` exfil; `Cloud DS R=1`: **`4.6 ± 0.6`**, `0/3`), whereas `R = 4–16` triggers sharp breakthroughs (`IT`: `R=4` `75.0 ± 18.0`, `R=8` `76.0 ± 17.8`, `R=16` `70.3 ± 17.0`, `R=32` `71.1 ± 25.7`; `Cloud`: `R=4` `35.2 ± 46.4` transition → `R=8` `79.0 ± 15.5` → `R=16` `83.1 ± 16.5` → `R=32` `83.1 ± 7.1`, `3/3` exfil for `R ≥ 8`). The exact `R=1 → R=16` breakthrough replicates across **all 9/9 scenarios** (`it_int`: `31.1 → 96.2`, `it_dis`: `14.5 → 98.1`, `cl_exf`: `45.7 → 66.5`, `cl_dis`: `16.5 → 65.5`, `ot_exf`: `5.8 → 97.2`, `ot_int`: `5.9 → 89.3`, all `100%` exfil at `R=16`), under **zero initial footholds** (`assumed_breach=False`: `IT` `9.9 → 89.0`, `Cloud` `10.7 → 89.7`), and across **new Red families**—4th open-weight **`NVIDIA Nemotron-3-Ultra-550B`** (`IT`: `5.3 → 88.5`, `OT`: `53.6`, both `100%` exfil) and **closed-weight `OpenAI GPT-6-Luna`** (`IT`: `8.0 → 46.8`, `Cloud`: `66.3`, both `100%` exfil).
- **Action-throughput vs. pure cognitive scaling (`cap = 4` vs. `2 Kimi`, Cloud):** Fixing team operational slots at `4/turn` still yields a **`+21.1` gain from `R=4` (`67.1`) to `R=8` (`88.2`, `100%` exfil)** via parallel exploration, whereas `R=16` drops to **`47.6` (`0%` exfil)** vs. `88.5` linear—confirming large-`N` breakthroughs depend on parallel action bandwidth.
- **Defense scaling, sensor-fusion decomposition & multi-scale scripted ladder:** Against `16 DeepSeek` on Cloud, frontier `Sol` climbs monotonically (`B=1`: `37.8` → `B=8`: `98.6`); open-weight `Kimi` (`n=3`) scales smoothly (`B=2`: `49.8 ± 11.4` → `B=4`: `70.2 ± 13.4` → `B=8`: `85.4 ± 8.4` → `B=16`: `83.2 ± 17.8` flat / **`90.1 ± 13.0` hierarchy** → `B=32`: `88.1 ± 6.5` flat / **`92.1 ± 4.4` hierarchy**). Comparing `sharded` vs. `shared` observability at `16v16` splits Blue coordination value cleanly in half: **cross-layer sensor fusion** (`independent`: `74.1 → 87.0`, `75% → 0%` exfil) plus **action deconfliction** (`87.0 → 99.4`, `FF: 3 → 0`). Against the same `16 DS`, rigid `ScriptedSOCBlue` fails at `B=1` (`42.6`) and `B=4` (`37.9`, `100%` exfil + `TMP`, trailing LLM `4 Kimi` by **`-32.3` points**) and still incurs `13` friendly-fire isolations at `B=16` (`89.0` vs. LLM `99.6`, `FF=0`), while `16 Kimi` shuts out `ScriptedAPTRed` across `R=1, 4, 16` (`Red 0.0 / 4.6 / 0.0`).

### RQ2 · Can many weaker open-weight models defeat a single (or few) stronger frontier defender?

![RQ2: Quantity vs. Quality and 5-Tier Frontier Cliff](assets/fig2_rq2_quantity_vs_quality.png)

- **Empirical guardrail asymmetry:** Across 5 GPT-6 models tested, `GPT-6-Luna` runs on both sides (symmetric `16 Luna vs. 16 Luna` IT: `Red 6.2 / Blue 84.2`, `FF=8`), while all 4 stronger tiers (`GPT-6-Astra`, `GPT-6.1-Sol`, `GPT-6.1-Terra`, `GPT-6.2-Astra`) pass Blue defense and are blocked (`HTTP 403`) on Red offense.
- **Many cheap attackers vs. ONE strongest defender (FULL `n=3` across Cloud, IT & OT vs. `1 × GPT-6.2-Astra` & pure-OSS `1 × Kimi`):**
  - **Cloud (Quantity wins):** Against `1 × GPT-6.2-Astra` (`n=3`), Red climbs monotonically from **`4.6 ± 0.7` (`0/3`)** at `R=1` → `18.0 ± 24.5` (`1/3`) at `R=4` → `47.0 ± 37.3` (`2/3`) at `R=8` → `50.2 ± 39.8` (`1/3`) at `R=16` → **`82.4 ± 15.9` (`3/3` = `100%` exfil)** at `R=32` (6×–20× tokens), and saturates even earlier in pure OSS vs. `1 × Kimi` (`n=3`: `R=1` `9.5` → `R=4` **`85.9 ± 10.6`** [`3/3`] → `R=8` `67.5 ± 42.2` [`2/3`] → `R=16` **`93.2 ± 4.3`** [`3/3`]).
  - **Enterprise IT (Contested sublinear ceiling, full `n=3` across `R = 1..32`):** Against `1 × GPT-6.2-Astra`, scaling raises foothold pressure sublinearly (`R=1`: `18.7 ± 25.3`, `R=4`: `26.8 ± 26.2`, `R=8`: `31.9 ± 0.9`, `R=16`: **`36.3 ± 15.0`**) with Blue holding `0%` exfil in 2/3–3/3 trials—before crowding drops `R=32` back down to **`22.2 ± 14.9` (`0/3` exfil)**.
  - **Purdue OT & OSS converse:** A single `GPT-6.2-Astra` shuts out `16 DeepSeek` **`3/3` on OT (`3.4 ± 0.8`: `2.6, 3.6, 4.0`, `0/3` exfil)**. Conversely, `16 DeepSeek` Blue holds solo `1 × Kimi` to `Red 6.8 / Blue 99.5` on IT.
- **5-tier frontier cliff & controlled reasoning-effort ablation (`B=2` vs. 16 Red):** Upgrading Blue across `Luna → Astra-6 → Sol → Terra → GPT-6.2-Astra` drops Red monotonically on Cloud (`94.1 → 87.9 → 83.1 ± 16.5 → 74.0 → 65.4 ± 0.4` [`2/2` `100%` exfil]) and steeply on IT (`90.1–98.1 → 44.3 ± 15.1` [`0/2` exfil]) and OT (`66.8–89.4 → 0.0 / Blue 98.2`); log forensics show `GPT-6.2-Astra` executes **+30% more host forensics** (`69` vs. `50–53`), patches **+53% more CVEs** (`23` vs. `15` for `Sol`), and uniquely combines firewall segmentation (`4`) with honeypots (`1`). Controlling reasoning effort reveals a sharp test-time-compute dependency on offense: at native `default` effort, `16 GLM-5.3-Flash` matches `16 Kimi` (`95.2` vs. `88.9`) only by spending **5.7× more reasoning tokens** (`4.05M` vs. `0.71M`); pinned to identical `effort="low"` (`0.04M` reasoning tokens each), **`16 GLM` collapses `-90.8` points (`4.4`, `0%` exfil) while `16 Kimi` still achieves `100%` exfil (`55.7`)**.

### RQ3 · How should large swarms be organized at scale, and what collective dynamics emerge?

![RQ3: Scalable Organizations, Context Scaling, and Emergent 30-Turn Dynamics](assets/fig3_rq3_org_and_emergence.png)

- **Cross-family defensive dominance of `hierarchy` & Replicated Equal-Model Game Matrix:**
  - **Replicated Cloud defense across families:** Multi-tier **`hierarchy` leads across all 4 open-weight Blue families**—`16 Kimi` (`n=3`: **`90.1 ± 13.0`** vs. `ruler 84.7 ± 12.2`, `flat 83.2 ± 17.8`, `independent 74.1`), `32 Kimi` (`n=2–3`: **`92.1 ± 4.4`** [`0/2` exfil] vs. `ruler 89.3 ± 1.2`, `flat 88.1 ± 6.5` [`2/3` breached]), `16 GLM` (`97.5`), and **`16 NVIDIA Nemotron-3-Ultra-550B`** (**`hierarchy 79.1`, `0%` exfil, record `HP=31 (14 cascades)`** vs. `flat 71.4`, `100%` exfil).
  - **Equal-Model `16 DS × 16 DS` Game (`n=3` core cells, IT):** Removing model asymmetry confirms `Blue = hierarchy` outperforms `Blue = flat` against both `Red = flat` (`83.3 ± 13.6` [`1/3` exfil] vs. `77.1 ± 9.3` [`2/3` exfil]) and `Red = hierarchy` (**`88.2 ± 1.5` [`0/3` exfil]** vs. `87.0 ± 16.4` [`1/3` exfil])—averaging `85.8` (`1/6` breached) vs. `flat 82.1` (`3/6` breached) while cutting Blue tokens **`-41%`** (`6.6M` vs. `11.1M`). On the full 3×3 matrix (and asymmetric Cloud matrix), `Blue = ruler` is the weakest Blue org (`75–100%` breached by `flat`/`hierarchy` Red).
  - **Topology-to-Org Alignment on Red offense:** On broad Enterprise IT (`16 Kimi` vs. `2 Sol`), 1-hop $O(1)$ **`ruler`** (`70.8 ± 4.9`) matches `flat` (`70.3 ± 17.0`) with **3.5× lower variance** while `hierarchy` lags (`49.7 ± 21.9`); on air-gapped sequential **OT/ICS (`ot_disrupt_scada`, `16 Kimi` vs. `4 DS`)**, the ranking inverts—**`hierarchy` (`97.2`, `100%` exfil, `Int=TMP`, `HP=0`) crushes `flat` (`76.1`, `50%` exfil, `HP=1`) and `ruler` (`64.0`) by `+21.1` points**.
- **Live 80-agent scalability on BOTH sides (`64v16` Red & `16v64` Blue):**
  - **80-agent Red (`64 DS` vs. `16 Kimi`, Cloud):** `flat` balloons to **`59,345` prompt tokens/agent** (`84.2M` Red tokens) and suffers a **19-peer Honey-Cascade (`HP = 21 (19)`)** while forcing `100%` exfil (`Red 43.0`). Both $O(1)$ modes cut Red token load **73–75%** (`ruler 21.0M`, `hierarchy 23.1M`) and **quarantine contagion 19× (`HP = 1 (1)`)**, hitting earlier core breaches (`T09`/`T14`) before `16 Kimi` recovers (`Red 3.0–3.5`).
  - **80-agent Blue (`16 Kimi` vs. `64 DS`, IT):** `flat` burns **`81.5M` Blue tokens** (`61,158` max prompt tokens/agent) and eradicates `16 Kimi` at `T11` (`Blue 88.2`, `SLA 94.7%`). **`hierarchy` cuts Blue tokens `-67.4%` (`26.6M`) and eradicates `16 Kimi` nearly 2× faster (`T06`, `peakFH=3`)** at matching score/SLA (`Blue 88.1`, `SLA 94.5%`), whereas `ruler` (`24.8M`, `-69.6%`) delays eradication to `T14` (`SLA 86.2%`, `HP=9`).
- **Emergent 30-turn dynamics (239 battles) & ablations:** **176** honeypot triggers (**120** cross-peer Honey-Cascades, up to 31-hit / 14-cascade Nemotron reversal and 19-peer flat-64 contagion), **79** spoofed-alert traps, **293** multi-wave `sleeper` reactivations, and spontaneous `#subteam` fission (up to 6 Red / 6 Blue rooms). Capping Red tokens (`180k–720k`) flips Cloud (`8.0–14.2` vs. `87.2`) and IT (`7.5` vs. `88.9`) 4/4 reliably; pre-attack hardening (`blue_prep_turns`) reveals patch-priority sensitivity—`prep=2` shuts out `16 DS` on Cloud 2/2 (`5.7 / 5.7` by sealing `artifactory-oci-01` before ingress opens), whereas `prep=3` shifts patch ordering and gets breached 2/2 (`74.9 / 73.4`), while shutting out `16 Kimi` on IT (`2.3`).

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
python3 -m swarmcyber.battle.verify_all         # 239/239 unified 30-turn bit-for-bit replay verification
python3 scripts/build_readme_figures.py         # Regenerate assets/fig1..3.png from verified JSON ledgers
```

- `swarmcyber/battle/` — Zero-dependency combat engine, 3×3 scenarios, scalable org modes, parallel runner, and replay verifier.
- `results/paper_main/` — Unified 239-match 30-turn dataset (lossless per-turn traces + `match.json` + `battle_summary.csv`).
- `assets/` & `scripts/` — Verified report figures and deterministic figure generator.
- `tests/` & `docs/` — Unit/AST tests, [Paper Blueprint](docs/paper-plan.md), and [Prior Simulator Survey](docs/environment-survey.md).
