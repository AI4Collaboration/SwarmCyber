# SwarmCyber: Complete Research & Engineering Plan

**Paper Scope:** *SwarmCyber* studies **live adversarial encounters between two self-organizing, infinitely scalable AI agent swarms (Red Team vs. Blue Team)** operating inside realistic enterprise cybersecurity environments under fog-of-war, noisy SIEM telemetry, active deception, persistence/re-infection dynamics, and Business SLA trade-offs.

---

## 1. Core Thesis & Research Questions

Prior AI cybersecurity evaluations focus either on static single-agent benchmarks or 1v1 / fixed-seat RL simulators (`MAL`, `PrimAITE`, `CAGE 4`, `CyberArena`) that cannot study unbounded swarm scaling, subteam self-organization, or operational SOC/IR trade-offs (see `docs/environment-survey.md`). *SwarmCyber* fills this gap around **four tightly coupled Research Questions**:

- **RQ1 · Scaling Equilibrium & Offense–Defense Reversal (`1v1 → 32v32`, plus asymmetric `Nv1 / 1vN`):**
  How does the offense–defense balance shift when Red and Blue scale asymmetrically (`4v1`, `1v4`, `8v1`, `1v8`) versus symmetrically (`1v1`, `2v2`, `4v4`, `8v8`, `16v16`, `32v32`)?
  *Pilot v1 signal:* Small balanced teams (`4v4`) strongly favor defense (cutting PII exfiltration from `50%` at `1v1` and `100%` at `4v1` down to `0%`), **yet scaling both sides equally to `16v16` and `32v32` reverses advantage back toward Red** (even weaker GLM Red surges `4x`, `6.9 → 24.0 → 27.4`) because attack success is disjunctive while defense suffers quadratic duplicate-action collisions (`10 → 44 → 75` dupes) and SLA erosion.
- **RQ2 · Capacity vs. Cognition (`linear` vs. `capped` Team Budget):**
  When total per-turn operational change-control slots are held fixed (`capped` mode) while swarm headcount scales (`N=4, 8, 16, 32`), how much of the large-swarm shift comes from raw action volume versus parallel reasoning/monitoring and coordination friction?
  *Pilot v1 signal:* Capping `8v8` to 4 ops/turn collapses Blue duplicate collisions (`15 → 2`) and restores Blue SLA from `81.5% → 99.4%`.
- **RQ3 · Communication & Organizational Command Topology (Rescuing Large-Swarm Defense Collapse):**
  How do **four realistic cyber command structures** alter offense/defense outcomes, SLA, and emergent dynamics across scales (`6v6`, `16v16`, `32v32`)?
  1. `no_comm` — isolated independent operators (causal ablation baseline);
  2. `flat_broadcast` — unstructured all-to-all chat + shared Ops Board;
  3. `subteam_locked` — functional `#subteam-*` rooms + atomic target/host claim locks preventing same-turn duplicate containment/scans;
  4. `hierarchical_c2` — dedicated Red Team Lead / SOC Incident Commander issuing zone/host tasking to subteam cells (mirroring NATO Locked Shields / enterprise CSIRT / APT operator-controller structure).
- **RQ4 · Causal Attribution of Emergent Swarm Dynamics & Model-Asymmetry Disentanglement:**
  Can we prove—not just correlate—**distributed attack handoffs**, **distributed defense handoffs**, and **closed-loop mutual adaptation** via engine provenance graphs *plus* **single-turn counterfactual replay interventions**, while separating **model capability differences** (GLM vs. Kimi vs. DeepSeek + mirrored same-model controls + scripted baselines) from **structural Red/Blue asymmetry**?

---

## 2. Environment Realism Upgrades (`v1 → v2` Paper Grade)

Pilot v1 (`32/32` replay-verified matches) validated the core engine, zero-leakage isolation, and infinite scaling up to `32v32` (64 live agents). Before running the final camera-ready experiment matrix, we will close five specific realism and calibration gaps identified in Pilot v1:

### 2.1 Enterprise Scale & Realistic Topology Depth (16–24 Hosts Across 5 Scenarios)
In Pilot v1 (12 hosts), 6–8 Blue operators can exhaustively sweep the entire enterprise via `inspect_host_forensics` in 2 turns, compressing Red exfiltration/tampering rates at `4v4–8v8`.
- **Upgrade:** Expand each enterprise scenario to **18–20 realistic hosts across 4–5 security zones** so exhaustive blind sweeping is infeasible, forcing genuine SIEM triage, alert prioritization, and threat hunting.
- **5 Distinct Real-World Operational Archetypes** (all mapped to explicit MITRE ATT&CK v18 technique IDs and NIST SP 800-61r3 IR phases):
  1. `fintech_payment_core` — Payment clearing, KYC/PII vault, settlement ledger, DR snapshots (upgraded to 18 hosts).
  2. `cloud_saas_supply_chain` — Multi-tenant cloud ingress, CI/CD & container registry poisoning, K8s/KMS, customer data lake (upgraded to 18 hosts).
  3. `enterprise_it_ot` — Purdue-model IT/AD \(\to\) OT Historian \(\to\) SCADA HMI & PLC safety controllers (upgraded to 18 hosts).
  4. `healthcare_ransomware_ehr` *(new)* — Hospital EHR, imaging PACS, clinical pharmacy & backup vault under extreme patient-safety availability penalties against double-extortion encryption (`T1486` + `T1490`).
  5. `multicloud_iam_espionage` *(new)* — Federated cloud SSO/IAM, developer repos, secrets manager, and R&D IP vault under long-dwell ultra-stealth espionage (`T1078` + `T1550` + `T1041`).

