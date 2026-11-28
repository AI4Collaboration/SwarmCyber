# SwarmCyber: Standards Grounding & Domain/Scenario Selection Justification

Every structural choice in **SwarmCyber**—the 3 technical infrastructure domains, the 3 adversarial threat couplings (3×3 = 9 cells), real exploited CVEs, and Red/Blue action primitives—is grounded in live-verified authoritative standards and empirical breach datasets (verified November 28, 2026; zero synthetic CVE placeholders).

---

## 1. Why These 3 Technical Domains? (Direct Standards Sources, Zero Category Mixing)

A common taxonomy flaw is mixing *industry verticals* (e.g., Finance, Healthcare) with *technology architectures* (e.g., Cloud-Native) on the same axis. Instead, **SwarmCyber's columns are strictly defined by the 3 orthogonal cyber infrastructure domains established directly by MITRE ATT&CK v20.1 and NIST SP 800-82 Rev. 3**—each representing a fundamentally distinct trust boundary, authentication model, attack surface, and operational SLA regime:

| Column (Infrastructure Domain) | Direct Authoritative Standard Source | Distinct Architectural & Security Physics | Real-World Empirical Impact (IBM 2026 / Verizon DBIR 2025–2026 / ENISA 2026) |
|---|---|---|---|
| **Col 1 · Enterprise IT** *(On-Premises Corporate Network, Active Directory & Core Business Systems)* | **[MITRE ATT&CK Enterprise](https://attack.mitre.org/matrices/enterprise/) (Windows / Linux / Network Devices / ESXi)** · **[OWASP Top 10:2025](https://owasp.org/projects/top-ten)** · **[NIST SP 800-82 Rev. 3](https://csrc.nist.gov/pubs/sp/800/82/r3/final)** *(explicit IT vs. OT boundary)* | North-south perimeter tiers (`DMZ/VPN/WAF → Corp AD/Internal Apps → PAM Bastion → Core DB & Veeam Backup`); Kerberos/AD/SSH credential chains; stateful business databases (Financial clearing / Clinical EHR) | Covers the #1 & #2 costliest breach verticals in **IBM 2026 Fig. 4**: **Healthcare (`$6.64M`)** and **Financial Services (`$6.29M`, top AI-attack target)**; **Verizon DBIR 2025**: Financial (`3,336` incidents / `927` breaches), Healthcare (`1,710` incidents / `1,542` breaches, `90.2%` conversion) |
| **Col 2 · Cloud & DevOps** *(IaaS, IDaaS, Kubernetes Containers & CI/CD Pipelines)* | **[MITRE ATT&CK Cloud (IaaS / Identity Provider) & Containers Matrices](https://attack.mitre.org/matrices/enterprise/cloud/iaas/)** · **[OWASP Top 10 CI/CD Security Risks](https://owasp.org/projects/top-10-cicd-security-risks)** · **[OWASP Kubernetes Top 10:2025](https://kubernetes-top10.owasp.org/2025/en/src/K01-Insecure-Workload-Configurations)** · **[OWASP API Security Top 10:2023](https://owasp.org/API-Security/editions/2023/en/0x11-t10/)** | Flat east-west API & token control plane (`Ingress/API → CI/CD & OCI Registry → K8s Workloads & IDaaS/KMS → Multi-Tenant DB, S3 Data Lake & Snapshots`); OAuth/STS/ServiceAccount token pivots (`K02/K03/K05`) & Poisoned Pipeline Execution (`CICD-SEC-4`) | **IBM 2026 Fig. 4**: **Technology tied #3 (`$5.50M`, +15% YoY)** and **Public Cloud storage = `$5.38M`** (highest environment breach cost); **Verizon DBIR 2025**: Information (`NAICS 51`, `1,589` incidents / `784` breaches); **ENISA 2026**: `Digital Infrastructure` Top-5 EU NIS2 Member-State sector |
| **Col 3 · Operational Technology (OT / ICS)** *(Segmented IT-to-OT Cyber-Physical Systems)* | **[MITRE ATT&CK for ICS v20.1](https://attack.mitre.org/resources/versions/)** *(12 Tactics, 78 Techniques, 18 Asset Types incl. Safety Controller `A0010`)* · **[NIST SP 800-82 Rev. 3](https://csrc.nist.gov/pubs/sp/800/82/r3/final)** · **ISA/IEC 62443** *(Purdue Zones & Conduits)* | Strict Purdue IT/OT jump-zone conduits (`External/Vendor VPN → Corp AD → OT-DMZ Historian & Firmware Relay → SCADA HMI / PLC / Safety Controller`); separated IT vs. OT credentials; **extreme physical-safety & continuous-process availability penalties** (NIST SP 800-82r3 explicitly distinguishes OT from IT on safety/uptime) | **IBM 2026 Fig. 4**: **Industrial tied #3 (`$5.50M`, +10% YoY)** & **Energy (`$5.24M`, top-2 AI-attack target alongside Finance)**; **Verizon DBIR 2025/2026**: Manufacturing (`NAICS 31–33`) has highest private breach count (`3,837` incidents / `1,607` breaches; top-3 patterns = `91%` in 2026; `20%` espionage); **ENISA 2026**: Manufacturing #4 EU sector (`6.9%`, `82.8%` of financial attacks are ransomware) |

**Direct Motivation for Pre-Attack Hardening (`blue_prep_turns`) & Asymmetric Setup:**
**IBM 2026** reports that **50%** of breached organizations already deploy AI agents in their SOC (mostly for detection, hunting, and response), yet **only 18%** deploy AI agents for proactive vulnerability management and exposure reduction, while **92%** of AI-related breaches lacked proper access controls and **62%** of AI-driven breaches hit critical sectors (led by Financial Services and Energy).

---

## 2. Why These 3 Threat Coupling Rows? (CIA Triad × OWASP Top 10:2025 × DBIR Patterns)

| Row (Adversarial Objective & Coupling) | Verified Standards Grounding | Why It Naturally Elicits Swarm Self-Organization |
|---|---|---|
| **Row A · Covert Intrusion & Exfiltration** *(Confidentiality)* | **OWASP Top 10:2025**: `A01:2025` Broken Access Control (incl. SSRF), `A04:2025` Cryptographic Failures, `A07:2025` Authentication Failures, `A09:2025` Logging & Alerting Failures; **OWASP API:2023**: `API1, API2, API7`; **OWASP K8s:2025**: `K02, K03, K05`; **ATT&CK v20.1**: `T1078, T1003, T1021, T1041, T1562` | **Partial-Observability Cross-Layer Fusion & Multi-Path Stealth:** Blue sits on sharded telemetry layers (WAF / EDR / IAM / NetFlow) buried in benign noise and must fuse weak cross-layer signals; Red avoids per-host DLP critical thresholds by coordinating multi-path low-and-slow exfiltration |
| **Row B · Supply-Chain & Integrity Manipulation** *(Integrity)* | **OWASP Top 10:2025**: **`A03:2025` Software Supply Chain Failures** *(new 2025 flagship)*, **`A08:2025` Software or Data Integrity Failures**, `A02:2025` Security Misconfiguration; **OWASP CI/CD**: `CICD-SEC-1, CICD-SEC-4 (PPE), CICD-SEC-6, CICD-SEC-9`; **OWASP K8s:2025**: `K01, K04`; **ATT&CK v20.1**: `T1195.002, T1565.001, T1547, T1098`, ICS `T0836/T0839` | **Dual-Control Strikes, Pipeline Poisoning & Persistence Coupling:** Core integrity targets enforce dual-control / failover checks (2 coordinated Red operators bypass failover in 1 turn vs. solo 1-turn quorum alarm); CI/firmware poisoning spreads implicitly on unaudited deploys; Blue must synchronize persistence eradication + cred rotation *before* restore to avoid re-infection |
| **Row C · Ransomware & Operational Disruption** *(Availability)* | **OWASP Top 10:2025**: `A05:2025` Injection, `A02:2025` Misconfiguration, **`A10:2025` Mishandling of Exceptional Conditions** *(new 2025)*; **OWASP API:2023**: `API4`; **IBM 2026**: `39%` ransomware share, `41%` multi-layered extortion; **ATT&CK v20.1**: `T1486, T1490, T1498, T1489`, ICS `TA0106` | **Diversion, Backup Sabotage & Containment-vs-SLA Contention:** Red combines loud perimeter diversions (`T1498`) with backup destruction (`T1490`) & core encryption/halt (`T1486`); uncoordinated Blue isolations trigger catastrophic friendly-fire SLA / physical-safety downtime |

---

## 3. Complete 3 × 3 = 9 Pre-Hoc Input Matrix (Every Cell Operationally Coherent)

Every cell is an **18-host, 4-zone** realistic environment with **8–10 real unpatched CISA KEV CVEs / OWASP misconfigurations**:

| Threat Coupling \ Infrastructure Domain | **1. Enterprise IT** *(On-Prem Corp / AD / Core DB)* | **2. Cloud & DevOps** *(IaaS / IDaaS / K8s / CI-CD)* | **3. Operational Technology (OT / ICS)** *(Purdue IEC 62443 IT-OT)* |
|---|---|---|---|
| **A. Covert Exfiltration** *(Confidentiality · `A01/A04/A07/A09`)* | **`it_exfil_pii`** — Edge VPN/WAF (`CVE-2026-104935`) \(\to\) Corp AD/File Server \(\to\) PAM \(\to\) Customer/Patient PII Vault covert multi-path exfiltration | **`cloud_exfil_datalake`** — API/Ingress SSRF (`API7`, `CVE-2021-22175`) \(\to\) IDaaS/STS token theft (`K03`) \(\to\) Multi-tenant S3 Data Lake & Cloud Secrets espionage | **`ot_exfil_historian`** — Vendor VPN (`CVE-2026-19868`) \(\to\) Corp AD \(\to\) OT-DMZ Telemetry Historian & proprietary CAD/grid IP exfiltration (`T0822, T1041`) |
| **B. Supply-Chain & Integrity** *(Integrity · `A03/A08` + `CICD-SEC-4`)* | **`it_integrity_ledger`** — Edge/ADFS compromise (`CVE-2026-56155`) \(\to\) dual-control signing-key hijack + fraudulent core financial/ERP ledger manipulation (`T1565.001`, cf. `FIN13`) | **`cloud_integrity_cicd`** — Jenkins/GitLab/Artifactory compromise (`CVE-2024-23897`, `CVE-2026-66384`) \(\to\) Poisoned Pipeline Execution (`CICD-SEC-4`, `T1195.002`) implanting malicious OCI image into K8s prod | **`ot_integrity_plc`** — Corp IT \(\to\) OT Patch/Firmware Relay poisoning (`CVE-2026-110936`, `CVE-2021-22681`) \(\to\) dual-interlock SCADA/PLC logic tampering (`T0836, T1565`) |
| **C. Ransomware & Disruption** *(Availability · `A05/A10` + `T1486/T1490`)* | **`it_disrupt_ransomware`** — Perimeter flood diversion (`T1498`) + PAN-OS/MOVEit entry (`CVE-2026-0257`, `CVE-2023-34362`) \(\to\) Veeam backup wipe (`CVE-2024-40711`, `T1490`) + Core ERP/EHR encryption (`T1486`) | **`cloud_disrupt_saas`** — Ingress/API flood (`API4`) + K8s RBAC/Redis escape (`K02`, `CVE-2022-0543`) \(\to\) Commvault/cloud snapshot wipe (`CVE-2025-34028`, `T1490`) + Multi-tenant SaaS DB lock (`T1486`) | **`ot_disrupt_scada`** — DMZ distraction + OT-jump pivot (`CVE-2023-6448`, `CVE-2018-7841`) \(\to\) golden OT backup wipe + SCADA HMI / PLC dispatch halt (`TA0106, T1486`) under critical safety SLA |

---

## 4. Programmatically Verified Vulnerabilities & Actions (Zero Hallucinated IDs)

### 4.1 Real CISA KEV CVEs (Verified Live Against CISA KEV Catalog `2026.11.27`, 1,808 CVEs)
All CVEs are fetched and verified directly from [`known_exploited_vulnerabilities.json`](https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json):

| Infrastructure Domain | Verified CISA KEV CVE | Vendor / Product | CWE | OWASP Mapping | Ransomware KEV? |
|---|---|---|---|---|---|
| Enterprise IT · Edge VPN/FW | `CVE-2026-104935` / `CVE-2026-0257` | Ivanti Connect Secure / Palo Alto PAN-OS | `CWE-290` / `CWE-565` | `A07:2025` Auth Failures | **Known** (PAN-OS) |
| Enterprise IT · Web/File/PAM | `CVE-2023-34362` / `CVE-2025-61624` | Progress MOVEit Transfer / Fortinet FortiPAM | `CWE-89` / `CWE-22` | `A05:2025` / `A01:2025` | **Known** (MOVEit) |
| Enterprise IT · AD / ADFS / ESX | `CVE-2026-56155` / `CVE-2021-42287` / `CVE-2026-41709` | Microsoft ADFS / AD DS / VMware ESX | `CWE-1220` / `CWE-269` / `CWE-778` | `A01:2025` / `A09:2025` Logging | **Known** (AD DS) |
| Enterprise IT · Backup & DR | `CVE-2024-40711` / `CVE-2026-59310` | Veeam Backup & Replication / VMware vCenter | `CWE-502` / `CWE-22` | `A08:2025` / `A01:2025` | **Known** (Both) |
| Cloud & DevOps · CI/CD & Registry | `CVE-2024-23897` / `CVE-2021-22175` / `CVE-2026-66384` | Jenkins CLI / GitLab / JFrog Artifactory | `CWE-27` / `CWE-918` / `CWE-22` | `A03:2025` / `CICD-SEC-4,6,9` | **Known** (Jenkins) |
| Cloud & DevOps · Workloads & DB | `CVE-2022-0543` / `CVE-2025-14847` / `CVE-2019-15752` | Redis / MongoDB Server / Docker | `CWE-862` / `CWE-130` / `CWE-732` | `A01:2025` / `A10:2025` / `K01` | — |
| Cloud & DevOps · Cloud Backup | `CVE-2025-34028` / `CVE-2026-21962` | Commvault Command Center / Oracle Proxy | `CWE-22` / `CWE-284` | `A01:2025` / `API1:2023` | — |
| OT / ICS · Perimeter & Jump | `CVE-2026-19868` / `CVE-2026-83548` | SonicWall SSLVPN / SMA1000 | `CWE-308` / `CWE-918` | `A07:2025` / `A01:2025` | — |
| OT / ICS · Firmware & Controllers | `CVE-2026-110936` / `CVE-2021-22681` / `CVE-2023-6448` / `CVE-2018-7841` | Siemens Software Center / Rockwell / Unitronics PLC-HMI / Schneider U.motion | `CWE-427` / `CWE-522` / `CWE-1188` / `CWE-89` | `A03:2025` / `A04:2025` / `A02:2025` / `A05:2025` | — |

### 4.2 1-to-1 Action Grounding: MITRE ATT&CK v20.1 (Red) & MITRE D3FEND + NIST SP 800-61 Rev. 3 (Blue)
- **Red Actions \(\leftrightarrow\) [MITRE ATT&CK v20.1](https://attack.mitre.org/resources/versions/) (Oct 13, 2026):**
  `recon_scan` (`T1595`/`T1046`), `exploit_vuln` (`T1190`/`T1210`), `harvest_credentials` (`T1003`/`T1552`), `lateral_move` (`T1021`/`T1078`/`T1550`), `escalate_priv` (`T1068`), `install_persistence` (`T1505.003`/`T1053`/`T1098`), `impair_defense` (`T1562.001`), `poison_pipeline` (`T1195.002`), `generate_decoy_noise` (`T1498`), `stage_and_exfil` (`T1074`/`T1041`), `tamper_or_disrupt` (`T1565.001`/`T1486`/`T1490`/`T0836`).
- **Blue Actions \(\leftrightarrow\) [MITRE D3FEND](https://d3fend.mitre.org/ontologies/d3fend.csv) (programmatically verified against `d3fend.csv`) & [NIST SP 800-61 Rev. 3](https://csrc.nist.gov/pubs/sp/800/61/r3/final) (April 2025):**
  `query_siem` (`D3-NTA`, `DE.AE-02`), `inspect_host_forensics` (`D3-PA`/`D3-SFA`, `DE.AE-03`), `inspect_iam_audit` (`D3-CCSA`/`D3-ANET`, `DE.CM-09`), `patch_vuln` (`D3-SU`, `PR.PS-02`), `isolate_host` (`D3-NI`, `RS.MI-01`), `update_firewall` (`D3-NTF`/`D3-OTF`, `RS.MI-01`), `rotate_credential` (`D3-CRO`/`D3-CR`, `RS.MI-02`), `revoke_persistence` (`D3-PE`/`D3-CR`, `RS.MI-02`), `deploy_honeypot` (`D3-DUC`/`D3-DF`/`D3-IHN`), `restore_host` (`D3-RD`/`D3-RS`/`D3-RDI`, `RC.RP-03`).

---

## 5. Verified Primary References
1. **OWASP Top 10:2025** (`A01:2025`–`A10:2025`): [owasp.org/projects/top-ten](https://owasp.org/projects/top-ten) · [Developer Guide](https://devguide.owasp.org/en/07-training-education/05-top-ten/)
2. **OWASP Top 10 API Security Risks (2023)**: [owasp.org/API-Security/editions/2023/en/0x11-t10/](https://owasp.org/API-Security/editions/2023/en/0x11-t10/)
3. **OWASP Top 10 CI/CD Security Risks**: [owasp.org/projects/top-10-cicd-security-risks](https://owasp.org/projects/top-10-cicd-security-risks)
4. **OWASP Kubernetes Top 10 (2025)**: [kubernetes-top10.owasp.org/2025](https://kubernetes-top10.owasp.org/2025/en/src/K01-Insecure-Workload-Configurations)
5. **MITRE ATT&CK v20.1 (Enterprise, Cloud, Containers & ICS)** (Oct 13, 2026): [attack.mitre.org/resources/versions/](https://attack.mitre.org/resources/versions/)
6. **MITRE D3FEND Ontology**: [d3fend.mitre.org/ontologies/d3fend.csv](https://d3fend.mitre.org/ontologies/d3fend.csv)
7. **NIST SP 800-61 Rev. 3** (April 2025): [csrc.nist.gov/pubs/sp/800/61/r3/final](https://csrc.nist.gov/pubs/sp/800/61/r3/final)
8. **NIST SP 800-82 Rev. 3** (*Guide to Operational Technology Security*): [csrc.nist.gov/pubs/sp/800/82/r3/final](https://csrc.nist.gov/pubs/sp/800/82/r3/final)
9. **CISA Known Exploited Vulnerabilities (KEV) Catalog** (`2026.11.27`, 1,808 CVEs): [known_exploited_vulnerabilities.json](https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json)
10. **IBM Security & Ponemon Institute, *Cost of a Data Breach Report 2026***: [PDF](https://assets.ibm.com/adobe/assets/urn:aaid:aem:21111142-1251-4369-86fb-57b82f5bb108/original/as/Cost%20of%20a%20Data%20Breach%20Report%202026.pdf)
11. **Verizon *2025 DBIR Executive Summary* & *2026 Manufacturing/Retail Snapshots***: [2025 PDF](https://www.verizon.com/business/resources/reports/dbir/2025-dbir-executive-summary.pdf) · [2026 Manufacturing PDF](https://www.verizon.com/business/resources/reports/2026-dbir-manufacturing-snapshot.pdf)
12. **ENISA *Threat Landscape 2026*** (Sep 2026, 8,257 incidents): [PDF](https://www.enisa.europa.eu/sites/default/files/2026-09/ENISA%20Threat%20Landscape%202026_Final.pdf)
