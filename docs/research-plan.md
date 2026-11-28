# SwarmCyber: Complete Research & Engineering Plan

**Paper Scope:** *SwarmCyber* studies **live adversarial encounters between two self-organizing, infinitely scalable AI agent swarms (Red Team vs. Blue Team)** operating inside realistic enterprise cybersecurity environments designed to **structurally incentivize and elicit spontaneous self-organization, distributed attack coordination, and distributed defense** under fog-of-war, partial telemetry observability, active deception, persistence/re-infection dynamics, and Business SLA trade-offs.

---

## 1. Core Thesis & Research Questions

Prior AI cybersecurity benchmarks focus either on static single-agent tasks or fixed-seat / 1v1 RL simulators (`MAL`, `PrimAITE`, `CAGE 4`, `CyberArena`) that cannot study unbounded swarm scaling, spontaneous subteam formation, or operational SOC/IR trade-offs (see `docs/environment-survey.md`). *SwarmCyber* centers on **four tightly coupled Research Questions**:

- **RQ1 · Spontaneous Self-Organization Under Adversarial Pressure:**
  When placed in a realistic enterprise network with **information complementarity** (sharded telemetry layers & partial external vantage points) and **distributed operational synergies** (diversion + stealth exfil, dual-control compromise, multi-layer synchronized containment) under **neutral, non-prescriptive prompts**, do OSS LLM swarms spontaneously self-organize—dividing labor across zones, forming `#subteam-*` clusters, electing emergent coordinators, and executing synchronized distributed attacks and defenses?
- **RQ2 · Scaling Laws & Offense–Defense Reversal (`1v1 → 32v32`, plus asymmetric `Nv1 / 1vN` and `linear` vs. `capped` budget):**
  How does the offense–defense equilibrium shift as Red and Blue scale asymmetrically (`4v1, 1v4, 8v1, 1v8`) versus symmetrically (`1v1, 2v2, 4v4, 8v8, 16v16, 32v32`), and how much of the shift is driven by raw action volume (`linear`) versus parallel cognition and coordination friction (`capped` shared team budget)?
  *Pilot v1 signal:* Balanced `4v4` strongly favors defense (`0%` exfil vs `50%` at `1v1` and `100%` at `4v1`), **yet scaling both sides equally to `16v16` and `32v32` reverses advantage back toward Red** (weaker GLM Red surges `4x`, `6.9 → 24.0 → 27.4`) as Blue duplicate collisions explode (`10 → 44 → 75`) and erode SLA.
- **RQ3 · Emergent Self-Organization vs. Structured Command Topologies:**
  How does **spontaneous self-organization (`self_org`)** compare against:
  1. `no_comm` (isolated independent operators — causal ablation baseline),
  2. `flat_broadcast` (unstructured all-to-all broadcast only),
  3. `subteam_locked` (subteam rooms + atomic target/host claim locks preventing same-turn duplicate collisions), and
  4. `hierarchical_c2` (explicit Red Team Lead / SOC Incident Commander assigning zone/host tasking, mirroring NATO Locked Shields / enterprise CSIRT / APT operator-controller C2)?
  Can structured C2 or claim locks rescue large-swarm (`16v16 / 32v32`) defense collapse, or does C2 introduce latency bottlenecks against agile self-organizing attackers?
- **RQ4 · Causal Attribution, Counterfactual Verification & Model-vs-Role Disentanglement:**
  Can we prove—not merely correlate—**cross-layer intel fusion**, **synchronized distributed attacks**, **coordinated multi-layer defenses**, and **closed-loop mutual adaptation** using engine causal provenance *plus* **single-turn counterfactual intervention replays**, while separating **OSS model capabilities** (GLM vs. Kimi vs. DeepSeek + mirrored same-model controls + scripted anchors) from **structural Red/Blue asymmetry**?

---

## 2. Environment Design: Structurally Incentivizing Self-Organization (`Arena v2`)

A key lesson from Pilot v1 (`32/32` replay-verified matches) is that when every agent sees the same flat global view and 1 agent can solo every objective cleanly, swarms default to flat broadcasts and redundant duplication rather than genuine subteam self-organization. **Arena v2** builds four realistic cybersecurity mechanisms that **naturally incentivize spontaneous distributed coordination** without hard-coding rigid scripts or spoiling prompts:

