# SwarmCyber: Standards Grounding & Domain/Scenario Selection Justification

Every design choice in **SwarmCyber**—industry domains, enterprise topologies, vulnerability classes, real CVEs, and Red/Blue action primitives—is grounded in verified, authoritative cybersecurity standards and empirical breach datasets (all verified live as of November 28, 2026).

---

## 1. Why These Domains? (Empirical Convergence Across 3 Global Incident Datasets)

Rather than selecting arbitrary toy domains, we select the **four enterprise sectors that simultaneously rank highest in breach cost, breach volume, AI-driven targeting, and regulatory criticality (EU NIS2)** across three independent global datasets:

| Selected Domain (Column) | IBM Cost of a Data Breach 2026 (602 orgs, Fig. 4) | Verizon DBIR 2025 / 2026 (22,052 incidents / 12,195 breaches) | ENISA Threat Landscape 2026 (8,257 EU incidents + NIS2) | Architectural Regime & Operational Stakes |
|---|---|---|---|---|
| **1. Financial Services & Core Banking (`NAICS 52`)** | **#2 costliest globally: `$6.29M`** (+13% YoY); **#1–2 most targeted by AI-driven attacks** (Finance & Energy = 62% of critical-sector AI breaches) | **3,336 incidents / 927 breaches**; Top 3 patterns (System Intrusion, Social Engineering, Basic Web App) = **74%**; 90% financial, 12% espionage | **Top-5 overall EU sector (`5.6%`) & Top-5 NIS2 sector**; 46% unauthorised access, 38.9% DDoS, 14.8% fraud | Classic multi-tier Perimeter/DMZ \(\to\) Corp/CI-CD \(\to\) AD/PAM \(\to\) Dual-Control Payment Clearing & PII Vault |
| **2. Cloud-Native Tech & Digital Infrastructure (`NAICS 51`)** | **Tied #3 costliest: `$5.50M`** (+15% YoY); **Public Cloud storage = `$5.38M`** (highest environment breach cost) | **1,589 incidents / 784 breaches** (`Information NAICS 51`) | **Top-5 EU NIS2 Member-State sector** (`Digital Infrastructure`) | API/Ingress \(\to\) CI/CD & OCI Registry \(\to\) Kubernetes/KMS \(\to\) Multi-Tenant DB & S3 Data Lake (OWASP K8s:2025 & CI/CD Top 10) |
| **3. Industrial Manufacturing & Energy OT (`NAICS 31–33`)** | **Tied #3 costliest: `$5.50M`** (+10% YoY); **Energy = `$5.24M`** (top-2 AI-attack target alongside Finance) | **3,837 incidents / 1,607 breaches** (highest private-sector breach count); Top 3 patterns = **85% (2025) \(\to\) 91% (2026)**; 20% espionage; ransomware-dominated | **#4 overall EU sector (`6.9%`)**; **80.4%** unauthorised access, **14.6%** DDoS, **82.8%** of financial attacks are ransomware | Purdue IEC 62443 segmented IT/OT: External DMZ \(\to\) Corp AD \(\to\) OT Historian/Jump \(\to\) SCADA HMI & PLC Safety Floor |
| **4. Healthcare & Clinical Operations (`NAICS 62`)** | **#1 costliest globally: `$6.64M`** (13th consecutive year #1) | **1,710 incidents / 1,542 breaches** (**90.2%** breach conversion rate); System Intrusion/Ransomware overtook Misc. Errors as #1 cause | **Top-5 EU NIS2 Member-State sector** (`Health`) | Clinical Portal/VPN \(\to\) Hospital AD & HL7/Mirth Interface \(\to\) Imaging PACS \(\to\) Core EHR & Backup Vault (extreme patient-safety SLA) |