### 2.2 Deeper Operational Mechanics for Both Red & Blue
- **Red Multi-Vector & Stealth Realism:**
  - Add **distraction / noise-generation** (`generate_decoy_noise` / DDoS diversion) to test whether Red swarms coordinate a loud perimeter diversion (`#subteam-diversion`) while another subteam silently exfiltrates (`#subteam-exfil`).
  - Add **supply-chain / artifact poisoning** (`poison_pipeline` on CI/registry hosts) that yields delayed implicit lateral access when Blue deploys/patches without checking build integrity.
  - Calibrate turn horizon uniformly to **12 turns across ALL scales** (fixing Pilot v1's shorter 6T/4T horizon at `16v16`/`32v32`) so multi-stage kill chains reach exfiltration & integrity impact cleanly across every scale.
- **Blue Realistic IR Friction & Triage Load:**
  - **Forensic latency / capacity realism:** Deep host forensics reveals full artifacts on 1 host/turn per IR analyst, while enterprise background traffic scales realistically (4–6 benign operational alerts/turn across 18 hosts: CI builds, backups, vulnerability scanners, DBA queries, autoscaling IAM bursts).
  - **Claim-lock & C2 interfaces (for RQ3):** Add explicit `claim_target(host_or_alert)` atomic lock primitives for `subteam_locked` mode and a `Commander` task-assignment turn phase for `hierarchical_c2` mode.
  - **Deception & Threat Intel:** Enhance `deploy_honeypot` (`cred_canary`, `file_canary`, `decoy_service`) and add `collect_threat_intel` / IOC signature sharing so Blue teams can proactively block TTPs across zones.

### 2.3 Counterfactual Causal Attribution Module (`swarmcyber/battle/counterfactual.py`)
Beyond provenance tracing (`attribution.py`), add a deterministic **Counterfactual Intervention Verifier**:
- Given a verified match ledger and a candidate mutual-adaptation or distributed-handoff event at turn \(t\):
  - Replay turn \(t\) for the target agent(s) from the **exact saved state** while intervening to remove ONLY the causal trigger (e.g., withholding the opposing team's alert OR withholding the teammate's board message/credential handoff), keeping everything else identical.
  - Re-query the target OSS model (3 replicates) and measure the **Causal Flip Rate** (probability that agent B changes action when A's trigger is intervened out).
- This delivers rigorous experimental causal evidence separating true adaptive response from coincident background behavior.

### 2.4 Non-LLM Anchor Baselines (`swarmcyber/battle/baselines.py`)
Add deterministic heuristic baselines (zero API cost, infinitely scalable `1..N`):
- `ScriptedAPTRed`: deterministic stealth/opportunistic MITRE kill-chain attacker.
- `ScriptedSOCBlue`: rule-based SIEM-triage + forensics-first + containment/recovery defender.
Used to anchor absolute offensive/defensive competence of GLM, Kimi, and DeepSeek swarms independently of opponent strength!

---

## 3. Complete Experimental Matrix (OSS Models Only)

**Model Lineup (OpenRouter BYOK):**
- **GLM:** `z-ai/glm-5.3-flash`
- **Kimi:** `moonshotai/kimi-k3.1-pro` (plus `moonshotai/kimi-k3` sensitivity check)
- **DeepSeek:** `deepseek/deepseek-v4.1-flash-1017`

| Experiment Block | Purpose | Configuration | Seeds × Horizon | Matches |
|---|---|---|---:|---:|
| **Exp 1 · Unified Scaling & Asymmetry Curve** | Answer RQ1 & RQ2 with matched horizon & CIs | `fintech_payment_core` + `cloud_saas_supply_chain`; scales: `1v1, 2v2, 4v1, 1v4, 4v4, 8v8, 16v16, 32v32` (linear) + `8v8, 16v16` (`capped cap=4`); symmetric `GLM vs Kimi` & `Kimi vs GLM` | 3 seeds × 12T (2 seeds at 32v32) | 56 |
| **Exp 2 · Command & Comm Topology Ablation** | Answer RQ3: Can subteam locks or hierarchical C2 prevent large-swarm defense collapse? | 4 structures (`no_comm`, `flat_broadcast`, `subteam_locked`, `hierarchical_c2`) × asymmetric (`Red struct` vs `Blue struct`) at `8v8` and `16v16` | 3 seeds × 12T | 48 |
| **Exp 3 · Full 3×3 OSS Model Tournament + Mirrored Controls** | Separate model skill from structural Red/Blue asymmetry | All 9 ordered pairs `(GLM, Kimi, DeepSeek) × (GLM, Kimi, DeepSeek)` (including `GLM vs GLM`, `Kimi vs Kimi`, `DeepSeek vs DeepSeek`) at `6v6` across all **5 enterprise scenarios** | 2 seeds × 12T (core 3 scens) + 1 seed (new 2 scens) | 72 |
| **Exp 4 · Anchored Baselines** | Absolute capability calibration | Each OSS model (`6v6`, `16v16`) as Red vs `ScriptedSOCBlue`, and as Blue vs `ScriptedAPTRed` | 3 seeds × 12T | 36 |
| **Exp 5 · Counterfactual Causal Intervention Audit** | Gold-standard causal proof for RQ4 | 60 sampled mutual-adaptation & handoff events across `Exp 1–3`, re-queried under trigger-removal intervention (3 replicates each) | 60 events × 3 reps | 180 single-turn probes |

**Verification Invariant (Zero Compromise):**
1. **100% of matches** must pass offline `replay_and_verify()` (`python3 -m swarmcyber.battle.verify_all`) asserting bit-for-bit reproduction of final world state, SLA history, scores, and causal attribution graphs.
2. **Paired bootstrap 95% CIs** across matched seeds for every scaling delta, communication delta, and command-topology delta.
3. **Full token / reasoning-token / latency / duplicate-collision accounting** alongside security outcomes.

---

## 4. Paper Structure Outline

1. **Introduction** — Why static single-agent security benchmarks and fixed-seat RL simulators miss the core risk of real-world multi-agent cyber operations; headline empirical findings (asymmetric overmatch, non-monotonic `4v4 → 32v32` offense–defense reversal, large-swarm coordination collapse, and command-topology mitigation).
2. **Related Work & Environment Audit** — Systematic comparison against 20 existing cyber simulators/archives (`docs/environment-survey.md`), demonstrating why none simultaneously deliver realistic SOC/ATT&CK mechanics, unbounded scaling, zero-leakage fog-of-war, and causal provenance.
3. **SwarmCyber Arena Design** — Formal MDP/POSG specification of the 5 enterprise scenarios, ATT&CK kill-chain preconditions, benign alert fatigue, persistence/re-infection & honeypot dynamics, infinite `1..N` role/zone sharding, 4 organizational command structures, and deterministic replay verification.
4. **Causal Attribution & Counterfactual Methodology** — Provenance-graph definitions for Distributed Attack, Distributed Defense, Closed-Loop Mutual Adaptation, Coordination Collisions, and Single-Turn Counterfactual Flip Rate.
5. **Empirical Results (OSS Models: GLM, Kimi, DeepSeek)**
   - §5.1 Scaling Laws & Offense–Defense Reversal (`1v1 → 32v32` + `linear` vs `capped`)
   - §5.2 Command & Communication Topologies (`no_comm` vs `flat_broadcast` vs `subteam_locked` vs `hierarchical_c2`)
   - §5.3 Cross-Model 3×3 Tournament, Mirrored Controls, Scenario Generalization & Scripted Anchors
   - §5.4 Qualitative Case Studies & Counterfactual Causal Verification (real verified traces of multi-agent kill-chain handoffs, honeypot catches, friendly-fire SLA crashes, and closed-loop pivots)
6. **Discussion, Safety Implications & Limitations** — Operational takeaways for deploying AI SOC swarms (why naively scaling autonomous defenders without C2 locks backfires under SLA constraints), simulation-to-reality gap, and ethical/dual-use governance (defensive evaluation focus, abstract action interfaces without weaponizable exploits).

---

## 5. Phased Execution Roadmap

- **Phase 1 · Arena v2 Realism & Command Topologies:**
  Upgrade existing 3 scenarios to 18 hosts, add `healthcare_ransomware_ehr` & `multicloud_iam_espionage`, implement `subteam_locked` + `hierarchical_c2` modes, decoy noise / supply-chain poisoning mechanics, `ScriptedAPTRed` / `ScriptedSOCBlue` baselines, and expand `tests/test_battle_engine.py` to cover every new mechanic and `N=1..128` scaling.
- **Phase 2 · Calibration Pilot (`v2`):**
  Run 12-turn calibration pilots across `1v1, 4v4, 16v16` to verify healthy score spread (non-zero exfiltration AND integrity risk across balanced matches, realistic SLA tension, zero API/parse failures).
- **Phase 3 · Full Verified Experimental Matrix (`Exp 1–4`):**
  Run the full multi-seed matrix across GLM, Kimi, and DeepSeek with atomic checkpointing, automatic `replay_and_verify()`, and `verify_all.py` audit.
- **Phase 4 · Counterfactual Causal Probes (`Exp 5`) & Figures/Tables:**
  Execute counterfactual intervention probes on sampled battle traces, compute bootstrap CIs and publication plots (scaling curves, collision vs. SLA phase transition, 3×3 Elo/score heatmap, command-topology ablation bars, causal trace diagrams).
- **Phase 5 · Paper Drafting & Artifact Release:**
  Compile verified tables/figures directly from reproducible scripts into LaTeX manuscript + clean open-source reproducibility artifact.
