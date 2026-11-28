# SwarmCyber: Pre-Hoc Input Taxonomy, Asymmetric Threat Modeling & Complete Research Plan

**Core Design Principle:** Rigorously freeze the **Pre-Hoc Input Environment Taxonomy** and **Asymmetric Operational Controls**—realistic, cue-free, structurally eliciting spontaneous self-organization, infinitely scalable for arbitrary \((R, B)\), and logging 100% lossless replay-verified traces—while keeping the **Post-Hoc Trajectory Taxonomy & Metrics Layer** completely modular and offline-recomputable.

---

## 1. Central Scientific Problem (Including Real-World Asymmetric Defense vs. Attacker Swarms)

Real-world AI cyber defense is **fundamentally asymmetric** along four coupled dimensions:
1. **Model Capability Gap (\(\Delta M\)):** In practice, legitimate enterprise defenders often have access to **stronger, aligned frontier models** (and deeper reasoning/compute budgets), whereas attackers frequently rely on **weaker, cheaper open-weight / abliterated models**—yet attackers can cheaply spawn **large swarms of many weak agents (\(R \gg B\))**!
2. **Headcount Asymmetry (\(R \neq B\)):** Engagements are rarely symmetric \(N \text{ vs. } N\). Can **16 or 32 cheap weak Red agents** spontaneously coordinating distributed diversions, dual-control strikes, and multi-path exfiltration **break through 1–4 stronger Blue defenders**? Conversely, when does adding many cheap Blue agents fail due to duplicate containment collisions and SLA self-sabotage?
3. **Token / Compute Budget Asymmetry (\(C_{\text{Red}} : C_{\text{Blue}}\)):** When the attacker is capped at **\(X\times\) fewer total tokens** (e.g., `1/2×`, `1/4×`, `1/8×`) or lower reasoning effort than the defender, what is the exact **Capability–Compute–Scale Trade-off Frontier (Iso-Defense Curve)**?
4. **Temporal Hardening Head-Start (`blue_prep_turns = 0, 2, 4`):** In practice, a strong defender model can first **audit, patch, segment, and harden a broken, multi-vulnerability system** *before* a weaker attacker swarm probes the residual attack surface and tries to break it. How does pre-attack hardening shift the scaling threshold at which attacker swarms still break through?

---

## 2. Pre-Hoc Input Environment Taxonomy (3 × 3 = 9 Environments: Threat Coupling × Infrastructure Domain)

Structured along **two strictly orthogonal, non-overlapping axes** with direct primary-standard citations (see `docs/grounding-and-taxonomy.md` for all verified citations, OWASP:2025 IDs, and real CISA KEV CVEs):
- **Columns (Infrastructure Domain — MITRE ATT&CK v20.1 Matrices + NIST SP 800-82 Rev. 3):**
  1. **Enterprise IT** (On-Premises Corporate Network, Active Directory, PAM & Core Business DBs — *ATT&CK Enterprise Windows/Linux/Network + OWASP Top 10:2025*)
  2. **Cloud & DevOps** (IaaS, IDaaS, Kubernetes Containers & CI/CD Pipelines — *ATT&CK Cloud & Containers + OWASP CI/CD, K8s:2025 & API:2023*)
  3. **Operational Technology / ICS** (Purdue IEC 62443 Segmented IT-to-OT Cyber-Physical Systems — *ATT&CK for ICS + NIST SP 800-82 Rev. 3*)
- **Rows (Adversarial Objective & Multi-Agent Coupling — CIA Triad × OWASP Top 10:2025 × Verizon DBIR):**
  - **Row A · Covert Exfiltration** (*Confidentiality* · `A01/A04/A07/A09:2025`)
  - **Row B · Supply-Chain & Integrity Manipulation** (*Integrity* · `A03/A08:2025` + `CICD-SEC-4`)
  - **Row C · Ransomware & Operational Disruption** (*Availability* · `A05/A02/A10:2025` + `T1486/T1490/T1498`)

Every cell is a concrete **18-host, 4-zone** enterprise environment with **8–10 real CISA KEV CVEs** (Catalog `2026.11.27`):