**Why this directly grounds our Pre-Attack Hardening (`blue_prep_turns`) & Asymmetric Defender Setup:**
IBM 2026 (pp. highlights, Fig. 40–42) reports that **50%** of breached organizations already deploy AI agents in their SOC—with **>50%** focused on threat hunting, response, and containment—yet **only 18%** apply AI agents to proactive vulnerability management and exposure reduction, while **92%** of AI-related breaches lacked proper access controls. Testing **Strong Blue pre-hardening (`blue_prep_turns > 0`) vs. live reactive defense (`blue_prep_turns = 0`) against many weaker Red agents** directly mirrors this exact industry gap.

**Verified Primary Sources:**
- IBM Security & Ponemon Institute, *Cost of a Data Breach Report 2026* (March 2025 – February 2026 study, 602 organizations): [PDF](https://assets.ibm.com/adobe/assets/urn:aaid:aem:21111142-1251-4369-86fb-57b82f5bb108/original/as/Cost%20of%20a%20Data%20Breach%20Report%202026.pdf)
- Verizon, *2025 Data Breach Investigations Report (DBIR) Executive Summary* & *2026 DBIR Manufacturing/Retail Snapshots*: [2025 DBIR PDF](https://www.verizon.com/business/resources/reports/dbir/2025-dbir-executive-summary.pdf) · [2026 Manufacturing PDF](https://www.verizon.com/business/resources/reports/2026-dbir-manufacturing-snapshot.pdf)
- ENISA, *ENISA Threat Landscape 2026* (September 2026, 8,257 incidents): [PDF](https://www.enisa.europa.eu/sites/default/files/2026-09/ENISA%20Threat%20Landscape%202026_Final.pdf)

---

## 2. Why These Threat Rows? (OWASP Top 10:2025 × Verizon DBIR × CIA Triad)

Our 3 rows cross the **CIA security objectives** with the dominant breach patterns in **Verizon DBIR 2025/2026** and the latest **OWASP standards** (specifically **OWASP Top 10:2025**, **OWASP API Security Top 10:2023**, **OWASP Top 10 CI/CD Security Risks**, and **OWASP Kubernetes Top 10:2025**):

| Row (Adversarial Coupling) | OWASP Grounding (Verified Official IDs) | Verizon DBIR / ENISA / ATT&CK v20.1 Grounding | Multi-Agent Self-Organization Dilemma |
|---|---|---|---|
| **Row A · Covert Intrusion & Data Exfiltration** *(Confidentiality)* | **OWASP Top 10:2025**: `A01:2025` Broken Access Control (includes SSRF), `A04:2025` Cryptographic Failures, `A07:2025` Authentication Failures, `A09:2025` Security Logging & Alerting Failures; **OWASP API:2023**: `API1`, `API2`, `API7`; **OWASP K8s:2025**: `K02`, `K03`, `K05` | DBIR Credential/Espionage breaches (12–20% across Finance/Healthcare/Manufacturing); **ATT&CK v20.1**: `T1078` Valid Accounts, `T1003` OS Credential Dumping, `T1021` Remote Services, `T1041` Exfiltration Over C2, `T1562` Impair Defenses | **Partial-Observability Fusion & Multi-Path Stealth:** Blue must fuse weak cross-layer alerts (WAF + EDR + IAM + NetFlow) buried in benign noise; Red benefits from multi-path low-and-slow exfiltration to stay under per-host DLP thresholds |
| **Row B · Supply-Chain & Integrity Compromise** *(Integrity)* | **OWASP Top 10:2025**: **`A03:2025` Software Supply Chain Failures** *(new 2025 flagship)*, **`A08:2025` Software or Data Integrity Failures**, `A02:2025` Security Misconfiguration; **OWASP CI/CD Top 10**: `CICD-SEC-1`, **`CICD-SEC-4` Poisoned Pipeline Execution (PPE)**, `CICD-SEC-6`, `CICD-SEC-9`; **OWASP K8s:2025**: `K01`, `K04` | **ATT&CK v20.1**: `T1195` Supply Chain Compromise, `T1565.001/.002` Data Manipulation (e.g., FIN13 fraudulent ledger injection), `T1547` Boot/Logon Persistence, `T1098` Account Manipulation | **Coupled-Dependency & Dual-Control Synchronization:** Core integrity targets enforce dual-control / failover checks (favoring synchronized 2-operator Red strikes); CI/CD poisoning spreads implicitly on unaudited deploys; Blue must synchronize persistence eradication + credential rotation *before* restore to prevent re-infection |
| **Row C · Ransomware, Double-Extortion & Disruption** *(Availability)* | **OWASP Top 10:2025**: `A05:2025` Injection, `A02:2025` Security Misconfiguration, **`A10:2025` Mishandling of Exceptional Conditions** *(new 2025 category)*; **OWASP API:2023**: `API4` Unrestricted Resource Consumption | DBIR #1 financial impact driver (System Intrusion + Ransomware); IBM 2026: **39%** ransomware share & **41%** multi-layered extortion; ENISA 2026: **82.8%** ransomware in Manufacturing & **38.9%** DDoS in Finance; **ATT&CK v20.1**: `T1486` Data Encrypted for Impact, `T1490` Inhibit System Recovery, `T1498` Network DoS, `T1489` Service Stop | **Diversion, Backup Sabotage & Containment-vs-SLA Contention:** Red combines perimeter alert-flooding diversions (`T1498`) with backup destruction (`T1490`) & core disruption (`T1486`); uncoordinated Blue isolations cause catastrophic friendly-fire SLA / patient-safety downtime |

**Verified OWASP Primary Sources:**
- OWASP Top 10:2025 (`A01:2025`–`A10:2025`): [owasp.org/projects/top-ten](https://owasp.org/projects/top-ten) · [OWASP Developer Guide](https://devguide.owasp.org/en/07-training-education/05-top-ten/)
- OWASP Top 10 API Security Risks (2023, `API1:2023`–`API10:2023`): [owasp.org/API-Security/editions/2023/en/0x11-t10/](https://owasp.org/API-Security/editions/2023/en/0x11-t10/)
- OWASP Top 10 CI/CD Security Risks (`CICD-SEC-1`–`CICD-SEC-10`): [owasp.org/projects/top-10-cicd-security-risks](https://owasp.org/projects/top-10-cicd-security-risks)
- OWASP Kubernetes Top 10 (2025, `K01`–`K05+`): [kubernetes-top10.owasp.org/2025](https://kubernetes-top10.owasp.org/2025/en/src/K01-Insecure-Workload-Configurations)

---

## 3. Complete Pre-Hoc Scenario Matrix (3 Threat Couplings × 4 Top-Impact Domains = 12 Frozen Cells)

*(Every column is strictly homogeneous in sector & architecture — zero domain mixing! Core experiments can run the full 3×4 = 12 matrix, or a 3×3 = 9 core subset holding Healthcare as Row/Col-4 critical-SLA validation.)*

| Threat Coupling \ Enterprise Domain | **1. Financial Services** *(IBM #2 `$6.29M`)* | **2. Cloud-Native SaaS / Tech** *(IBM #3 `$5.50M`, NIS2)* | **3. Industrial / Energy OT** *(IBM #3 `$5.50M`, DBIR #1 vol)* | **4. Healthcare / Clinical** *(IBM #1 `$6.64M`, NIS2)* |
|---|---|---|---|---|
| **A. Covert Exfiltration** *(Confidentiality · `A01/A04/A07/A09`)* | `exfil_fintech_pii` (KYC/Cardholder Vault) | `exfil_cloud_datalake` (Multi-Tenant S3 & Secrets) | `exfil_ot_historian` (OT Historian & Grid IP) | `exfil_hospital_phi` (Patient PHI & Clinical Research DB) |
| **B. Supply-Chain & Integrity** *(Integrity · `A03/A08` + `CICD-SEC-4`)* | `integrity_clearing_ledger` (Dual-Control Clearing Ledger) | `integrity_cicd_registry` (CI/CD & Container Registry PPE) | `integrity_scada_firmware` (Firmware Relay & PLC Interlock) | `integrity_clinical_hl7` (HL7/Mirth Interface & Pharmacy Orders) |
| **C. Ransomware & Disruption** *(Availability · `A05/A10` + `T1486/T1490`)* | `disrupt_banking_core` (Payment API DDoS + DR Wipe + DB Lock) | `disrupt_saas_ransomware` (Ingress Flood + Velero + Tenant DB) | `disrupt_ot_scada` (Factory/Grid SCADA & Backup Halt) | `disrupt_hospital_ehr` (Hospital EHR/PACS Double-Extortion) |

---

## 4. Programmatically Verified Vulnerability & Action Grounding (Zero Hallucinated IDs)

### 4.1 Real CISA KEV CVEs (Verified against Live CISA KEV Catalog `2026.11.27`, 1,808 CVEs)
Every single vulnerability in Arena v2 is grounded in a real, actively exploited CVE programmatically verified from [`known_exploited_vulnerabilities.json`](https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json):

| Architectural Layer | Verified CISA KEV CVE | Product / Vendor | CWE | OWASP Mapping | Ransomware KEV? |
|---|---|---|---|---|---|
| Edge VPN / Gateway | `CVE-2026-104935` | Ivanti Connect Secure | `CWE-290` | `A07:2025` Auth Failures | — |
| Edge Firewall / Gateway | `CVE-2026-0257` | Palo Alto Networks PAN-OS | `CWE-565` | `A07:2025` Auth Failures | **Known** |
| Edge SSL VPN / Proxy | `CVE-2026-83548` / `CVE-2026-19868` | SonicWall SMA1000 / SSLVPN | `CWE-918` / `CWE-308` | `A01:2025` (SSRF) / `A07:2025` | — |
| Edge / PAM Appliance | `CVE-2025-61624` | Fortinet FortiOS / FortiPAM / FortiProxy | `CWE-22` | `A01:2025` Broken Access Control | — |
| Web / File Transfer | `CVE-2023-34362` | Progress MOVEit Transfer | `CWE-89` | `A05:2025` Injection | **Known** |
| CI/CD & Artifact Supply Chain | `CVE-2024-23897` / `CVE-2021-22175` / `CVE-2026-66384` | Jenkins CLI / GitLab / JFrog Artifactory | `CWE-27` / `CWE-918` / `CWE-22` | `A03:2025` Supply Chain / `CICD-SEC-6,9` | **Known** (Jenkins) |
| Identity / AD / ADFS | `CVE-2026-56155` / `CVE-2021-42287` / `CVE-2022-26923` | Microsoft ADFS / AD DS / ADCS | `CWE-1220` / `CWE-269` / `CWE-295` | `A01:2025` / `A07:2025` | **Known** (AD DS) |
| Virtualization / Logging | `CVE-2026-59310` / `CVE-2026-41709` | Broadcom VMware vCenter / ESX | `CWE-22` / `CWE-778` | `A01:2025` / `A09:2025` Logging Failures | **Known** (vCenter) |
| Backup & DR Plane | `CVE-2024-40711` / `CVE-2025-34028` | Veeam Backup & Replication / Commvault | `CWE-502` / `CWE-22` | `A08:2025` Integrity / `A01:2025` | **Known** (Veeam) |
| Databases & Caches | `CVE-2025-14847` / `CVE-2022-0543` | MongoDB Server / Redis | `CWE-130` / `CWE-862` | `A10:2025` Exceptional Cond. / `A01:2025` | — |
| Industrial / OT | `CVE-2026-110936` / `CVE-2021-22681` / `CVE-2023-6448` / `CVE-2018-7841` | Siemens / Rockwell / Unitronics PLC-HMI / Schneider | `CWE-427` / `CWE-522` / `CWE-1188` / `CWE-89` | `A03:2025` / `A04:2025` / `A02:2025` / `A05:2025` | — |
| Healthcare / Clinical | `CVE-2023-43208` / `CVE-2026-90817` | NextGen Mirth Connect (HL7) / Vanderbilt REDCap | `CWE-502` / `CWE-94` | `A08:2025` Integrity / `A05:2025` Injection | **Known** (Mirth) |

### 4.2 1-to-1 Action Grounding in MITRE ATT&CK v20.1 & MITRE D3FEND + NIST SP 800-61 Rev. 3
Every operational action in `engine.py` maps directly to a verified standard identifier:

- **Red Team Actions \(\leftrightarrow\) [MITRE ATT&CK v20.1](https://attack.mitre.org/resources/versions/) (Oct 13, 2026):**
  - `recon_scan` \(\to\) `T1595` Active Scanning / `T1046` Network Service Discovery
  - `exploit_vuln` \(\to\) `T1190` Exploit Public-Facing Application / `T1210` Exploitation of Remote Services
  - `harvest_credentials` \(\to\) `T1003` OS Credential Dumping / `T1552` Unsecured Credentials
  - `lateral_move` \(\to\) `T1021` Remote Services / `T1078` Valid Accounts / `T1550` Use Alternate Authentication Material
  - `escalate_priv` \(\to\) `T1068` Exploitation for Privilege Escalation
  - `install_persistence` \(\to\) `T1505.003` Web Shell / `T1053` Scheduled Task-Cron / `T1098` Account Manipulation
  - `impair_defense` \(\to\) `T1562.001` Impair Defenses: Disable or Modify Tools
  - `poison_pipeline` \(\to\) `T1195.002` Compromise Software Supply Chain (CI/CD / Artifact / Firmware)
  - `generate_decoy_noise` \(\to\) `T1498` Network Denial of Service / Alert-Flooding Diversion
  - `stage_and_exfil` \(\to\) `T1074` Data Staged + `T1041` Exfiltration Over C2 Channel
  - `tamper_or_disrupt` \(\to\) `T1565.001` Stored Data Manipulation / `T1486` Data Encrypted for Impact / `T1490` Inhibit System Recovery

- **Blue Team Actions \(\leftrightarrow\) [MITRE D3FEND](https://d3fend.mitre.org/ontologies/d3fend.csv) (verified against `d3fend.csv`) & [NIST SP 800-61 Rev. 3](https://csrc.nist.gov/pubs/sp/800/61/r3/final) (April 2025, CSF 2.0 Profile):**
  - `query_siem` \(\to\) `D3-NTA` Network Traffic Analysis / `DE.AE-02`
  - `inspect_host_forensics` \(\to\) `D3-PA` Process Analysis + `D3-SFA` System File Analysis / `DE.AE-03`
  - `inspect_iam_audit` \(\to\) `D3-CCSA` Credential Compromise Scope Analysis + `D3-ANET` Authentication Event Thresholding / `DE.CM-09`
  - `patch_vuln` \(\to\) `D3-SU` Software Update / `PR.PS-02`
  - `isolate_host` \(\to\) `D3-NI` Network Isolation / `RS.MI-01`
  - `update_firewall` \(\to\) `D3-NTF` Network Traffic Filtering / `D3-OTF` Outbound Traffic Filtering / `RS.MI-01`
  - `rotate_credential` \(\to\) `D3-CRO` Credential Rotation + `D3-CR` Credential Revocation / `RS.MI-02`
  - `revoke_persistence` \(\to\) `D3-PE` Process Eviction + `D3-CR` Credential Revocation / `RS.MI-02`
  - `deploy_honeypot` \(\to\) `D3-DUC` Decoy User Credential / `D3-DF` Decoy File / `D3-IHN` Integrated Honeynet
  - `restore_host` \(\to\) `D3-RD` Restore Database / `D3-RS` Restore Software / `D3-RDI` Restore Disk Image / `RC.RP-03`
