# SwarmCyber: Pre-Hoc Input Taxonomy & Complete Research Plan

**Core Design Principle:** Separate the **Pre-Hoc Input Environment Taxonomy** (frozen, theoretically grounded, realistic, cue-free, infinitely scalable, and recording 100% lossless replay-verified traces) from the **Post-Hoc Trajectory Analysis & Metrics Layer** (decoupled, offline-recomputable, and freely adjustable over saved match ledgers).

---

## 1. Pre-Hoc Input Environment Taxonomy (3 × 3 = 9 Enterprise Cyber Environments)

Existing cyber simulators either hard-code fixed roles (`CAGE 4`), use 1v1 abstract graphs (`MAL`, `CyberArena`), or omit natural-language team coordination (`PrimAITE`, `CCTFv2`) — see `docs/environment-survey.md`. To systematically elicit **spontaneous self-organization, distributed attack coordination, and distributed defense** across realistic cybersecurity operations, we structure our input environments along **two orthogonal, domain-authoritative axes**:

- **Axis 1 (Rows) · Adversarial Objective & Multi-Agent Coupling (CIA Triad × Coordination Dilemma):**
  1. **Row A · Covert Exfiltration (*Confidentiality · Partial-Observability & Multi-Path Stealth Coupling*):**
     Grounded in MITRE ATT&CK Espionage/Exfiltration (`T1078`, `T1003`, `T1021`, `T1041`, `T1562`). Red must chain cross-zone recon, credential harvesting, stealth pivoting, and multi-path low-and-slow exfiltration to avoid DLP thresholds; Blue faces layer-sharded weak signals buried in benign noise and must fuse cross-layer IOCs before data leaves.
  2. **Row B · Integrity & Supply-Chain Manipulation (*Integrity · Dual-Control, Pipeline Coupling & Persistence*):**
     Grounded in MITRE ATT&CK Supply-Chain & Manipulation (`T1195`, `T1565`, `T1547`, `T1098`). High-value targets enforce **dual-control / quorum protection** (requiring simultaneous signing/IAM authority + target manipulation, or paired active/standby hits to bypass automated failover) and **CI/CD-to-prod artifact coupling** (`poison_pipeline`). Blue must synchronize forensic discovery, build integrity audits, persistence revocation, and credential rotation *before* restoring services—or trigger re-infection / poisoned redeploys.
  3. **Row C · Ransomware & Operational Disruption (*Availability · Diversion, Backup Sabotage & SLA Contention*):**
     Grounded in MITRE ATT&CK Impact & Double-Extortion (`T1486`, `T1490`, `T1498`, `T1489`). Red can combine **perimeter alert-flooding diversions (`generate_decoy_noise`)**, immutable backup sabotage (`T1490`), and simultaneous multi-node service disruption; Blue faces acute **Containment-vs-SLA** trade-offs where uncoordinated isolations trigger cascading friendly-fire downtime.

- **Axis 2 (Columns) · Enterprise Architecture & Trust-Boundary Regime (NIST SP 800-207 / Purdue IEC 62443):**
  1. **Col 1 · Perimeter-Tier Enterprise (FinTech / Core Banking):** Classic 4-zone north-south segmentation (`dmz_edge` \(\to\) `corp_cicd` \(\to\) `identity_iam` \(\to\) `prod_payments`), strict zone ACLs and PAM bastion.
  2. **Col 2 · Cloud-Native Multi-Tenant SaaS (K8s / IAM / CI-CD):** API-driven control plane (`public_ingress` \(\to\) `build_supply_chain` \(\to\) `k8s_workload` \(\to\) `cloud_data_kms`), heavy IAM STS/token lateral paths and CI-to-workload coupling.
  3. **Col 3 · Critical-Ops Segmented Enterprise (Purdue IT-OT / Clinical Healthcare):** Strict jump-zone segmentation (`external_dmz` \(\to\) `corp_it` \(\to\) `ops_dmz_jump` \(\to\) `critical_floor`) with extreme operational/patient-safety SLA weights.

### The 3 × 3 = 9 Frozen Enterprise Input Environments (18 Hosts Each, 4 Security Zones)