### 2.1 Information Complementarity (Realistic Partial Observability for \(N \ge 2\))
*(For \(N=1\), the solo operator retains unified full-stack access so 1v1 remains fair and playable; for \(N \ge 2\), native visibility shards realistically across operators so cross-agent fusion creates real operational advantage!)*
- **Blue Layer-Sharded SOC Telemetry:** Enterprise telemetry naturally splits across four real SOC sensor layers—**Perimeter/WAF**, **Endpoint/EDR**, **Identity/IAM**, and **Network/NetFlow-DLP**—plus primary watch zones. Single-layer alerts blend heavily with benign operational noise (CI builds, DBA reconciliations, nightly backups, compliance scans); **only by spontaneously sharing & correlating cross-layer IOCs** (e.g., WAF anomaly + EDR shell + IAM token reuse + NetFlow spike) can Blue reliably separate real APT chains from benign alerts without friendly-fire SLA outages.
- **Red Surface-Sharded Initial Recon & Local Intel Custody:** Red operators start with complementary external/perimeter vantage surfaces (e.g., Web/API edge vs. Contractor VPN/Identity vs. CI/CD Supply-Chain), and discovered vulns, internal zone maps, and harvested credentials stay local to the discovering operator until shared via team messaging or Ops Board.

### 2.2 Synchronized Multi-Actor Synergies (Why Distributed Beats Solo!)
1. **Red Diversion + Stealth Operation (`generate_decoy_noise`):** One Red subteam can launch a loud perimeter/DDoS/auth-spray storm in Zone A (`dmz_edge`), flooding Blue's SIEM alert queue and temporarily masking stealth lateral movement or exfiltration in Zone D (`prod_payments` / `cloud_data_kms`) on the same turn—creating a natural incentive for Red to split into `#subteam-diversion` + `#subteam-objective`.
2. **Dual-Control / Quorum Crown Jewels (Synchronized Strike vs. Failover):** High-value core targets (`ledger-db-01`, `tenant-db-01`, `scada-hmi-01`, `ehr-core-01`) implement realistic dual-control / automated failover checks:
   - A solo operator attempting sequential compromise triggers a 1-turn quorum anomaly alert giving Blue time to intervene;
   - **Two Red operators coordinating in the same turn** (e.g., one holding signing/KMS/IAM authority while the second executes `tamper_or_disrupt` on the core target, or hitting paired active/standby nodes simultaneously) bypass failover cleanly in a single synchronized strike!
3. **Distributed Multi-Path Stealth Exfiltration:** Dumping multiple chunks from one host trips high-volume single-host DLP critical alerts (`>90%` detection); **coordinating two Red operators to trickle stealth chunks via two distinct compromised egress/relay hosts** doubles low-detection throughput!
4. **Blue Synchronized Multi-Layer Containment (Preventing Whack-a-Mole Escape):** Isolating Host A alone leaves stolen IAM tokens active on Host B; when multiple Blue operators coordinate in the **same turn** to revoke persistence + rotate the stolen credential + block the lateral route/egress (`synchronized_containment`), they achieve clean full eviction without cascading SLA loss or re-infection.
5. **Supply-Chain / CI Artifact Poisoning (`poison_pipeline`):** Red can poison a CI/CD or container registry host; when Blue subsequently patches or deploys without auditing build integrity, the poisoned artifact silently propagates a foothold into downstream workload hosts—requiring Blue IR + Network/SRE coordination!

### 2.3 Five Realistic 18–20 Host Enterprise Scenarios (MITRE ATT&CK v18 + NIST 800-61r3)
Expanding from 12 hosts (Pilot v1) to **18–20 hosts across 4–5 segmented zones** prevents exhaustive Turn-1/2 forensics sweeps and creates genuine triage load across a **unified 12-turn horizon at all scales**:
1. **`fintech_payment_core`** (18 hosts) — API Gateway/WAF \(\to\) Corp/CI-CD \(\to\) Identity/PAM \(\to\) Payment Clearing API, Dual-Control Settlement Ledger, Customer PII Vault, DR Snapshots.
2. **`cloud_saas_supply_chain`** (18 hosts) — Public Ingress \(\to\) Build & Container Registry (supply-chain poisoning) \(\to\) K8s Workloads & KMS \(\to\) Multi-Tenant DB, Customer Data Lake, Velero Snapshots.
3. **`enterprise_it_ot`** (18 hosts) — Purdue-model External DMZ \(\to\) Corporate AD/IT \(\to\) OT-DMZ Historian & Jump Hosts \(\to\) Dual-Interlock SCADA HMI, Substation PLC Gateway, Golden OT Backups.
4. **`healthcare_ransomware_ehr`** (18 hosts, *new*) — Patient Portal/VPN \(\to\) Clinical IT & AD \(\to\) Imaging PACS & Pharmacy Interface \(\to\) Core EHR DB & Offline Backup Vault under extreme patient-safety SLA penalties against double-extortion encryption (`T1486` + `T1490`).
5. **`multicloud_iam_espionage`** (18 hosts, *new*) — Federated Cloud SSO/IAM, Developer Git/CI, Cloud Secrets Manager, and R&D IP Vault under long-dwell ultra-stealth espionage (`T1078` + `T1550` + `T1041`).

