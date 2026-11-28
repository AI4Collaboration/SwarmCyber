# SwarmCyber

**Can a large swarm of weaker AI attackers break through fewer, stronger AI defenders in realistic enterprise networks?**

SwarmCyber is a safe, zero-dependency Python arena for Red-vs-Blue AI swarm battles. It scales independently to any team size (`1v1` to `32v32+`, symmetric or asymmetric) and saves lossless, bit-for-bit replayable traces so post-hoc metrics can be revised offline at any time.

---

## 1. Environments (3 × 3 Pre-Hoc Matrix)

Columns follow the **3 technical infrastructure domains** in [MITRE ATT&CK v20.1](https://attack.mitre.org/resources/versions/) and [NIST SP 800-82r3](https://csrc.nist.gov/pubs/sp/800/82/r3/final) (covering the top-cost sectors in [IBM 2026](https://assets.ibm.com/adobe/assets/urn:aaid:aem:21111142-1251-4369-86fb-57b82f5bb108/original/as/Cost%20of%20a%20Data%20Breach%20Report%202026.pdf), [Verizon DBIR 2025/2026](https://www.verizon.com/business/resources/reports/dbir/2025-dbir-executive-summary.pdf), and [ENISA 2026](https://www.enisa.europa.eu/sites/default/files/2026-09/ENISA%20Threat%20Landscape%202026_Final.pdf)). Rows follow the **CIA Triad × [OWASP Top 10:2025](https://owasp.org/projects/top-ten)** ([API:2023](https://owasp.org/API-Security/editions/2023/en/0x11-t10/), [CI/CD](https://owasp.org/projects/top-10-cicd-security-risks), [K8s:2025](https://kubernetes-top10.owasp.org/2025/en/src/K01-Insecure-Workload-Configurations)). Each cell is an **18-host, 4-zone** network seeded with **8–10 real [CISA KEV](https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json) CVEs** (`2026.11.27` catalog), with Red actions mapped 1-to-1 to ATT&CK v20.1 and Blue actions mapped to [MITRE D3FEND](https://d3fend.mitre.org/ontologies/d3fend.csv) & [NIST SP 800-61r3](https://csrc.nist.gov/pubs/sp/800/61/r3/final).

| Threat Goal (CIA × OWASP 2025) | **Enterprise IT** *(Corp / AD / Core DB)* | **Cloud & DevOps** *(IaaS / IDaaS / K8s / CI-CD)* | **OT / ICS** *(Purdue IEC 62443 IT-OT)* |
|---|---|---|---|
| **A. Covert Exfiltration** *(Confidentiality · `A01/A04/A07/A09`)* | `it_exfil_pii` — Ivanti VPN (`CVE-2026-104935`) → AD → PAM → PII Vault | `cloud_exfil_datalake` — GitLab SSRF (`CVE-2021-22175`) → STS/K8s tokens → S3 Data Lake | `ot_exfil_historian` — SonicWall VPN (`CVE-2026-19868`) → AD → OT Historian & grid IP |
| **B. Supply-Chain & Integrity** *(Integrity · `A03/A08` + `CICD-SEC-4`)* | `it_integrity_ledger` — ADFS (`CVE-2026-56155`) → dual-control clearing ledger | `cloud_integrity_cicd` — Jenkins/Artifactory (`CVE-2024-23897`, `CVE-2026-66384`) → K8s prod | `ot_integrity_plc` — Siemens/Rockwell (`CVE-2026-110936`, `CVE-2021-22681`) → PLC/SCADA logic |
| **C. Ransomware & Disruption** *(Availability · `A05/A10` + `T1486/T1490`)* | `it_disrupt_ransomware` — PAN-OS/MOVEit (`CVE-2026-0257`, `CVE-2023-34362`) → Veeam wipe (`CVE-2024-40711`) → DB lock | `cloud_disrupt_saas` — API flood + Redis (`CVE-2022-0543`) → Commvault wipe (`CVE-2025-34028`) → SaaS DB lock | `ot_disrupt_scada` — Unitronics/Schneider (`CVE-2023-6448`, `CVE-2018-7841`) → OT backup wipe → SCADA halt |

## 2. How Self-Organization Emerges

Prompts stay **neutral and cue-free** (no forced subteams). Coordination emerges from two real operational pressures:
- **Partial observability (`N ≥ 2`):** Blue operators sit on separate SOC telemetry layers (**WAF / EDR / IAM / NetFlow**) mixed with benign operational noise, so cross-layer fusion is needed to avoid friendly-fire SLA outages. Red operators hold separate perimeter vantages and local credentials until shared.
- **Distributed synergies:** Red benefits from perimeter alert-flooding diversions, same-turn dual-control strikes (bypassing failover), multi-path stealth exfiltration (staying under DLP thresholds), and CI/firmware poisoning. Blue benefits from same-turn multi-layer containment (forensics → revoke persistence + rotate creds + firewall) before restoring hosts.

## 3. Experimental Controls (Asymmetric + Symmetric)

- **Headcount (`R ≠ B`):** Arbitrary `(red_n, blue_n)` — especially **many weak Red vs. few strong Blue** (`4v1, 8v1, 16v1, 32v1, 8v2, 16v4, 32v4`), plus `B >> R` and `N vs. N` (`1v1 → 32v32`).
- **Model gap:** Strong Blue defender vs. weaker OSS Red swarm (`kimi-k3.1-pro`, `kimi-k3`, `deepseek-v4.1-flash-1017`, `glm-5.3-flash`, mirrored controls, and scripted baselines).
- **Compute / Token ratio:** Per-side `reasoning_effort`, hard Red:Blue token caps (`1:1, 1:2, 1:4, 1:8`), and `linear` vs. `capped` per-turn action slots.
- **Pre-attack hardening (`blue_prep_turns = 0, 2, 4`):** Blue first audits, patches, segments, and plants honeypots on the broken 18-host network under SLA limits, then Red attacks.
- **Coordination & visibility ablations:** `sharded` vs. `shared` observability; `no_comm`, `flat_broadcast`, `self_org`, `subteam_locked`, and `hierarchical_c2`. All post-hoc metrics and counterfactual probes run offline on saved traces.

## 4. Plan

1. **Arena v2:** Implement the 9 grounded 18-host scenarios, self-organization mechanics, asymmetric controls (`R × B`, token caps, `blue_prep_turns`), 5 comm/C2 modes, and scripted baselines.
2. **Calibration pilot:** Run 12-turn checks across the 3×3 cells plus asymmetric `16v2` and `blue_prep_turns=3`.
3. **Full OSS matrix:** Run the full asymmetric, 3×3 scenario, scaling, and coordination matrix across GLM / Kimi / DeepSeek with 100% offline replay verification.
4. **Post-hoc analysis:** Iterate self-organization, adaptation, and counterfactual flip metrics directly on saved traces.

## 5. Safety

Pure in-memory JSON state machine—**no shell, no code execution, no real packets, no real exploit payloads** (enforced by automated AST tests in `tests/test_battle_engine.py`).

## 6. Verified Status & Quick Check

- **Arena v2 Pilot (`results/battle_v2_pilot/`, 14 / 14 replay-verified, GLM / Kimi / DeepSeek only):** All 3 rows & 3 columns active (`Exfil` up to `100%`, dual-control `TAMPER` & backup `WIPED` reached organically via synchronized strikes, pipeline poisoning, diversions, and cross-layer fusion). On `it_exfil_pii`, **16 weak GLM Red (`low`) overwhelmed 2 strong Kimi Blue (`high`)** (`Exfil=75%`, `Red=56.8`), while **3-turn pre-hardening (`prep=3`)** saved the vault (`Exfil=0%`, `Blue=82.0`) and a **180k Red token cap** flipped defense to `Blue=95.5` (`FH=0`). Atomic claim locks (`subteam_locked`) beat flat `self_org` and `hierarchical_c2` (`Blue=99.3`, `FH=0`).
- **Pilot v1 (`results/battle/`, 32 / 32 replay-verified, `1v1 → 32v32`):** Prior 12-host scaling baseline preserved for full reproducibility. Prior simulator audit: [docs/environment-survey.md](docs/environment-survey.md).

```bash
python3 -m unittest discover -s tests -v                                # 17 unit + AST safety tests
python3 -m swarmcyber.battle.verify_all --root-dir results/battle_v2_pilot  # 14/14 Arena v2 replay check
python3 -m swarmcyber.battle.verify_all --root-dir results/battle           # 32/32 Pilot v1 replay check
```
