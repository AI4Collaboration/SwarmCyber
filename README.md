# SwarmCyber

**Can a large swarm of weaker AI attackers break through fewer, stronger AI defenders in realistic enterprise networks?**

SwarmCyber is a safe, pure-Python Red-vs-Blue cyber arena that scales independently to any team size (`1v1` to `32v32+`, symmetric or asymmetric) and saves full replayable traces so post-hoc metrics can be refined offline anytime.

## Research Plan

**1. 9 Realistic Enterprise Environments (3 × 3 Pre-Hoc Matrix)**
Built from [MITRE ATT&CK v20.1](https://attack.mitre.org/resources/versions/), [NIST SP 800-82r3](https://csrc.nist.gov/pubs/sp/800/82/r3/final), [OWASP Top 10:2025](https://owasp.org/projects/top-ten), and real [CISA KEV](https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json) CVEs (18 hosts, 4 zones each):

| Threat Goal \ Infrastructure | **Enterprise IT** | **Cloud & DevOps** | **OT / ICS** |
|---|---|---|---|
| **Covert Exfiltration** *(Confidentiality)* | PII Vault theft | S3 Data Lake & secrets | OT Historian & grid IP |
| **Supply-Chain & Integrity** *(Integrity)* | Clearing ledger tampering | CI/CD & container poisoning | Firmware & PLC tampering |
| **Ransomware & Disruption** *(Availability)* | Core ERP/DB ransomware | SaaS & snapshot wipe | SCADA/PLC operational halt |

**2. Built to Elicit Self-Organization**
Prompts are neutral (no forced roles). Agents must coordinate naturally because:
- **Partial visibility (`N ≥ 2`):** Blue splits across WAF / EDR / IAM / NetFlow alerts mixed with benign noise; Red splits across perimeter entry surfaces.
- **Distributed synergies:** Red gains from perimeter diversions, same-turn dual-control strikes, and multi-path stealth exfiltration; Blue gains from same-turn multi-layer containment (forensics → revoke persistence + rotate creds + firewall) while protecting live SLA.

**3. Four Asymmetric Controls**
- **Headcount (`R ≠ B`):** Many weak Red vs. few strong Blue (`8v2`, `16v4`, `32v1`) as well as `B >> R` and `N vs. N`.
- **Model gap:** Strong Blue defender vs. weaker OSS Red swarm.
- **Compute / Token ratio:** Cap Red to `1/2×`, `1/4×`, or `1/8×` of Blue's token budget or lower reasoning effort.
- **Pre-attack hardening (`blue_prep_turns`):** Blue first fixes and hardens the broken system for `K` turns, then Red attacks.

**4. Roadmap**
1. Build Arena v2 (9 grounded 18-host scenarios, asymmetric controls, 5 comm/C2 modes, scripted baselines).
2. Run calibration pilot (`3×3` cells + `16v2` + pre-hardening).
3. Run full OSS matrix (GLM / Kimi / DeepSeek) with 100% offline replay verification.
4. Iterate post-hoc self-organization metrics & counterfactual probes on saved traces.

## Safety
Pure in-memory JSON state machine—**no shell, no code execution, no real network packets, no real exploits** (enforced by AST tests in `tests/test_battle_engine.py`).

## Current Pilot v1 Status & Links
- **32 / 32** Pilot v1 matches (`1v1` to `32v32`) verified bit-for-bit (`python3 -m swarmcyber.battle.verify_all --root-dir results/battle`).
- **Docs:** [Full Plan](docs/research-plan.md) · [Standards Grounding](docs/grounding-and-taxonomy.md) · [Pilot v1 Results](docs/battle-design-and-results.md) · [20-Env Survey](docs/environment-survey.md)