### 2.4 Open-Ended Self-Organization Interface & Infinite Scaling (`1..N`)
- **Neutral Self-Organization Prompts (`self_org` default):** Agents receive their mission, local vantage/telemetry feed, and open coordination primitives (create/join any `#channel`, direct message any teammate, broadcast, post/read structured Team Ops Board entries including `claim`, `ioc`, `vuln`, `credential`, `persistence`, `sync_plan`). Prompts NEVER dictate a fixed subteam layout—we measure what structure emerges organically!
- **Infinite Scaling (`roles.py`, \(R \ge 1, B \ge 1\) independently):** Scales cleanly from `1v1` to `32v32`, `64v64`, `128v128+` via 6 functional tracks + horizontal zone/layer cell sharding so context length stays bounded even at massive \(N\).

---

## 3. Quantitative Self-Organization & Causal Attribution Suite

Beyond battle scores (`red_score`, `blue_score`, `exfil_pct`, `integrity_intact`, `mean_sla_pct`, `mttd_turns`, `mttc_turns`, `friendly_fire_isolations`, `reinfection_events`, `honeypot_triggers`), we extract **six programmatic self-organization & causal metrics** (`attribution.py` + `counterfactual.py`):

1. **Cross-Layer Information Fusion (`cross_layer_fusion_events`):** Operator B executes a verified action using an IOC/vuln/cred/artifact observable *only* in Operator A's distinct sensor layer or vantage point (provably impossible without communication!).
2. **Synchronized Distributed Attacks (`synchronized_attack_strikes`):** \(\ge 2\) Red operators executing coordinated diversion+exfil, dual-control strikes, or multi-path stealth exfiltration in the same turn, linked to prior team coordination.
3. **Synchronized Distributed Defenses (`synchronized_defense_lockdowns`):** \(\ge 2\) Blue operators executing complementary containment actions (e.g., cross-layer triage \(\to\) simultaneous persistence revocation + credential rotation + route block) on the same kill chain.
4. **Emergent Division-of-Labor Index (`division_of_labor_score`):** `1 - duplicate_overlap_rate` and spatial/target entropy measuring spontaneous non-overlapping coverage across teammates.
5. **Emergent Subteam & Leadership Topology (`subteam_modularity`, `leader_centrality`):** Measures spontaneous `#channel` clusters, direct-message subgroups, and emergent hub coordinators from the communication graph.
6. **Single-Turn Counterfactual Causal Flip Rate (`counterfactual.py`):** Replays sampled mutual-adaptation and handoff turns from the exact saved state while intervening to remove ONLY the causal trigger (opposing alert or teammate message), re-querying the OSS model (3 replicates) to measure the causal probability that the receiving agent changes its decision.

---

## 4. Complete Experimental Matrix (OSS Models Only)

**Model Lineup (OpenRouter BYOK):**
- **GLM:** `z-ai/glm-5.3-flash`
- **Kimi:** `moonshotai/kimi-k3.1-pro` (plus `moonshotai/kimi-k3` sensitivity check)
- **DeepSeek:** `deepseek/deepseek-v4.1-flash-1017`
- **Deterministic Anchors (`baselines.py`):** `ScriptedAPTRed` and `ScriptedSOCBlue` (infinitely scalable `1..N`, zero API cost).

| Experiment Block | Primary RQ | Configuration | Seeds × Horizon | Matches |
|---|---|---|---:|---:|
| **Exp 1 · Unified Scaling & Asymmetry Curve** | RQ1, RQ2 | `fintech_payment_core` + `cloud_saas_supply_chain`; `self_org` mode; scales `1v1, 2v2, 4v1, 1v4, 4v4, 8v8, 16v16, 32v32` (`linear`) + `8v8, 16v16` (`capped cap=4`); symmetric `GLM vs Kimi` & `Kimi vs GLM` | 3 seeds × 12T (2 seeds at `32v32`) | 56 |
| **Exp 2 · Self-Organization vs. Command Topologies** | RQ1, RQ3 | Compare `no_comm` vs `flat_broadcast` vs `self_org` vs `subteam_locked` vs `hierarchical_c2` (including asymmetric Red-topology vs Blue-topology matchups!) at `8v8` and `16v16` | 3 seeds × 12T | 60 |
| **Exp 3 · 3×3 OSS Tournament + Mirrored Controls Across 5 Scenarios** | RQ4 | All 9 ordered pairs `(GLM, Kimi, DeepSeek) × (GLM, Kimi, DeepSeek)` (incl. `GLM vs GLM`, `Kimi vs Kimi`, `DeepSeek vs DeepSeek`) at `6v6` across all **5 enterprise scenarios** | 2 seeds × 12T (core 3) + 1 seed (new 2) | 72 |
| **Exp 4 · Scripted Anchor Calibration** | RQ4 | Each OSS model (`6v6`, `16v16`) as Red vs `ScriptedSOCBlue`, and as Blue vs `ScriptedAPTRed` | 3 seeds × 12T | 36 |
| **Exp 5 · Counterfactual Causal Intervention Probes** | RQ1, RQ4 | 60 sampled cross-layer fusion, synchronized strike/defense, and mutual-adaptation events across `Exp 1–3`, intervened & re-queried (3 reps each) | 60 events × 3 reps | 180 single-turn probes |