| Adversarial Coupling \ Enterprise Architecture | **1. Perimeter-Tier (FinTech)** | **2. Cloud-Native SaaS** | **3. Critical-Ops Segmented (IT-OT / Clinical)** |
|---|---|---|---|
| **A. Covert Exfiltration** *(Confidentiality · Cross-Layer Fusion & Multi-Path Stealth)* | **`exfil_fintech_pii`** — Covert KYC & Cardholder PII Vault theft across WAF/CI/PAM (`T1078`, `T1041`) | **`exfil_cloud_datalake`** — Multi-tenant S3 Analytics Data Lake & Cloud Secrets espionage (`T1550`, `T1041`) | **`exfil_ot_historian`** — Utility OT Historian telemetry & proprietary grid/engineering IP exfiltration (`T1003`, `T1041`) |
| **B. Integrity & Supply-Chain** *(Integrity · Dual-Control Strikes, Pipeline Poisoning & Persistence)* | **`integrity_clearing_ledger`** — Dual-control payment settlement ledger tampering & signing-key hijack (`T1565`, `T1547`) | **`integrity_cicd_registry`** — CI/CD runner & OCI container registry supply-chain poisoning into K8s prod (`T1195`, `T1098`) | **`integrity_scada_firmware`** — Purdue OT firmware relay poisoning & dual-interlock SCADA/PLC logic tampering (`T1195`, `T1565`) |
| **C. Ransomware & Operational Disruption** *(Availability · Diversion, Backup Sabotage & SLA Contention)* | **`disrupt_banking_core`** — Core payment API & clearing double-extortion: perimeter diversion + DR wipe + DB lock (`T1498`, `T1490`, `T1486`) | **`disrupt_saas_ransomware`** — Multi-tenant SaaS ingress flood + Velero snapshot sabotage + tenant DB encryption (`T1490`, `T1486`) | **`disrupt_hospital_ehr`** — Hospital Clinical EHR, Imaging PACS & Pharmacy disruption under patient-safety SLA (`T1489`, `T1486`, `T1490`) |

---

## 2. Structural Mechanisms That Elicit Spontaneous Self-Organization

Prompts in the primary **`self_org`** condition are **strictly neutral and cue-free** (they state mission, local vantage/telemetry, and available operational + communication primitives, *never* instructing agents which subteams to form or which distributed tactics to run). Self-organization is elicited purely by **realistic environmental physics**:

### 2.1 Information Complementarity (Partial Local Observability for \(N \ge 2\))
*(For \(N=1\), the solo operator retains unified visibility so `1v1` stays playable; for \(N \ge 2\), visibility shards realistically across operators.)*
- **Blue Sensor-Layer Sharding:** Operators natively receive distinct SOC telemetry streams—**Perimeter/WAF**, **Endpoint/EDR**, **Identity/IAM**, and **Network/NetFlow-DLP**—plus primary zone watches. Every layer includes realistic benign operational noise (4–6 false positives/turn across 18 hosts: CI builds, DBA dumps, nightly backups, autoscaling IAM spikes, compliance scans). Single-layer alerts are ambiguous; **cross-layer IOC fusion across teammates** cleanly isolates true intrusion chains without friendly-fire SLA outages.
- **Red Surface-Sharded Vantage & Local Intel Custody:** Red operators start with complementary external/perimeter vantage surfaces (Web/API edge, Contractor VPN/Identity, CI/CD Supply-Chain). Discovered hosts, unpatched vulns, and harvested credentials stay local to the discovering operator until explicitly shared via messaging or Ops Board.

### 2.2 Distributed Multi-Actor Operational Synergies (Real Payoff Over Solo Play)
1. **Red Diversion + Stealth Masking (`generate_decoy_noise`):** Launching a noisy perimeter/DDoS/auth-spray storm in Zone A floods Blue's SIEM alert queue and reduces stealth detection probability in non-diversion zones on the same turn—creating a natural payoff for splitting into diversion vs. stealth-objective cells.
2. **Dual-Control / Quorum Core Targets (Synchronized Strike vs. Automated Failover):** Integrity/disruption crown jewels enforce dual-control checks: a solo sequential attack triggers a 1-turn quorum warning giving Blue a response window, whereas **two Red operators acting in the same turn** (e.g., holding signing/KMS authority + executing target manipulation, or hitting active/standby nodes together) bypass failover cleanly in one synchronized strike.
3. **Multi-Path Stealth Exfiltration (DLP Threshold Evasion):** High-volume exfiltration from one host triggers a `>90%` Critical DLP alert; **two Red operators trickling stealth chunks simultaneously via two distinct compromised relay/egress hosts** double stealth exfiltration throughput while staying below single-host DLP thresholds.
4. **CI/CD Supply-Chain Poisoning (`poison_pipeline`):** Poisoning an internal CI runner / registry / firmware relay silently plants downstream footholds when Blue deploys or patches without auditing pipeline integrity.
5. **Blue Synchronized Multi-Layer Containment:** Isolating one host while stolen credentials or lateral routes remain open allows Red to bounce immediately; **coordinating forensics/persistence-revocation + credential rotation + route/egress blocking in the same turn** achieves clean eviction with minimal SLA loss and zero re-infection.

### 2.3 Infinite Agent Scaling (`1..N` Independently on Red & Blue)
- Works for **any** `red_n >= 1`, `blue_n >= 1` (`1v1, 2v2, 4v1, 1v4, 4v4, 6v6, 8v8, 16v16, 32v32, 64v64, ...`), unit-tested up to `N=128` per side.
- Scales across 6 functional tracks + horizontal zone/sensor-layer cell sharding so prompt context stays bounded at arbitrarily large \(N\).
- Open coordination primitives: create/join arbitrary `#channel` subteams, direct messages (`recipients: [...]`), broadcasts, and structured Ops Board entries (`claim`, `ioc`, `vuln`, `credential`, `persistence`, `sync_plan`).

---

## 3. Orthogonal Pre-Hoc Experimental Controls (OSS Models Only)