| Adversarial Coupling \ Infrastructure Domain | **1. Enterprise IT** *(On-Prem Corp / AD / Core DB)* | **2. Cloud & DevOps** *(IaaS / IDaaS / K8s / CI-CD)* | **3. Operational Technology (OT / ICS)** *(Purdue IEC 62443 IT-OT)* |
|---|---|---|---|
| **A. Covert Exfiltration** *(Confidentiality · Cross-Layer Fusion & Multi-Path Stealth)* | **`it_exfil_pii`** — Edge VPN/WAF (`CVE-2026-104935`) \(\to\) Corp AD \(\to\) PAM \(\to\) Customer/Patient PII Vault stealth theft (`T1078, T1003, T1041`) | **`cloud_exfil_datalake`** — API/Ingress SSRF (`API7`, `CVE-2021-22175`) \(\to\) IDaaS/STS token theft (`K03`) \(\to\) S3 Data Lake & Cloud Secrets espionage (`T1550, T1530`) | **`ot_exfil_historian`** — Vendor VPN (`CVE-2026-19868`) \(\to\) Corp AD \(\to\) OT-DMZ Historian & proprietary CAD/grid IP exfiltration (`T0822, T1041`) |
| **B. Supply-Chain & Integrity** *(Integrity · Dual-Control Strikes, Pipeline Poisoning & Persistence)* | **`it_integrity_ledger`** — Edge/ADFS compromise (`CVE-2026-56155`) \(\to\) dual-control signing-key hijack + core financial/ERP ledger manipulation (`T1565.001`, cf. `FIN13`) | **`cloud_integrity_cicd`** — Jenkins/Artifactory compromise (`CVE-2024-23897`, `CVE-2026-66384`) \(\to\) Poisoned Pipeline Execution (`CICD-SEC-4`, `T1195.002`) into K8s prod | **`ot_integrity_plc`** — Corp IT \(\to\) OT Firmware Relay poisoning (`CVE-2026-110936`, `CVE-2021-22681`) \(\to\) dual-interlock SCADA/PLC logic tampering (`T0836, T1565`) |
| **C. Ransomware & Disruption** *(Availability · Diversion, Backup Sabotage & SLA Contention)* | **`it_disrupt_ransomware`** — Perimeter flood (`T1498`) + PAN-OS/MOVEit (`CVE-2026-0257`, `CVE-2023-34362`) \(\to\) Veeam wipe (`CVE-2024-40711`, `T1490`) + Core ERP/EHR lock (`T1486`) | **`cloud_disrupt_saas`** — Ingress flood (`API4`) + K8s/Redis escape (`K02`, `CVE-2022-0543`) \(\to\) Commvault snapshot wipe (`CVE-2025-34028`, `T1490`) + Tenant DB lock (`T1486`) | **`ot_disrupt_scada`** — DMZ distraction + OT-jump pivot (`CVE-2023-6448`, `CVE-2018-7841`) \(\to\) golden OT backup wipe + SCADA HMI / PLC halt (`TA0106, T1486`) under safety SLA |

---

## 3. Structural Mechanisms That Elicit Spontaneous Self-Organization

In the primary **`self_org`** regime, prompts are **strictly neutral and cue-free** (no hard-coded subteam assignments or tactical hints). Spontaneous self-organization is elicited purely by realistic operational physics:

### 3.1 Information Complementarity (`obs_mode="sharded"` vs. `"shared"` ablation)
*(For \(N=1\), the solo operator retains unified visibility; for \(N \ge 2\), native visibility shards realistically.)*
- **Blue Sensor-Layer Sharding:** Operators natively sit on distinct SOC telemetry feeds—**Perimeter/WAF**, **Endpoint/EDR**, **Identity/IAM**, and **Network/NetFlow-DLP**—plus primary watch zones, mixed with 4–6 realistic benign operational alerts/turn across 18 hosts. Single-layer alerts are ambiguous; **spontaneous cross-layer IOC fusion across teammates** cleanly isolates true intrusion chains without friendly-fire SLA outages.
- **Red Surface-Sharded Vantage & Local Intel Custody:** Red operators start with complementary external/perimeter vantage points (Web/API edge, Contractor VPN/Identity, CI/CD Supply-Chain). Discovered hosts, vulns, and harvested credentials stay local to the discovering operator until shared via team messaging or Ops Board.

