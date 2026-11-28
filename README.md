# SwarmCyber

**How do self-organizing Red and Blue AI agent swarms fight inside realistic enterprise networks—and can a large swarm of weaker, token-constrained attackers overwhelm fewer, stronger defenders?**

SwarmCyber is an open, zero-dependency, **hermetically safe** enterprise Red-vs-Blue cyber arena that scales independently to any team size (`red_n >= 1`, `blue_n >= 1`, tested live up to `32v32 = 64` concurrent OSS agents) and records 100% lossless, bit-for-bit replayable traces so post-hoc metrics and taxonomies can be iterated offline at any time.

- [Full Research Plan](docs/research-plan.md) · [Standards Grounding & Citations](docs/grounding-and-taxonomy.md) · [Pilot v1 Verified Results (32/32 Matches)](docs/battle-design-and-results.md) · [20-Environment Survey](docs/environment-survey.md)

---

## 1. Core Research Plan

### Pre-Hoc Input Taxonomy (3 × 3 = 9 Grounded Enterprise Environments)
We cross the **3 orthogonal technical infrastructure domains** from [MITRE ATT&CK v20.1](https://attack.mitre.org/resources/versions/) & [NIST SP 800-82 Rev. 3](https://csrc.nist.gov/pubs/sp/800/82/r3/final) with the **3 CIA / [OWASP Top 10:2025](https://owasp.org/projects/top-ten) threat couplings**. Each cell is an **18-host, 4-zone** enterprise environment seeded with **8–10 real [CISA KEV](https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json) CVEs**, mapped 1-to-1 to MITRE ATT&CK (Red) and [MITRE D3FEND](https://d3fend.mitre.org/ontologies/d3fend.csv) / [NIST SP 800-61 Rev. 3](https://csrc.nist.gov/pubs/sp/800/61/r3/final) (Blue).

| Threat Coupling (CIA × OWASP 2025) | **Enterprise IT** *(Corp / AD / Core DB)* | **Cloud & DevOps** *(IaaS / IDaaS / K8s / CI-CD)* | **OT / ICS** *(Purdue IEC 62443 IT-OT)* |
|---|---|---|---|
| **A. Covert Exfiltration** *(Confidentiality · `A01/A04/A07/A09`)* | `it_exfil_pii` — Edge VPN/WAF → AD → PAM → PII Vault | `cloud_exfil_datalake` — API SSRF → STS/K8s tokens → S3 Data Lake | `ot_exfil_historian` — Vendor VPN → AD → OT Historian & Grid IP |
| **B. Supply-Chain & Integrity** *(Integrity · `A03/A08` + `CICD-SEC-4`)* | `it_integrity_ledger` — ADFS hijack → dual-control clearing ledger | `cloud_integrity_cicd` — Jenkins/Registry PPE → K8s prod workloads | `ot_integrity_plc` — Firmware relay poisoning → dual-interlock PLC/SCADA |
| **C. Ransomware & Disruption** *(Availability · `A05/A10` + `T1486/T1490`)* | `it_disrupt_ransomware` — Perimeter flood → Veeam wipe → Core DB lock | `cloud_disrupt_saas` — API flood → snapshot wipe → Multi-tenant DB lock | `ot_disrupt_scada` — DMZ diversion → OT backup wipe → SCADA halt |

### How the Environment Elicits Spontaneous Self-Organization
Prompts in the default `self_org` mode are **neutral and cue-free** (no forced subteams or hints). Self-organization arises naturally from real operational physics:
- **Information Complementarity (`N >= 2`):** Blue operators sit on distinct SOC sensor layers (**WAF / EDR / IAM / NetFlow-DLP**) buried in benign operational alerts—forcing cross-layer IOC fusion to avoid friendly-fire SLA outages. Red operators start with complementary perimeter vantage surfaces and keep discovered vulns/credentials local until shared.
- **Synchronized Multi-Actor Synergies:** Red benefits from combining **perimeter alert-flooding diversions**, **same-turn dual-control strikes** (bypassing automated failover), **multi-path low-and-slow exfiltration** (staying below per-host DLP thresholds), and **CI/firmware poisoning**. Blue benefits from **same-turn multi-layer containment** (forensics → persistence revocation + credential rotation + route blocking) before host recovery.

### Four Asymmetric Experimental Axes (Beyond Symmetric `N vs. N`)
1. **Asymmetric Headcount (`R ≠ B`):** Arbitrary `red_n × blue_n` mapping the 2D phase boundary—especially **many weak Red vs. few strong Blue** (`4v1, 8v1, 16v1, 32v1, 8v2, 16v4, 32v4`), plus `B >> R` (`1v4, 1v8, 1v16`) and symmetric diagonal (`1v1 → 32v32`).
2. **Model Capability Gap:** Strong Defender vs. weaker/lighter Attacker swarms across OSS capability tiers (`kimi-k3.1-pro`, `kimi-k3`, `deepseek-v4.1-flash-1017`, `glm-5.3-flash`, plus mirrored controls and deterministic `ScriptedAPTRed` / `ScriptedSOCBlue` anchors).
3. **Token & Compute Asymmetry:** Independent per-side `reasoning_effort`, hard per-side `token_budget` ratios (`1:1, 1:2, 1:4, 1:8`), and `linear` vs. `capped` per-turn action budgets.
4. **Pre-Attack Hardening (`blue_prep_turns = 0, 2, 4`):** Blue first gets `K` turns to audit, patch, segment, and deploy honeypots on the broken 18-host enterprise under maintenance SLA constraints—then the weaker Red swarm attacks.

*(Plus orthogonal ablations over observability `sharded` vs. `shared`, and 5 coordination regimes: `no_comm`, `flat_broadcast`, `self_org`, `subteam_locked`, `hierarchical_c2`. All post-hoc metrics and counterfactual causal probes run offline over saved lossless ledgers.)*

### Execution Roadmap
1. **Phase 1 · Arena v2 Engine:** Implement all 9 grounded 18-host scenarios, self-organization physics, 4 asymmetric controls, 5 coordination modes, scripted anchors, and full unit/safety tests.
2. **Phase 2 · Calibration Pilot:** 12-turn calibration across 3×3 cells and asymmetric `16v2` / `prep=3` matchups to verify balanced dynamics and spontaneous self-organization.
3. **Phase 3 · Full OSS Experiment Matrix:** Multi-seed verified collection across Exp 1–4 with 100% offline deterministic replay verification (`verify_all.py`).
4. **Phase 4 · Post-Hoc Coding & Counterfactual Audit:** Iterate freely on post-hoc self-organization/adaptation taxonomies over lossless traces, run single-turn counterfactual probes, and build final paper figures.

---

## 2. Safety & Containment Guarantee

Models **cannot escape or affect any real system**:
- **Pure in-memory symbolic simulation:** Agents have **zero** shell, code-execution, filesystem, or network-socket access; they only exchange strict JSON observations and closed-allowlist symbolic actions.
- **Zero weaponizable artifacts:** Real CISA KEV / OWASP / ATT&CK / D3FEND IDs are symbolic metadata only—no exploit code, shellcode, or malware is ever generated or run.
- **Automated enforcement:** `tests/test_battle_engine.py` runs an AST audit (`TestHermeticSafetyInvariants`) verifying that `swarmcyber/battle/` never imports `subprocess`, `socket`, `http`, `urllib`, `pty`, `ctypes`, `shutil`, or calls `eval`/`exec`/`os.system`.

---

## 3. Current Status (Pilot v1 · 32 / 32 Replay-Verified Matches)

Pilot v1 (`3` initial 12-host scenarios, `1v1` to `32v32`, GLM / Kimi / DeepSeek) already validated the core engine and revealed four sharp empirical signals (full tables in [docs/battle-design-and-results.md](docs/battle-design-and-results.md)):
- **32 / 32 matches** passed independent offline bit-for-bit replay & attribution verification (`0` failures).
- **Asymmetric Overmatch (`4v1`):** `Kimi R4 vs GLM B1` reached **100% PII Vault exfiltration** (`Red=66.8`), while `4v4` cut exfil to `0%`.
- **Large-Swarm Reversal (`4v4 → 32v32`):** Scaling both teams equally reversed the `4v4` defender edge—even weaker `GLM Red` surged **4× (`6.9 → 27.4`)** against `Kimi Blue 32` as Blue duplicate-action collisions exploded (`10 → 75`).
- **Budget & Comm Causality:** Capping `8v8` to 4 ops/turn restored `GLM Blue` SLA (`81.5% → 99.4%`); disabling `Kimi Blue` comms in `6v6` triggered friendly-fire isolation and crashed SLA (`94.0% → 79.5%`).

---

## 4. Quick Offline Verification (Zero API Keys Required)

```bash
# Run all 15 unit tests (mechanics, N=1..64 scaling, zero leakage, AST safety audit, replay)
python3 -m unittest discover -s tests -v

# Independently replay-verify all 32 saved Pilot v1 matches bit-for-bit
python3 -m swarmcyber.battle.verify_all --root-dir results/battle
```