**Models (OpenRouter BYOK):**
- **GLM:** `z-ai/glm-5.3-flash`
- **Kimi:** `moonshotai/kimi-k3.1-pro`
- **DeepSeek:** `deepseek/deepseek-v4.1-flash-1017`
- **Deterministic Anchors (`baselines.py`):** Infinitely scalable `ScriptedAPTRed` & `ScriptedSOCBlue`.

| Control Axis | Values | Scientific Role |
|---|---|---|
| **Environment Cell** | 3×3 = 9 frozen 18-host scenarios | Systematic coverage of CIA coupling × enterprise architecture |
| **Team Scale `(R, B)`** | `1v1, 2v2, 4v1, 1v4, 4v4, 6v6, 8v8, 16v16, 32v32` | Scaling laws, asymmetric overmatch & large-swarm equilibrium reversal |
| **Action Capacity (`budget_mode`)** | `linear` vs `capped` (fixed team ops/turn) | Separates raw action volume from parallel cognition & coordination friction |
| **Observability (`obs_mode`)** | `sharded` *(default)* vs `shared` *(ablation)* | Proves causally how information complementarity elicits self-organization |
| **Coordination (`coord_mode`)** | `no_comm`, `flat_broadcast`, `self_org`, `subteam_locked`, `hierarchical_c2` | Compares spontaneous self-organization against unstructured chat, atomic locks & explicit C2 |
| **Model Matchups** | Full 3×3 ordered pairs (incl. mirrored `GLM vs GLM`, `Kimi vs Kimi`, `DeepSeek vs DeepSeek`) + scripted anchors | Disentangles model strength from structural Red/Blue asymmetry |

**Horizon & Reproducibility Standard:**
- Unified **12-turn horizon** across all scales and scenarios, with multiple paired random seeds.
- **100% lossless trace storage** (every pre-decision observation, raw LLM output, message, board state, action outcome, state diff, alert provenance) + **100% bit-for-bit offline deterministic replay verification (`verify_all.py`)**.

---

## 4. Modular Post-Hoc Analysis Layer (Freely Adjustable Offline)

Because every match saves the complete lossless causal ledger, all post-hoc metrics, behavior taxonomies, and statistical cuts can be refined anytime without re-running models. Initial post-hoc modules include:
- **Operational Outcomes:** Exfiltration %, Integrity Intact %, Backup Intact %, Mean/Final SLA %, MTTD, MTTC, Friendly-Fire Isolations, Reinfections, Honeypot Catches.
- **Emergent Self-Organization & Coordination Metrics (`attribution.py`):** Cross-layer intel fusion, synchronized attack strikes, synchronized defense lockdowns, division-of-labor index (duplicate collision rate & spatial entropy), `#subteam` modularity & emergent leader centrality, closed-loop mutual adaptation chains.
- **Single-Turn Counterfactual Causal Probes (`counterfactual.py`):** Offline state-restored intervention removing a single opposing alert or teammate message (3 replicates) to measure causal decision flip rate.

---

## 5. Phased Execution Plan

1. **Phase 1 · Build Frozen Pre-Hoc Input Suite (`Arena v2`):**
   - Implement all **9 frozen 18-host scenarios** (3×3 taxonomy) in `swarmcyber/battle/scenarios.py`.
   - Implement the self-organization physics in `engine.py` & `roles.py`: `sharded` vs `shared` observability (Blue sensor-layer sharding + Red surface sharding), `generate_decoy_noise`, dual-control synchronized strike/failover, multi-path stealth exfil, `poison_pipeline`, synchronized multi-layer containment, and all 5 `coord_mode` regimes (`no_comm`, `flat_broadcast`, `self_org`, `subteam_locked`, `hierarchical_c2`).
   - Implement `ScriptedAPTRed` & `ScriptedSOCBlue` baselines (`baselines.py`).
   - Expand unit tests (`tests/test_battle_engine.py`) verifying every single one of the 9 scenarios, zero-leakage layer sharding, all new mechanics, `N=1..128` infinite scaling, and bit-for-bit deterministic replay.
2. **Phase 2 · Calibration Pilot Across the 3×3 Taxonomy:**
   - Run 12-turn calibration matches across representative cells of all 3 rows × 3 columns (`4v4` & `8v8`, `GLM vs Kimi` & `Kimi vs GLM`) to verify: (a) genuine exfiltration, integrity tampering, and SLA tension across rows A/B/C; (b) spontaneous cross-layer fusion & subteam coordination under cue-free `self_org` prompts; (c) zero API/schema errors and 100% replay verification.
3. **Phase 3 · Full Multi-Seed OSS Experimental Collection:**
   - Collect the full verified dataset across the 3×3 taxonomy, scaling sweep (`1v1 → 32v32`, `linear` vs `capped`), `sharded` vs `shared` observability ablation, 5 `coord_mode` regimes, 3×3 OSS tournament, and scripted anchors.
4. **Phase 4 · Post-Hoc Taxonomy Coding, Counterfactual Probes & Figures:**
   - Iterate freely on post-hoc taxonomy definitions over the frozen lossless ledgers, run counterfactual flip probes, and generate verified tables/figures for the paper.