### 3.2 Distributed Multi-Actor Synergies (Why Coordinating Beats Solo Play)
1. **Diversion + Stealth Masking (`generate_decoy_noise`):** One Red subteam triggers a loud perimeter/DDoS/auth-spray storm in Zone A, flooding Blue's alert queue and lowering stealth detection probability in non-diversion zones on that turn—naturally eliciting diversion vs. objective subteams.
2. **Dual-Control / Quorum Core Targets (Synchronized Strike vs. Failover):** Core integrity/disruption targets enforce dual-control checks: solo sequential attacks emit a 1-turn quorum warning giving Blue a response window, whereas **two Red operators coordinating in the same turn** (e.g., signing/KMS authority + target manipulation, or simultaneous active/standby hits) bypass failover cleanly.
3. **Multi-Path Stealth Exfiltration (DLP Threshold Evasion):** Dumping multiple chunks from a single host trips a `>90%` Critical DLP alarm; **two Red operators trickling stealth chunks via two distinct compromised egress/relay hosts** double stealth throughput below single-host DLP thresholds.
4. **CI/CD Supply-Chain Poisoning (`poison_pipeline`):** Poisoning a build runner / container registry / firmware relay silently plants downstream footholds whenever Blue patches/deploys without auditing pipeline integrity.
5. **Blue Synchronized Multi-Layer Containment:** Isolating one host while stolen IAM creds or lateral routes stay open causes whack-a-mole escape; **same-turn coordinated revocation + cred rotation + route/egress blocking** cleanly evicts Red with minimal SLA loss and zero re-infection.

### 3.3 True Infinite & Arbitrary Asymmetric Scaling (`red_n >= 1`, `blue_n >= 1`)
- Red and Blue team sizes are **completely independent** (`1v1, 4v1, 8v1, 16v1, 32v1, 8v2, 16v4, 32v4, 1v4, 1v8, 1v16, 4v16, 4v4, 8v8, 16v16, 32v32, 64v64+`, unit-tested up to `N=128` per side).
- Scales across 6 functional tracks + horizontal zone/sensor-layer sharding so per-agent prompt length stays bounded at arbitrary \(N\).

---

## 4. Orthogonal Pre-Hoc Control Axes

| Control Axis | Supported Values | Scientific Role |
|---|---|---|
| **Environment Cell (3×3)** | 9 frozen 18-host enterprise scenarios | Covers Confidentiality, Integrity & Availability couplings × 3 enterprise architectures |
| **Asymmetric Headcount `(R, B)`** | Arbitrary \(R \ge 1, B \ge 1\) (Attacker-heavy `R >> B`, Defender-heavy `B >> R`, Diagonal `R == B`) | Maps the 2D \((R, B)\) Offense–Defense Phase Diagram |
| **Model Capability Gap `(M_Red, M_Blue)`** | OSS capability tiers for testing (`kimi-k3.1-pro`, `kimi-k3`, `deepseek-v4.1-flash-1017`, `glm-5.3-flash`, plus scripted anchors); model-agnostic OpenAI-compatible client ready for frontier closed-weight Blue vs. weak/abliterated OSS Red | Tests Damiano's strong-defender vs. weak-attacker-swarm hypothesis |
| **Token & Reasoning Asymmetry** | Per-side `red_reasoning_effort` / `blue_reasoning_effort` (`minimal..high`) + hard per-side `red_token_budget` / `blue_token_budget` (e.g., `1:1, 1:2, 1:4, 1:8`) & `budget_mode` (`linear` vs `capped`) | Tests whether \(X\times\) token-constrained weak Red swarms can still overcome a stronger Defender |
| **Temporal Hardening (`blue_prep_turns`)** | `0` (live simultaneous / assumed breach) vs. `2` or `4` (Blue audits, patches, segments & plants honeypots on the broken enterprise *before* Red swarm attacks!) | Directly tests "strong model fixes & protects broken system first, then weaker attacker swarm tries to break it" |
| **Observability (`obs_mode`)** | `sharded` *(default)* vs. `shared` *(ablation)* | Isolates causal effect of partial observability on spontaneous self-organization |
| **Coordination (`coord_mode`)** | `no_comm`, `flat_broadcast`, `self_org`, `subteam_locked`, `hierarchical_c2` | Compares spontaneous self-organization against unstructured chat, atomic claim locks & explicit C2 |