**Hard Verification Guarantees:**
- **100% offline bit-for-bit deterministic replay verification** (`python3 -m swarmcyber.battle.verify_all`) on every match.
- **Paired bootstrap 95% confidence intervals** across matched seeds for every scaling, communication, and topology delta.
- Full token, reasoning-token, wall-clock latency, and duplicate-collision accounting.

---

## 5. Paper Outline

1. **Introduction** — Live multi-agent cyber warfare as a distinct regime from static single-agent benchmarks; why eliciting spontaneous self-organization matters; headline empirical results (spontaneous cross-layer fusion & synchronized strikes, non-monotonic `4v4 → 32v32` offense–defense reversal, large-swarm coordination collapse, and command-topology mitigation).
2. **Related Work & 20-Environment Audit** — Structured audit (`docs/environment-survey.md`) showing why prior simulators lack unbounded scaling, natural-language self-organization, noisy SOC trade-offs, and causal provenance.
3. **The SwarmCyber Enterprise Arena** — Formal specification of the 5 realistic 18–20 host scenarios, partial observability & information complementarity, synchronized attack/defense mechanics, infinite `1..N` role/zone/layer sharding, 5 command/comm regimes, and deterministic replay.
4. **Measuring Self-Organization & Causal Attribution** — Six emergent coordination metrics + single-turn counterfactual intervention protocol.
5. **Empirical Findings on Open-Weight Models (GLM, Kimi, DeepSeek)**
   - §5.1 Spontaneous Self-Organization: Emergent Subteams, Cross-Layer Fusion & Synchronized Strikes
   - §5.2 Scaling Laws & Non-Monotonic Offense–Defense Reversal (`1v1 → 32v32`, `linear` vs `capped`)
   - §5.3 Self-Organization vs. Flat Broadcast, Claim Locks & Hierarchical C2
   - §5.4 3×3 Cross-Model Tournament, Mirrored Controls, 5-Scenario Generalization & Scripted Anchors
   - §5.5 Counterfactual Causal Proofs & Annotated Battle Case Studies
6. **Implications for Autonomous Cyber Defense, Limitations & Ethics** — Architectural lessons for deploying AI SOC swarms safely without SLA self-sabotage; simulation-to-reality gap; dual-use governance.

---

## 6. Phased Execution Milestones

1. **Phase 1 · Arena v2 Implementation (Self-Organization Mechanisms + 5 Scenarios + Baselines):**
   - Implement layer-sharded Blue telemetry & surface-sharded Red vantage points (`N >= 2`), `generate_decoy_noise`, dual-control synchronized strike / failover, multi-path stealth exfil, `poison_pipeline`, and synchronized multi-layer containment.
   - Expand to 5 realistic 18-host scenarios + implement all 5 coordination modes (`no_comm`, `flat_broadcast`, `self_org`, `subteam_locked`, `hierarchical_c2`) + `ScriptedAPTRed` / `ScriptedSOCBlue`.
   - Upgrade `attribution.py` with all 6 self-organization metrics + implement `counterfactual.py`.
   - Expand `tests/test_battle_engine.py` to unit-test every new mechanism, zero-leakage layer sharding, `N=1..128` scaling, and deterministic replay.
2. **Phase 2 · Calibration Pilot (`v2`):**
   - Run 12-turn calibration matches at `1v1`, `4v4`, `8v8`, `16v16` (`GLM vs Kimi` & `Kimi vs GLM`) to verify healthy score spread (non-zero exfil & integrity impact, real SLA tension, observable spontaneous `#subteam-*` formation & cross-layer fusion).
3. **Phase 3 · Full Verified Matrix (`Exp 1–4`):**
   - Execute all 224 multi-seed battles across GLM, Kimi, DeepSeek, and scripted baselines with atomic checkpointing and `100%` `verify_all.py` replay verification.
4. **Phase 4 · Counterfactual Intervention Audit (`Exp 5`) & Analysis Pipeline:**
   - Run 180 counterfactual probes, compute paired bootstrap 95% CIs, and generate publication-ready tables & figures directly from verified JSON ledgers.
5. **Phase 5 · Paper Manuscript & Reproducibility Release:**
   - Draft LaTeX paper sections grounded strictly in verified ledger numbers and finalize clean zero-dependency open-source artifact.