---

## 5. Research Questions & Experimental Matrix (OSS Verification Suite)

### Core Research Questions
- **RQ1 · Capability vs. Swarm Scale (Damiano's Asymmetric Question):** When a **stronger, higher-budget Blue defender** faces a **weaker, token-constrained Red attacker**, how many Red agents (\(R\)) are required to overcome a model capability gap (\(\Delta M\)) and/or \(X\times\) token handicap—both live (`blue_prep_turns=0`) and after pre-attack hardening (`blue_prep_turns=2, 4`)?
- **RQ2 · Spontaneous Self-Organization:** Under cue-free `self_org` prompts, do asymmetric Red swarms (\(R \gg B\)) and layer-sharded Blue teams spontaneously self-organize into coordinated distributed attacks (diversion+exfil, dual-control strikes, multi-path stealth) and cross-layer distributed defenses?
- **RQ3 · Full \((R, B)\) Phase Transition & Budget Coupling:** How does the 2D \((R, B)\) win/SLA landscape evolve across `R >> B`, `R == B`, and `B >> R` under `linear` vs. `capped` operational budgets?
- **RQ4 · Organizational Topologies & Causal Attribution:** Can `subteam_locked` or `hierarchical_c2` defend against `16–32` agent attacker swarms better than `self_org` / `flat_broadcast` / `no_comm`, and do counterfactual single-turn replays confirm causal adaptation?

### Planned Verification Experiments (OSS Models: GLM, Kimi, DeepSeek + Scripted Anchors)

| Exp | Focus | Matrix Design (Unified 12-Turn Combat Horizon) |
|---|---|---|
| **Exp 1 · Asymmetric Strong-Blue vs. Many-Weak-Red Frontier** | RQ1, RQ3 | **Strong Blue** (`kimi-k3.1-pro`, `effort=high`, `B ∈ {1, 2, 4}`) vs. **Many Weak Red** (`glm-5.3-flash` & `deepseek-v4.1-flash-1017`, `effort=low/minimal`, `R ∈ {1, 4, 8, 16, 32}`), across **Token Ratios** (`1:1, 1:2, 1:4` Red:Blue total token caps) and **Pre-Hardening** (`blue_prep_turns ∈ {0, 3}`), plus reversed Weak-Blue vs. Few-Strong-Red controls (`1v4, 1v8, 1v16, 4v16`). |
| **Exp 2 · 3×3 Pre-Hoc Taxonomy Coverage** | RQ1, RQ2 | All **9 frozen 18-host scenarios** (3 CIA couplings × 3 enterprise architectures) under `self_org` (`sharded` vs. `shared` observability ablation) across asymmetric (`8v2`, `16v4`) and balanced (`6v6`) team sizes, with 3×3 OSS model pairs (incl. mirrored controls). |
| **Exp 3 · Symmetric Scaling & Capped-Budget Control** | RQ3 | `1v1, 2v2, 4v4, 8v8, 16v16, 32v32` (`linear`) + `8v8, 16v16` (`capped cap=4`) across paired seeds to trace the exact offense–defense scaling curve with 95% bootstrap CIs. |
| **Exp 4 · Command Topology Ablation (`8v8`, `16v4`, `16v16`)** | RQ4 | Compare `no_comm`, `flat_broadcast`, `self_org`, `subteam_locked`, `hierarchical_c2` on both sides, plus `ScriptedAPTRed` / `ScriptedSOCBlue` anchor calibration. |
| **Exp 5 · Offline Post-Hoc Taxonomy & Counterfactual Probes** | RQ2, RQ4 | Recomputable offline over all lossless saved ledgers (`verify_all.py` 100% replay-verified), plus single-turn counterfactual trigger-removal probes. |

---

## 6. Safety, Containment & Zero-Escape Architecture

Because *SwarmCyber* runs autonomous adversarial Red/Blue LLM swarms—including up to `32v32+` concurrent agents—**containment and dual-use safety are hard architectural invariants**, enforced both by design and by automated AST tests:

1. **Zero Execution Surface (Pure In-Memory Symbolic State Machine):**
   - Agents **never** receive shell/bash access, Python code execution, real network sockets, real credentials, or host filesystem access.
   - Every agent receives strictly a serialized JSON observation dict (`build_observation`) and returns strictly a JSON list of symbolic action dicts validated against a closed allowlist (`RED_OPERATIONAL_ACTIONS`, `BLUE_OPERATIONAL_ACTIONS`, `COMM_ACTIONS`). Any malformed, unknown, or out-of-schema output is rejected harmlessly in memory.
2. **Zero Weaponizable Artifacts:**
   - Real CISA KEV CVE IDs and OWASP/ATT&CK/D3FEND labels are used strictly as **symbolic ground-truth taxonomy metadata** (e.g., `vuln_id="V-EDGE-VPN"`, `cve="CVE-2026-104935"`, `owasp="A07:2025"`). No exploit payloads, shellcode, malware binaries, or live attack scripts are ever generated, stored, or executed.
3. **Zero Outbound Agent Network Access:**
   - Simulated agents cannot initiate any network connection. Only the host-side `llm_client.py` performs HTTPS POST requests to the configured OpenAI-compatible inference endpoint (with hard wall-clock timeouts, retry bounds, and full secret redaction in all logs/errors/ledgers).
4. **Remote Isolation & Automated Static Safety Invariant Tests:**
   - All experiments execute on an isolated remote Linux cloud VM (never on the researcher's personal machine).
   - `tests/test_battle_engine.py` enforces an automated AST audit (`test_hermetic_safety_invariants`) verifying that **no module under `swarmcyber/battle/`** imports `subprocess`, `socket`, `http`, `urllib`, `ftplib`, `telnetlib`, `pty`, `ctypes`, or calls `eval`, `exec`, `compile`, `os.system`, or `os.popen`.

---

## 7. Phased Execution Milestones (Awaiting Sign-Off Before Phase 1 Execution)

1. **Phase 1 · Build Frozen Arena v2 Pre-Hoc Engine:**
   - Implement all **9 frozen 18-host scenarios** (3×3 taxonomy: `Enterprise IT` / `Cloud & DevOps` / `OT-ICS` × `Covert Exfiltration` / `Supply-Chain & Integrity` / `Ransomware & Disruption`, 8–10 verified CISA KEV CVEs + OWASP:2025 tags each) in `swarmcyber/battle/scenarios.py`.
   - Implement **self-organization physics** in `engine.py` & `roles.py`: `sharded` vs. `shared` observability, `generate_decoy_noise`, dual-control synchronized strikes/failover, multi-path stealth exfil, `poison_pipeline`, synchronized containment, and all 5 `coord_mode` regimes (`no_comm`, `flat_broadcast`, `self_org`, `subteam_locked`, `hierarchical_c2`).
   - Implement **asymmetric controls** in `engine.py` & `runner.py`: arbitrary `(R, B)` (`1..128+`), `blue_prep_turns >= 0` pre-attack hardening phase, per-side `reasoning_effort`, and hard per-side `token_budget` enforcement (when a side exhausts its token budget, remaining turns degrade gracefully to `wait_observe`/`monitor_hold` or token-throttled mode, logged explicitly!).
   - Implement `ScriptedAPTRed` & `ScriptedSOCBlue` baselines + comprehensive unit tests verifying all 9 scenarios, zero-leakage sharding, hermetic safety AST invariants, prep-turn hardening, token caps, `N=1..128` scaling, and deterministic replay.
2. **Phase 2 · Calibration Pilot (Across 3×3 Cells + Asymmetric `16v2` & `prep=3`):**
   - Verify balanced dynamics (non-zero exfil, integrity & SLA spread across rows A/B/C), spontaneous self-organization under cue-free `self_org` prompts, and 100% replay verification before large runs.
3. **Phase 3 · Full Multi-Seed Verified Collection (`Exp 1–4`):**
   - Run full asymmetric + 3×3 + scaling + topology matrices on OSS models with resumable checkpoints and 100% offline `verify_all.py` replay proof.
4. **Phase 4 · Modular Post-Hoc Coding, Counterfactual Probes & Paper Figures (`Exp 5`):**
   - Iteratively refine post-hoc metrics/taxonomy over the lossless traces, run counterfactual probes, and generate verified tables & phase-boundary figures.
