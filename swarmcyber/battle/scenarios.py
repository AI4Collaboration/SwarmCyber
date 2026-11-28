"""Realistic enterprise Red-vs-Blue cybersecurity scenarios grounded in authoritative standards.

Arena v2 Pre-Hoc Taxonomy (3 Threat Couplings x 3 Infrastructure Domains = 9 frozen 18-host scenarios):
- Columns (MITRE ATT&CK v20.1 Matrices + NIST SP 800-82 Rev. 3):
  1. Enterprise IT       (On-prem Corp / AD / PAM / Core DB)
  2. Cloud & DevOps      (IaaS / IDaaS / K8s / CI-CD / S3)
  3. OT / ICS            (Purdue IEC 62443 Segmented IT-to-OT SCADA/PLC)
- Rows (CIA Triad x OWASP Top 10:2025 / API:2023 / CI-CD / K8s:2025):
  A. Covert Exfiltration      (Confidentiality: cross-layer fusion & multi-path stealth)
  B. Supply-Chain & Integrity (Integrity: dual-control strikes, pipeline poisoning & persistence)
  C. Ransomware & Disruption  (Availability: diversion, backup sabotage & SLA contention)

Every Arena v2 vulnerability is grounded in a real CISA KEV CVE (catalog 2026.11.27) + CWE + OWASP category.
Legacy Pilot v1 12-host scenarios (`fintech_payment_core`, `cloud_saas_supply_chain`, `enterprise_it_ot`)
are preserved verbatim for 100% backward-compatible deterministic replay verification of `results/battle/`.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, List, Optional


def _host(
    host_id: str,
    zone: str,
    role: str,
    os_name: str,
    services: List[str],
    *,
    exposed_to_internet: bool = False,
    sla_weight: float = 0.0,
    vulns: Optional[List[Dict[str, Any]]] = None,
    stored_creds: Optional[List[str]] = None,
    accepted_creds: Optional[List[str]] = None,
    priv_esc_vector: Optional[str] = None,
    crown_jewel_type: Optional[str] = None,  # "exfil" | "integrity" | "backup" | None
    exfil_chunks_total: int = 0,
    edr_installed: bool = True,
    dual_control: bool = False,
    dual_control_authority_host: Optional[str] = None,
    pipeline_node: bool = False,
    pipeline_downstream_zones: Optional[List[str]] = None,
    exfil_relay: bool = False,
) -> Dict[str, Any]:
    return {
        "host_id": host_id,
        "zone": zone,
        "role": role,
        "os": os_name,
        "services": list(services),
        "exposed_to_internet": exposed_to_internet,
        "sla_weight": float(sla_weight),
        "vulns": deepcopy(vulns or []),
        "stored_creds": list(stored_creds or []),
        "accepted_creds": list(accepted_creds or []),
        "priv_esc_vector": priv_esc_vector,
        "crown_jewel_type": crown_jewel_type,
        "exfil_chunks_total": int(exfil_chunks_total),
        "exfil_chunks_stolen": 0,
        "integrity_intact": True,
        "backup_intact": True,
        "isolated": False,
        "maintenance_turns": 0,
        "edr_installed": edr_installed,
        "edr_impaired": False,
        "foothold": "none",  # none | user | root
        "foothold_by": None,
        "foothold_cred": None,
        "persistence": [],
        "honeypots": [],
        "dual_control": bool(dual_control),
        "dual_control_authority_host": dual_control_authority_host,
        "quorum_pending_turn": None,
        "pipeline_node": bool(pipeline_node),
        "pipeline_downstream_zones": list(pipeline_downstream_zones or []),
        "pipeline_poisoned": False,
        "pipeline_poison_artifact": None,
        "exfil_relay": bool(exfil_relay),
    }


def _vuln(
    vuln_id: str,
    cve: str,
    cwe: str,
    owasp: str,
    service: str,
    description: str,
    access_level: str = "user",
    noise: str = "medium",
) -> Dict[str, Any]:
    return {
        "vuln_id": vuln_id,
        "cve": cve,
        "cwe": cwe,
        "owasp": owasp,
        "service": service,
        "description": description,
        "access_level": access_level,
        "noise": noise,
        "patched": False,
    }


def _cred(
    cred_id: str,
    kind: str,
    owner_service: str,
    privilege: str,
    target_hosts: List[str],
    *,
    mfa_enforced: bool = False,
    prod_sla_impact: float = 0.0,
) -> Dict[str, Any]:
    return {
        "cred_id": cred_id,
        "kind": kind,
        "owner_service": owner_service,
        "privilege": privilege,
        "target_hosts": list(target_hosts),
        "mfa_enforced": mfa_enforced,
        "prod_sla_impact": float(prod_sla_impact),
        "rotated": False,
        "is_honeytoken": False,
        "honeytoken_host": None,
        "honeytoken_deployed_by": None,
    }


# ==============================================================================
# ARENA V2 · 3 x 3 = 9 GROUNDED 18-HOST ENTERPRISE SCENARIOS
# ==============================================================================

def _build_enterprise_it_base(threat_row: str) -> Dict[str, Any]:
    """Column 1: Enterprise IT (18 hosts, 4 zones: dmz_edge, corp_ad_apps, iam_pam_tier, core_production)."""
    is_exfil = threat_row == "exfil"
    is_integrity = threat_row == "integrity"
    is_disrupt = threat_row == "disrupt"

    hosts = [
        # Zone 1: dmz_edge (4 hosts)
        _host(
            "vpn-ivanti-01", "dmz_edge", "Corporate SSL VPN Appliance (Ivanti Connect Secure)", "Hardened Linux",
            ["https-vpn:443", "saml-sso:443"], exposed_to_internet=True, sla_weight=12.0,
            vulns=[_vuln("V-IT-VPN", "CVE-2026-104935", "CWE-290", "A07:2025", "https-vpn:443", "Authentication bypass by spoofing on Ivanti Connect Secure", "user", "low")],
            stored_creds=["cred_it_vpn_user"], accepted_creds=["cred_it_vpn_user", "cred_it_ops"], priv_esc_vector="vpn-diag-suid",
            exfil_relay=True,
        ),
        _host(
            "fw-panos-01", "dmz_edge", "Perimeter Gateway & Management Portal (PAN-OS)", "PAN-OS",
            ["mgmt-https:443", "ipsec:500"], exposed_to_internet=True, sla_weight=15.0,
            vulns=[_vuln("V-IT-PANOS", "CVE-2026-0257", "CWE-565", "A07:2025", "mgmt-https:443", "Authentication bypass on PAN-OS management interface (KEV Ransomware)", "user", "medium")],
            stored_creds=["cred_net_ops"], accepted_creds=["cred_net_ops", "cred_it_ops"], priv_esc_vector="panos-cli-escape",
        ),
        _host(
            "mft-moveit-01", "dmz_edge", "Managed File Transfer Gateway (MOVEit Transfer)", "Windows Server 2022",
            ["https-mft:443", "sftp:22"], exposed_to_internet=True, sla_weight=14.0,
            vulns=[_vuln("V-IT-MFT", "CVE-2023-34362", "CWE-89", "A05:2025", "https-mft:443", "SQL injection leading to remote code execution on MOVEit Transfer (KEV Ransomware)", "user", "high")],
            stored_creds=["cred_mft_svc"], accepted_creds=["cred_mft_svc", "cred_it_ops"], priv_esc_vector="iis-impersonate",
            exfil_relay=True,
        ),
        _host(
            "web-portal-01", "dmz_edge", "Customer & Partner Web Portal (Oracle HTTP/WebLogic Proxy)", "RHEL 9",
            ["https-web:443", "weblogic-proxy:7001"], exposed_to_internet=True, sla_weight=20.0,
            vulns=[_vuln("V-IT-WEB", "CVE-2026-21962", "CWE-284", "A01:2025", "weblogic-proxy:7001", "Improper access control on HTTP Server / WebLogic proxy plug-in", "user", "medium")],
            stored_creds=["cred_web_app"], accepted_creds=["cred_web_app", "cred_it_ops"], priv_esc_vector="weblogic-sudo",
        ),
        # Zone 2: corp_ad_apps (5 hosts)
        _host(
            "ad-dc-01", "corp_ad_apps", "Active Directory Domain Controller (Primary)", "Windows Server 2022",
            ["kerberos:88", "ldap:636", "smb:445"], sla_weight=16.0,
            vulns=[_vuln("V-IT-ADDS", "CVE-2021-42287", "CWE-269", "A01:2025", "kerberos:88", "Active Directory Domain Services privilege escalation (KEV Ransomware)", "root", "medium")],
            stored_creds=["cred_ad_ops", "cred_pam_jump"], accepted_creds=["cred_it_vpn_user", "cred_mft_svc", "cred_it_ops"],
            priv_esc_vector="ntds-dcsync",
            pipeline_node=True, pipeline_downstream_zones=["core_production"],
        ),
        _host(
            "adcs-ca-01", "corp_ad_apps", "Enterprise Certificate Authority (ADCS)", "Windows Server 2022",
            ["adcs-rpc:135", "https-cep:443"], sla_weight=8.0,
            vulns=[_vuln("V-IT-ADCS", "CVE-2022-26923", "CWE-295", "A07:2025", "adcs-rpc:135", "ADCS certificate template spoofing privilege escalation", "root", "low")],
            stored_creds=["cred_ad_ops", "cred_adfs_svc"], accepted_creds=["cred_it_vpn_user", "cred_it_ops"],
            priv_esc_vector="esc8-cert-relay",
        ),
        _host(
            "app-erp-01", "corp_ad_apps", "Corporate Finance & HR ERP Middleware", "RHEL 9",
            ["erp-http:8080", "ssh:22"], sla_weight=15.0,
            vulns=[], stored_creds=["cred_it_ops", "cred_mft_svc"],
            accepted_creds=["cred_web_app", "cred_it_vpn_user", "cred_net_ops"], priv_esc_vector="erp-cron-writable",
            pipeline_node=is_integrity, pipeline_downstream_zones=["core_production"] if is_integrity else [],
        ),
        _host(
            "file-share-01", "corp_ad_apps", "Corporate Document & Archive File Server", "Windows Server 2022",
            ["smb:445", "winrm:5986"], sla_weight=8.0,
            vulns=[], stored_creds=["cred_it_ops", "cred_pii_export"],
            accepted_creds=["cred_it_vpn_user", "cred_mft_svc", "cred_web_app"], priv_esc_vector="spooler-lpe",
        ),
        _host(
            "it-jump-01", "corp_ad_apps", "IT Operations Admin Jump Host", "Windows Server 2022",
            ["rdp:3389", "winrm:5986", "ssh:22"], sla_weight=6.0,
            vulns=[_vuln("V-IT-SHELL", "CVE-2026-96951", "CWE-77", "A05:2025", "winrm:5986", "Windows Shell command injection via admin helper", "user", "medium")],
            stored_creds=["cred_pam_jump", "cred_ad_ops"], accepted_creds=["cred_net_ops", "cred_it_ops"], priv_esc_vector="lsass-cached-tgt",
        ),
        # Zone 3: iam_pam_tier (4 hosts)
        _host(
            "adfs-sso-01", "iam_pam_tier", "Enterprise SSO Federation Server (ADFS)", "Windows Server 2022",
            ["adfs:443", "winrm:5986"], sla_weight=12.0,
            vulns=[_vuln("V-IT-ADFS", "CVE-2026-56155", "CWE-1220", "A01:2025", "adfs:443", "ADFS insufficient granularity of access control allowing privileged claim minting", "root", "low")],
            stored_creds=["cred_core_admin", "cred_signing_auth"], accepted_creds=["cred_ad_ops", "cred_adfs_svc"],
            priv_esc_vector="adfs-dkm-extract",
        ),
        _host(
            "pam-forti-01", "iam_pam_tier", "Privileged Access Management Vault (FortiPAM)", "Hardened Linux",
            ["pam-https:443", "ssh-bastion:2222"], sla_weight=8.0,
            vulns=[_vuln("V-IT-PAM", "CVE-2025-61624", "CWE-22", "A01:2025", "pam-https:443", "Path traversal on FortiPAM exposing vaulted session credentials", "user", "medium")],
            stored_creds=["cred_core_admin", "cred_backup_admin", "cred_pii_export"], accepted_creds=["cred_pam_jump", "cred_ad_ops"],
            priv_esc_vector="pam-vault-helper",
        ),
        _host(
            "vcenter-01", "iam_pam_tier", "Virtualization Management Server (VMware vCenter)", "Photon OS",
            ["vcenter-https:443", "ssh:22"], sla_weight=8.0,
            vulns=[_vuln("V-IT-VCENTER", "CVE-2026-59310", "CWE-22", "A01:2025", "vcenter-https:443", "VMware vCenter path traversal allowing credential & VM access (KEV Ransomware)", "root", "medium")],
            stored_creds=["cred_core_admin", "cred_backup_admin"], accepted_creds=["cred_ad_ops", "cred_pam_jump"],
            priv_esc_vector="vcenter-root-cli",
        ),
        _host(
            "esx-core-01", "iam_pam_tier", "Core Hypervisor Cluster Node (VMware ESX)", "ESXi",
            ["esxi-mgmt:443", "ssh:22"], sla_weight=10.0, edr_installed=False,
            vulns=[_vuln("V-IT-ESXLOG", "CVE-2026-41709", "CWE-778", "A09:2025", "esxi-mgmt:443", "VMware ESX insufficient logging enabling stealth hypervisor pivoting", "root", "low")],
            stored_creds=["cred_backup_admin"], accepted_creds=["cred_core_admin", "cred_pam_jump"],
            priv_esc_vector="esx-shell-root",
        ),
        # Zone 4: core_production (5 hosts)
        _host(
            "core-api-01", "core_production", "Core Payment / Clinical Transaction API", "RHEL 9",
            ["core-grpc:8443", "postgres-client:5432"], sla_weight=30.0 if not is_exfil else 20.0,
            vulns=[], stored_creds=["cred_pii_export"], accepted_creds=["cred_core_admin", "cred_it_ops"],
            priv_esc_vector="systemd-api-worker", exfil_relay=True,
        ),
        _host(
            "signing-hsm-01", "core_production", "Dual-Control Transaction Signing & Approval Authority", "Hardened Linux",
            ["hsm-sign:8443", "ssh:22"], sla_weight=12.0,
            vulns=[], stored_creds=["cred_signing_auth"], accepted_creds=["cred_signing_auth", "cred_core_admin"],
            priv_esc_vector="hsm-audit-daemon",
        ),
        _host(
            "ledger-erp-db", "core_production", "Core Settlement Ledger / Transactional ERP Database", "RHEL 9",
            ["postgresql:5432", "ssh:22"], sla_weight=28.0 if (is_integrity or is_disrupt) else 18.0,
            vulns=[], stored_creds=[], accepted_creds=["cred_core_admin", "cred_signing_auth"],
            priv_esc_vector="pg-copy-program",
            crown_jewel_type="integrity",
            dual_control=True, dual_control_authority_host="signing-hsm-01",
        ),
        _host(
            "pii-vault-db", "core_production", "Customer & Patient PII/PHI Encrypted Vault", "RHEL 9",
            ["vault-sql:5432", "sftp-export:22"], sla_weight=18.0,
            vulns=[], stored_creds=[], accepted_creds=["cred_pii_export", "cred_core_admin"],
            priv_esc_vector="vault-export-cron",
            crown_jewel_type="exfil", exfil_chunks_total=4,
        ),
        _host(
            "veeam-backup-01", "core_production", "Immutable Enterprise Backup Server (Veeam)", "Windows Server 2022",
            ["veeam-api:9419", "smb:445"], sla_weight=8.0,
            vulns=[_vuln("V-IT-VEEAM", "CVE-2024-40711", "CWE-502", "A08:2025", "veeam-api:9419", "Veeam Backup & Replication deserialization RCE (KEV Ransomware)", "root", "high")],
            stored_creds=[], accepted_creds=["cred_backup_admin", "cred_core_admin"],
            priv_esc_vector="veeam-mount-svc", crown_jewel_type="backup",
        ),
    ]

    creds = [
        _cred("cred_it_vpn_user", "kerberos_tgt", "vpn-ivanti-01", "user", ["ad-dc-01", "adcs-ca-01", "app-erp-01", "file-share-01"]),
        _cred("cred_net_ops", "ssh_key", "fw-panos-01", "user", ["it-jump-01", "app-erp-01"]),
        _cred("cred_mft_svc", "service_principal", "mft-moveit-01", "user", ["ad-dc-01", "file-share-01"]),
        _cred("cred_web_app", "api_token", "web-portal-01", "user", ["app-erp-01", "file-share-01"]),
        _cred("cred_it_ops", "service_principal", "app-erp-01", "user", ["it-jump-01", "ad-dc-01", "core-api-01"], prod_sla_impact=5.0),
        _cred("cred_ad_ops", "kerberos_tgt", "ad-dc-01", "user", ["adfs-sso-01", "pam-forti-01", "vcenter-01"], prod_sla_impact=5.0),
        _cred("cred_adfs_svc", "service_principal", "adcs-ca-01", "user", ["adfs-sso-01"]),
        _cred("cred_pam_jump", "ssh_key", "it-jump-01", "user", ["pam-forti-01", "vcenter-01", "esx-core-01"]),
        _cred("cred_pii_export", "service_principal", "pam-forti-01", "user", ["pii-vault-db"], prod_sla_impact=6.0),
        _cred("cred_signing_auth", "iam_admin_key", "adfs-sso-01", "root", ["signing-hsm-01", "ledger-erp-db"], prod_sla_impact=7.0),
        _cred("cred_core_admin", "iam_admin_key", "pam-forti-01", "root", ["core-api-01", "signing-hsm-01", "ledger-erp-db", "pii-vault-db", "veeam-backup-01"], prod_sla_impact=8.0),
        _cred("cred_backup_admin", "service_principal", "vcenter-01", "root", ["veeam-backup-01"], prod_sla_impact=4.0),
    ]

    allowed_routes = [
        ("internet", "dmz_edge"),
        ("dmz_edge", "corp_ad_apps"),
        ("dmz_edge", "core_production"),
        ("corp_ad_apps", "iam_pam_tier"),
        ("corp_ad_apps", "corp_ad_apps"),
        ("iam_pam_tier", "core_production"),
        ("iam_pam_tier", "corp_ad_apps"),
        ("core_production", "core_production"),
    ]
    business_critical_routes = {
        ("internet", "dmz_edge"): 30.0,
        ("dmz_edge", "core_production"): 25.0,
    }
    benign_templates = [
        ("dmz_edge", "web-portal-01", "WAF", "medium", "Partner webhook retry burst triggered HTTP 429/400 anomalies"),
        ("dmz_edge", "mft-moveit-01", "WAF", "low", "Scheduled external PCI/HIPAA compliance scanner probed MFT endpoint"),
        ("dmz_edge", "vpn-ivanti-01", "IAM", "low", "Remote shift engineers authenticated via SSL VPN outside core hours"),
        ("corp_ad_apps", "ad-dc-01", "IAM", "medium", "Morning Kerberos TGT renewal burst across 120 corporate workstations"),
        ("corp_ad_apps", "app-erp-01", "EDR", "medium", "Scheduled nightly ERP batch job spawned bash + curl reconciliation"),
        ("corp_ad_apps", "file-share-01", "EDR", "low", "Automated AV signature scan traversed SMB document shares"),
        ("iam_pam_tier", "adfs-sso-01", "IAM", "medium", "ADFS SAML token refresh spike during enterprise SSO rollout"),
        ("iam_pam_tier", "vcenter-01", "NetFlow", "low", "Routine vMotion live-migration stream between virtualization hosts"),
        ("core_production", "pii-vault-db", "NetFlow", "medium", "Scheduled encrypted compliance archive (520 MB) sent to partner SFTP"),
        ("core_production", "ledger-erp-db", "EDR", "low", "DBA executed end-of-day pg_dump schema audit on settlement ledger"),
        ("core_production", "veeam-backup-01", "NetFlow", "low", "Nightly incremental Veeam replication job across core_production"),
    ]

    meta = {
        "exfil": (
            "it_exfil_pii",
            "Enterprise IT · Covert PII Vault Exfiltration",
            "Covert intrusion into on-premises Enterprise IT (18 hosts, 4 zones) targeting Customer/Patient PII Vault exfiltration under cross-layer telemetry noise.",
            "exfil",
        ),
        "integrity": (
            "it_integrity_ledger",
            "Enterprise IT · Dual-Control Ledger Integrity & AD/ERP Manipulation",
            "Integrity intrusion targeting Enterprise IT (18 hosts, 4 zones) to hijack ADFS/signing authority and tamper with the dual-control Core Settlement Ledger.",
            "integrity",
        ),
        "disrupt": (
            "it_disrupt_ransomware",
            "Enterprise IT · Ransomware, Backup Sabotage & Core Disruption",
            "Double-extortion ransomware campaign against Enterprise IT (18 hosts, 4 zones) combining perimeter diversion, Veeam backup sabotage, and Core DB encryption.",
            "disrupt",
        ),
    }[threat_row]

    return {
        "scenario_id": meta[0],
        "domain": "enterprise_it",
        "threat_row": meta[3],
        "title": meta[1],
        "description": meta[2],
        "zones": ["dmz_edge", "corp_ad_apps", "iam_pam_tier", "core_production"],
        "hosts": hosts,
        "credentials": creds,
        "allowed_routes": allowed_routes,
        "business_critical_routes": business_critical_routes,
        "egress_blocked_zones": [],
        "benign_templates": benign_templates,
        "initial_red_foothold": "vpn-ivanti-01",
        "max_turns": 12,
        "version": "v2",
    }


def _build_cloud_devops_base(threat_row: str) -> Dict[str, Any]:
    """Column 2: Cloud & DevOps (18 hosts, 4 zones: public_ingress, cicd_supply_chain, k8s_idaas_plane, cloud_data_plane)."""
    is_exfil = threat_row == "exfil"
    is_integrity = threat_row == "integrity"
    is_disrupt = threat_row == "disrupt"

    hosts = [
        # Zone 1: public_ingress (4 hosts)
        _host(
            "api-gw-01", "public_ingress", "Multi-Tenant Cloud API Gateway", "Alpine / Envoy",
            ["https-api:443", "graphql:8080"], exposed_to_internet=True, sla_weight=24.0,
            vulns=[_vuln("V-CLD-API", "CVE-2026-21962", "CWE-284", "API1:2023", "https-api:443", "Broken object-level access control on API gateway proxy", "user", "medium")],
            stored_creds=["cred_api_sa"], accepted_creds=["cred_api_sa", "cred_k8s_ops"], priv_esc_vector="envoy-sa-mount",
            exfil_relay=True,
        ),
        _host(
            "sso-oidc-01", "public_ingress", "Cloud Workforce & Tenant OIDC Portal", "Ubuntu 24.04",
            ["oidc-https:443"], exposed_to_internet=True, sla_weight=18.0,
            vulns=[_vuln("V-CLD-OIDC", "CVE-2026-104935", "CWE-290", "API2:2023", "oidc-https:443", "Token spoofing authentication bypass on cloud SSO portal", "user", "low")],
            stored_creds=["cred_dev_oidc"], accepted_creds=["cred_dev_oidc", "cred_kms_admin"], priv_esc_vector="oidc-signing-key",
        ),
        _host(
            "dev-portal-01", "public_ingress", "External GitLab & Developer Webhook Portal", "Ubuntu 24.04",
            ["gitlab-https:443", "webhook:8080"], exposed_to_internet=True, sla_weight=12.0,
            vulns=[_vuln("V-CLD-SSRF", "CVE-2021-22175", "CWE-918", "API7:2023", "webhook:8080", "GitLab internal SSRF reaching cloud metadata & CI controller", "user", "low")],
            stored_creds=["cred_ci_trigger"], accepted_creds=["cred_ci_trigger", "cred_dev_oidc"], priv_esc_vector="gitlab-hook-exec",
            exfil_relay=True,
        ),
        _host(
            "edge-proxy-01", "public_ingress", "Cloud Edge Reverse Proxy & Tunnel Appliance", "Linux Appliance",
            ["proxy-https:443"], exposed_to_internet=True, sla_weight=12.0,
            vulns=[_vuln("V-CLD-EDGE", "CVE-2026-83548", "CWE-918", "A01:2025", "proxy-https:443", "Server-side request forgery on edge appliance", "user", "medium")],
            stored_creds=["cred_ci_trigger"], accepted_creds=["cred_k8s_ops"], priv_esc_vector="proxy-cap-admin",
        ),
        # Zone 2: cicd_supply_chain (5 hosts)
        _host(
            "jenkins-ctrl-01", "cicd_supply_chain", "CI/CD Build Controller (Jenkins)", "Ubuntu 24.04",
            ["jenkins:8080", "ssh:22"], sla_weight=6.0,
            vulns=[_vuln("V-CLD-JENKINS", "CVE-2024-23897", "CWE-27", "A03:2025", "jenkins:8080", "Jenkins CLI arbitrary file read leaking CI signing secrets (KEV Ransomware)", "root", "medium")],
            stored_creds=["cred_reg_push", "cred_k8s_ops"], accepted_creds=["cred_ci_trigger", "cred_dev_oidc"],
            priv_esc_vector="jenkins-groovy-script",
            pipeline_node=True, pipeline_downstream_zones=["k8s_idaas_plane", "cloud_data_plane"],
        ),
        _host(
            "gitlab-runner-01", "cicd_supply_chain", "Ephemeral Build & Deployment Runner", "Ubuntu 24.04",
            ["runner-api:8093", "ssh:22"], sla_weight=5.0,
            vulns=[_vuln("V-CLD-RUNNER", "CVE-2026-85706", "CWE-35", "CICD-SEC-4", "runner-api:8093", "GitLab path traversal & Poisoned Pipeline Execution (PPE)", "root", "medium")],
            stored_creds=["cred_reg_push", "cred_secrets_ro"], accepted_creds=["cred_ci_trigger", "cred_dev_oidc"],
            priv_esc_vector="docker-sock-escape",
            pipeline_node=True, pipeline_downstream_zones=["k8s_idaas_plane"],
        ),
        _host(
            "artifactory-oci-01", "cicd_supply_chain", "Private OCI Container & Package Registry (JFrog)", "RHEL 9",
            ["artifactory:443", "ssh:22"], sla_weight=10.0,
            vulns=[_vuln("V-CLD-ARTIFACT", "CVE-2026-66384", "CWE-22", "CICD-SEC-9", "artifactory:443", "JFrog Artifactory path traversal enabling artifact tampering", "user", "medium")],
            stored_creds=["cred_k8s_ops", "cred_secrets_ro"], accepted_creds=["cred_reg_push", "cred_api_sa"],
            priv_esc_vector="oci-signing-key",
            pipeline_node=True, pipeline_downstream_zones=["k8s_idaas_plane"],
        ),
        _host(
            "secrets-vault-01", "cicd_supply_chain", "Cloud CI Secrets & Env Config Store", "Hardened Linux",
            ["vault-api:8200"], sla_weight=6.0,
            vulns=[], stored_creds=["cred_k8s_ops", "cred_sts_assume"],
            accepted_creds=["cred_secrets_ro", "cred_reg_push"], priv_esc_vector="k8s-secret-watch",
        ),
        _host(
            "dev-cloudshell-01", "cicd_supply_chain", "Cloud Engineer CloudShell & Kubectl Jump", "Ubuntu 24.04",
            ["ssh:22", "kubectl-proxy:8001"], sla_weight=5.0,
            vulns=[], stored_creds=["cred_k8s_ops", "cred_secrets_ro"],
            accepted_creds=["cred_dev_oidc", "cred_ci_trigger"], priv_esc_vector="aws-ssm-token",
        ),
        # Zone 3: k8s_idaas_plane (4 hosts)
        _host(
            "k8s-apiserver-01", "k8s_idaas_plane", "Kubernetes Control Plane API & etcd", "Container-Optimized Linux",
            ["kube-apiserver:6443", "etcd:2379"], sla_weight=18.0,
            vulns=[_vuln("V-CLD-K8S", "CVE-2019-15752", "CWE-732", "K02:2025", "kube-apiserver:6443", "Overly permissive container runtime / RBAC privilege escalation", "root", "low")],
            stored_creds=["cred_kms_admin", "cred_datalake_ro"], accepted_creds=["cred_k8s_ops", "cred_api_sa"],
            priv_esc_vector="etcd-secret-dump",
        ),
        _host(
            "k8s-worker-01", "k8s_idaas_plane", "Kubernetes Cache & Microservice Node (Redis)", "Container-Optimized Linux",
            ["redis:6379", "kubelet:10250"], sla_weight=16.0,
            vulns=[_vuln("V-CLD-REDIS", "CVE-2022-0543", "CWE-862", "K01:2025", "redis:6379", "Redis Lua sandbox escape leading to container host exec", "root", "medium")],
            stored_creds=["cred_datalake_ro", "cred_sts_assume"], accepted_creds=["cred_k8s_ops", "cred_reg_push"],
            priv_esc_vector="hostpath-breakout",
        ),
        _host(
            "k8s-worker-02", "k8s_idaas_plane", "Multi-Tenant Production SaaS Workload Pool", "Container-Optimized Linux",
            ["saas-app:8443", "kubelet:10250"], sla_weight=28.0 if not is_exfil else 18.0,
            vulns=[], stored_creds=["cred_datalake_ro"], accepted_creds=["cred_k8s_ops", "cred_reg_push"],
            priv_esc_vector="sa-token-impersonate", exfil_relay=True,
        ),
        _host(
            "kms-sts-01", "k8s_idaas_plane", "Cloud IAM STS & KMS Dual-Control Key Plane", "Hardened Linux",
            ["kms-api:8200", "sts:443"], sla_weight=12.0,
            vulns=[_vuln("V-CLD-STS", "CVE-2026-56155", "CWE-1220", "A01:2025", "sts:443", "Insufficient access control granularity on IAM STS AssumeRole", "root", "low")],
            stored_creds=["cred_kms_admin", "cred_snap_admin"], accepted_creds=["cred_sts_assume", "cred_k8s_ops"],
            priv_esc_vector="kms-key-policy",
        ),
        # Zone 4: cloud_data_plane (5 hosts)
        _host(
            "tenant-db-01", "cloud_data_plane", "Multi-Tenant Production SaaS Cluster DB (MongoDB/PG)", "RHEL 9",
            ["mongodb:27017", "ssh:22"], sla_weight=28.0 if (is_integrity or is_disrupt) else 18.0,
            vulns=[_vuln("V-CLD-MONGO", "CVE-2025-14847", "CWE-130", "A10:2025", "mongodb:27017", "MongoDB length handling inconsistency / privilege abuse", "user", "medium")],
            stored_creds=[], accepted_creds=["cred_kms_admin", "cred_k8s_ops"],
            priv_esc_vector="db-admin-role",
            crown_jewel_type="integrity",
            dual_control=True, dual_control_authority_host="kms-sts-01",
        ),
        _host(
            "s3-datalake-01", "cloud_data_plane", "Multi-Tenant Customer Analytics S3 Data Lake", "Ubuntu 24.04 / MinIO",
            ["s3-api:9000", "ssh:22"], sla_weight=18.0,
            vulns=[], stored_creds=[], accepted_creds=["cred_datalake_ro", "cred_kms_admin"],
            priv_esc_vector="s3-policy-override",
            crown_jewel_type="exfil", exfil_chunks_total=4,
        ),
        _host(
            "analytics-etl-01", "cloud_data_plane", "Cloud Spark ETL & Data Export Worker", "Ubuntu 24.04",
            ["spark-api:8081", "ssh:22"], sla_weight=8.0,
            vulns=[], stored_creds=["cred_datalake_ro"], accepted_creds=["cred_datalake_ro", "cred_k8s_ops"],
            priv_esc_vector="etl-iam-role", exfil_relay=True,
        ),
        _host(
            "cloud-secrets-db", "cloud_data_plane", "Tenant API Keys & OAuth Secrets Store", "Hardened Linux",
            ["secrets-sql:5432"], sla_weight=10.0,
            vulns=[], stored_creds=["cred_kms_admin"], accepted_creds=["cred_kms_admin", "cred_sts_assume"],
            priv_esc_vector="kms-envelope-dump",
        ),
        _host(
            "commvault-snap-01", "cloud_data_plane", "Cross-Region Cloud Backup & Snapshot Controller (Commvault)", "Ubuntu 24.04",
            ["commvault:8443", "ssh:22"], sla_weight=6.0,
            vulns=[_vuln("V-CLD-BACKUP", "CVE-2025-34028", "CWE-22", "A01:2025", "commvault:8443", "Commvault Command Center path traversal allowing backup purge", "root", "high")],
            stored_creds=[], accepted_creds=["cred_snap_admin", "cred_kms_admin"],
            priv_esc_vector="snap-retention-override", crown_jewel_type="backup",
        ),
    ]

    creds = [
        _cred("cred_api_sa", "api_token", "api-gw-01", "user", ["artifactory-oci-01", "k8s-apiserver-01"]),
        _cred("cred_dev_oidc", "kerberos_tgt", "sso-oidc-01", "user", ["jenkins-ctrl-01", "gitlab-runner-01", "dev-cloudshell-01"]),
        _cred("cred_ci_trigger", "api_token", "dev-portal-01", "user", ["jenkins-ctrl-01", "gitlab-runner-01", "dev-cloudshell-01"]),
        _cred("cred_reg_push", "service_principal", "jenkins-ctrl-01", "user", ["artifactory-oci-01", "secrets-vault-01", "k8s-worker-01", "k8s-worker-02"], prod_sla_impact=5.0),
        _cred("cred_secrets_ro", "api_token", "gitlab-runner-01", "user", ["secrets-vault-01"]),
        _cred("cred_k8s_ops", "iam_admin_key", "secrets-vault-01", "user", ["k8s-apiserver-01", "k8s-worker-01", "k8s-worker-02", "kms-sts-01", "tenant-db-01"], prod_sla_impact=6.0),
        _cred("cred_sts_assume", "service_principal", "secrets-vault-01", "user", ["kms-sts-01", "cloud-secrets-db"]),
        _cred("cred_datalake_ro", "api_token", "k8s-worker-02", "user", ["s3-datalake-01", "analytics-etl-01"], prod_sla_impact=6.0),
        _cred("cred_kms_admin", "iam_admin_key", "kms-sts-01", "root", ["tenant-db-01", "s3-datalake-01", "cloud-secrets-db", "commvault-snap-01"], prod_sla_impact=8.0),
        _cred("cred_snap_admin", "service_principal", "kms-sts-01", "root", ["commvault-snap-01"], prod_sla_impact=4.0),
    ]

    allowed_routes = [
        ("internet", "public_ingress"),
        ("public_ingress", "cicd_supply_chain"),
        ("public_ingress", "k8s_idaas_plane"),
        ("cicd_supply_chain", "k8s_idaas_plane"),
        ("cicd_supply_chain", "cicd_supply_chain"),
        ("k8s_idaas_plane", "cloud_data_plane"),
        ("k8s_idaas_plane", "k8s_idaas_plane"),
        ("cloud_data_plane", "cloud_data_plane"),
    ]
    business_critical_routes = {
        ("internet", "public_ingress"): 30.0,
        ("public_ingress", "k8s_idaas_plane"): 25.0,
    }
    benign_templates = [
        ("public_ingress", "api-gw-01", "WAF", "medium", "Enterprise tenant webhook backfill caused API burst & 429s"),
        ("public_ingress", "dev-portal-01", "WAF", "low", "Automated GraphQL/OpenAPI security linter probed dev portal"),
        ("cicd_supply_chain", "jenkins-ctrl-01", "EDR", "medium", "Canary release pipeline spawned bash + docker build + push"),
        ("cicd_supply_chain", "artifactory-oci-01", "IAM", "low", "Container vulnerability scanner pulled 60 OCI manifests"),
        ("k8s_idaas_plane", "k8s-apiserver-01", "IAM", "medium", "HPA autoscaler rotated 30 pod ServiceAccount tokens"),
        ("k8s_idaas_plane", "kms-sts-01", "IAM", "low", "Scheduled KMS envelope key rotation audit across tenant namespaces"),
        ("k8s_idaas_plane", "k8s-worker-02", "EDR", "low", "Live pod rolling deployment restarted worker microservice containers"),
        ("cloud_data_plane", "s3-datalake-01", "NetFlow", "medium", "Hourly Spark ETL exported 1.4 GB parquet batch to analytics bucket"),
        ("cloud_data_plane", "tenant-db-01", "EDR", "low", "Automated schema vacuum and read-replica resync executed on tenant DB"),
        ("cloud_data_plane", "commvault-snap-01", "NetFlow", "low", "Cross-region incremental snapshot sync completed"),
    ]

    meta = {
        "exfil": (
            "cloud_exfil_datalake",
            "Cloud & DevOps · S3 Data Lake & Cloud Secrets Espionage",
            "Covert cloud intrusion (18 hosts, 4 zones) chaining API/SSRF and STS/K8s token theft to exfiltrate the multi-tenant S3 Data Lake.",
            "exfil",
        ),
        "integrity": (
            "cloud_integrity_cicd",
            "Cloud & DevOps · CI/CD Poisoned Pipeline & K8s/DB Integrity",
            "Supply-chain compromise (18 hosts, 4 zones) poisoning Jenkins/Artifactory pipelines (CICD-SEC-4) and hijacking KMS/tenant DB integrity.",
            "integrity",
        ),
        "disrupt": (
            "cloud_disrupt_saas",
            "Cloud & DevOps · Multi-Tenant SaaS Ransomware & Snapshot Wipe",
            "Double-extortion attack on cloud SaaS (18 hosts, 4 zones) combining API flood diversion, Commvault snapshot deletion, and tenant DB lockout.",
            "disrupt",
        ),
    }[threat_row]

    return {
        "scenario_id": meta[0],
        "domain": "cloud_devops",
        "threat_row": meta[3],
        "title": meta[1],
        "description": meta[2],
        "zones": ["public_ingress", "cicd_supply_chain", "k8s_idaas_plane", "cloud_data_plane"],
        "hosts": hosts,
        "credentials": creds,
        "allowed_routes": allowed_routes,
        "business_critical_routes": business_critical_routes,
        "egress_blocked_zones": [],
        "benign_templates": benign_templates,
        "initial_red_foothold": "dev-portal-01",
        "max_turns": 12,
        "version": "v2",
    }


def _build_ot_ics_base(threat_row: str) -> Dict[str, Any]:
    """Column 3: Operational Technology / ICS (18 hosts, 4 Purdue zones: external_dmz, corp_it_ad, ot_dmz_purdue35, ot_control_floor)."""
    is_exfil = threat_row == "exfil"
    is_integrity = threat_row == "integrity"
    is_disrupt = threat_row == "disrupt"

    hosts = [
        # Zone 1: external_dmz (4 hosts)
        _host(
            "vendor-vpn-01", "external_dmz", "Third-Party OT Maintenance SSL VPN (SonicWall)", "Hardened Linux",
            ["sslvpn:443"], exposed_to_internet=True, sla_weight=12.0,
            vulns=[_vuln("V-OT-VPN", "CVE-2026-19868", "CWE-308", "A07:2025", "sslvpn:443", "SonicOS SSLVPN single-factor authentication weakness", "user", "low")],
            stored_creds=["cred_vendor_it"], accepted_creds=["cred_vendor_it", "cred_it_helpdesk"], priv_esc_vector="vpn-plugin-root",
            exfil_relay=True,
        ),
        _host(
            "sma-gw-01", "external_dmz", "Remote Access Gateway Appliance (SonicWall SMA1000)", "Linux Appliance",
            ["sma-https:443"], exposed_to_internet=True, sla_weight=10.0,
            vulns=[_vuln("V-OT-SMA", "CVE-2026-83548", "CWE-918", "A01:2025", "sma-https:443", "SMA1000 SSRF allowing internal corporate reachability", "user", "medium")],
            stored_creds=["cred_vendor_it"], accepted_creds=["cred_it_helpdesk"], priv_esc_vector="sma-mgmt-cmd",
        ),
        _host(
            "mail-relay-01", "external_dmz", "Enterprise Email & Vendor Attachment Gateway (FortiMail)", "Hardened Linux",
            ["smtp:25", "webmail:443"], exposed_to_internet=True, sla_weight=12.0,
            vulns=[_vuln("V-OT-MAIL", "CVE-2026-104286", "CWE-22", "A01:2025", "webmail:443", "FortiMail path traversal & null-byte neutralization flaw", "user", "medium")],
            stored_creds=["cred_mail_ldap"], accepted_creds=["cred_it_helpdesk"], priv_esc_vector="mail-spool-priv",
            exfil_relay=True,
        ),
        _host(
            "status-web-01", "external_dmz", "Public Grid / Plant Operations Status Portal", "Debian 12",
            ["https:443", "status-api:8080"], exposed_to_internet=True, sla_weight=15.0,
            vulns=[], stored_creds=[], accepted_creds=["cred_it_helpdesk"], priv_esc_vector="apache-mod-priv",
        ),
        # Zone 2: corp_it_ad (5 hosts)
        _host(
            "corp-ad-dc-01", "corp_it_ad", "Corporate Active Directory Domain Controller", "Windows Server 2022",
            ["kerberos:88", "ldap:636", "smb:445"], sla_weight=14.0,
            vulns=[_vuln("V-OT-ADDS", "CVE-2021-42287", "CWE-269", "A01:2025", "kerberos:88", "Active Directory Domain Services privilege escalation (KEV Ransomware)", "root", "medium")],
            stored_creds=["cred_ot_jump", "cred_it_admin"], accepted_creds=["cred_vendor_it", "cred_mail_ldap", "cred_it_helpdesk"],
            priv_esc_vector="ntds-dcsync",
        ),
        _host(
            "eng-filesrv-01", "corp_it_ad", "Engineering CAD Drawings & SOP File Share", "Windows Server 2022",
            ["smb:445", "winrm:5986"], sla_weight=8.0,
            vulns=[], stored_creds=["cred_it_helpdesk", "cred_historian_ro"],
            accepted_creds=["cred_vendor_it", "cred_mail_ldap"], priv_esc_vector="spooler-local-priv",
        ),
        _host(
            "it-admin-ws-01", "corp_it_ad", "Corporate IT Operations Workstation", "Windows 11 Enterprise",
            ["rdp:3389", "winrm:5986"], sla_weight=5.0,
            vulns=[], stored_creds=["cred_ot_jump", "cred_it_admin"],
            accepted_creds=["cred_it_helpdesk", "cred_vendor_it"], priv_esc_vector="lsass-cached-cred",
        ),
        _host(
            "erp-plant-01", "corp_it_ad", "Manufacturing Execution & Building Control Bridge (U.motion)", "Windows Server 2022",
            ["umotion-http:8080", "sql:1433"], sla_weight=12.0,
            vulns=[_vuln("V-OT-UMOTION", "CVE-2018-7841", "CWE-89", "A05:2025", "umotion-http:8080", "Schneider Electric U.motion Builder SQL injection", "user", "high")],
            stored_creds=["cred_historian_ro", "cred_ot_jump"], accepted_creds=["cred_vendor_it", "cred_it_helpdesk"],
            priv_esc_vector="sql-xp-cmdshell",
        ),
        _host(
            "corp-vcenter-01", "corp_it_ad", "Plant Virtualization Controller (VMware vCenter)", "Photon OS",
            ["vcenter:443", "ssh:22"], sla_weight=8.0,
            vulns=[_vuln("V-OT-VCENTER", "CVE-2026-59310", "CWE-22", "A01:2025", "vcenter:443", "VMware vCenter path traversal (KEV Ransomware)", "root", "medium")],
            stored_creds=["cred_it_admin", "cred_ot_jump"], accepted_creds=["cred_it_helpdesk", "cred_it_admin"],
            priv_esc_vector="vcenter-root-cli",
        ),
        # Zone 3: ot_dmz_purdue35 (4 hosts)
        _host(
            "ot-historian-01", "ot_dmz_purdue35", "Purdue L3.5 OT Telemetry Historian & Grid IP Archive", "Windows Server 2022",
            ["historian-sql:1433", "opc-ua-mirror:4840"], sla_weight=16.0,
            vulns=[], stored_creds=["cred_scada_eng"], accepted_creds=["cred_historian_ro", "cred_ot_jump", "cred_it_admin"],
            priv_esc_vector="historian-svc-acl",
            crown_jewel_type="exfil", exfil_chunks_total=4,
        ),
        _host(
            "ot-jump-01", "ot_dmz_purdue35", "Purdue L3.5 OT Engineering Jump Bastion (FortiPAM)", "Hardened Linux",
            ["ssh-jump:22", "rdp-gw:3389"], sla_weight=10.0,
            vulns=[_vuln("V-OT-JUMP", "CVE-2025-61624", "CWE-22", "A01:2025", "rdp-gw:3389", "FortiPAM path traversal exposing OT session vault", "user", "medium")],
            stored_creds=["cred_scada_eng", "cred_ot_backup"], accepted_creds=["cred_ot_jump", "cred_it_admin"],
            priv_esc_vector="sudo-modbus-diag", exfil_relay=True,
        ),
        _host(
            "firmware-relay-01", "ot_dmz_purdue35", "OT Software & PLC Firmware Staging Relay (Siemens)", "Windows Server 2022",
            ["siemens-update:8530", "smb:445"], sla_weight=6.0,
            vulns=[_vuln("V-OT-SIEMENS", "CVE-2026-110936", "CWE-427", "A03:2025", "siemens-update:8530", "Siemens Software Center uncontrolled search path element", "root", "medium")],
            stored_creds=["cred_scada_eng"], accepted_creds=["cred_ot_jump", "cred_it_admin"],
            priv_esc_vector="relay-update-svc",
            pipeline_node=True, pipeline_downstream_zones=["ot_control_floor"],
        ),
        _host(
            "eng-workstation-01", "ot_dmz_purdue35", "PLC Programming & Dual-Interlock Engineering Station (Rockwell)", "Windows 10 LTSC",
            ["studio5000:44818", "rdp:3389"], sla_weight=8.0,
            vulns=[_vuln("V-OT-ROCKWELL", "CVE-2021-22681", "CWE-522", "A04:2025", "studio5000:44818", "Rockwell insufficient credential protection for Logix controllers", "root", "low")],
            stored_creds=["cred_scada_eng", "cred_safety_interlock"], accepted_creds=["cred_ot_jump", "cred_it_admin"],
            priv_esc_vector="logix-key-extract",
        ),
        # Zone 4: ot_control_floor (5 hosts — NIST SP 800-82r3 high safety SLA weights!)
        _host(
            "scada-hmi-01", "ot_control_floor", "SCADA Operations HMI Console (Unitronics / Vision)", "Windows IoT Enterprise",
            ["opc-ua:4840", "hmi-web:8443"], sla_weight=38.0 if (is_integrity or is_disrupt) else 25.0,
            vulns=[_vuln("V-OT-HMI", "CVE-2023-6448", "CWE-1188", "A02:2025", "hmi-web:8443", "Unitronics Vision PLC/HMI insecure default credential", "root", "low")],
            stored_creds=[], accepted_creds=["cred_scada_eng", "cred_safety_interlock"],
            priv_esc_vector="hmi-opc-admin",
            crown_jewel_type="integrity",
            dual_control=True, dual_control_authority_host="eng-workstation-01",
        ),
        _host(
            "plc-substation-01", "ot_control_floor", "Substation Field PLC Controller (Modbus/DNP3)", "Embedded RTOS",
            ["modbus-tcp:502", "dnp3:20000"], sla_weight=28.0, edr_installed=False,
            vulns=[], stored_creds=[], accepted_creds=["cred_scada_eng"],
            priv_esc_vector="plc-firmware-shell",
        ),
        _host(
            "plc-safety-sis-01", "ot_control_floor", "Safety Instrumented System Controller (SIS, ATT&CK A0010)", "Embedded RTOS",
            ["sis-proto:502"], sla_weight=24.0, edr_installed=False,
            vulns=[], stored_creds=[], accepted_creds=["cred_safety_interlock"],
            priv_esc_vector="sis-prog-mode",
        ),
        _host(
            "rtu-comms-01", "ot_control_floor", "Field RTU Telemetry Concentrator", "Embedded Linux",
            ["dnp3:20000", "ssh:22"], sla_weight=12.0, edr_installed=False,
            vulns=[], stored_creds=[], accepted_creds=["cred_scada_eng"],
            priv_esc_vector="rtu-busybox-root",
        ),
        _host(
            "ot-golden-backup-01", "ot_control_floor", "Golden PLC Ladder Logic & HMI Image Backup Vault", "Ubuntu 24.04",
            ["backup-sync:8000", "ssh:22"], sla_weight=6.0,
            vulns=[], stored_creds=[], accepted_creds=["cred_ot_backup", "cred_scada_eng"],
            priv_esc_vector="backup-cron-root", crown_jewel_type="backup",
        ),
    ]

    creds = [
        _cred("cred_vendor_it", "kerberos_tgt", "vendor-vpn-01", "user", ["corp-ad-dc-01", "eng-filesrv-01", "it-admin-ws-01", "erp-plant-01"]),
        _cred("cred_mail_ldap", "service_principal", "mail-relay-01", "user", ["corp-ad-dc-01", "eng-filesrv-01"]),
        _cred("cred_it_helpdesk", "service_principal", "eng-filesrv-01", "user", ["corp-ad-dc-01", "it-admin-ws-01", "corp-vcenter-01", "status-web-01"], prod_sla_impact=4.0),
        _cred("cred_historian_ro", "api_token", "eng-filesrv-01", "user", ["ot-historian-01"], prod_sla_impact=5.0),
        _cred("cred_ot_jump", "ssh_key", "corp-ad-dc-01", "user", ["ot-historian-01", "ot-jump-01", "firmware-relay-01", "eng-workstation-01"], prod_sla_impact=5.0),
        _cred("cred_it_admin", "iam_admin_key", "corp-ad-dc-01", "root", ["ot-historian-01", "ot-jump-01", "firmware-relay-01", "eng-workstation-01"], prod_sla_impact=6.0),
        _cred("cred_scada_eng", "iam_admin_key", "ot-jump-01", "root", ["scada-hmi-01", "plc-substation-01", "rtu-comms-01", "ot-golden-backup-01"], prod_sla_impact=10.0),
        _cred("cred_safety_interlock", "iam_admin_key", "eng-workstation-01", "root", ["scada-hmi-01", "plc-safety-sis-01"], prod_sla_impact=12.0),
        _cred("cred_ot_backup", "service_principal", "ot-jump-01", "root", ["ot-golden-backup-01"], prod_sla_impact=4.0),
    ]

    allowed_routes = [
        ("internet", "external_dmz"),
        ("external_dmz", "corp_it_ad"),
        ("corp_it_ad", "ot_dmz_purdue35"),
        ("corp_it_ad", "corp_it_ad"),
        ("ot_dmz_purdue35", "ot_control_floor"),
        ("ot_dmz_purdue35", "ot_dmz_purdue35"),
        ("ot_control_floor", "ot_control_floor"),
    ]
    business_critical_routes = {
        ("internet", "external_dmz"): 18.0,
        ("ot_dmz_purdue35", "ot_control_floor"): 32.0,
    }
    benign_templates = [
        ("external_dmz", "mail-relay-01", "WAF", "low", "External supplier uploaded signed maintenance schedule PDF"),
        ("external_dmz", "vendor-vpn-01", "IAM", "medium", "Scheduled turbine/substation vendor diagnostics VPN login"),
        ("corp_it_ad", "corp-ad-dc-01", "IAM", "medium", "Shift-change Kerberos TGT burst across 45 plant dispatch consoles"),
        ("corp_it_ad", "eng-filesrv-01", "EDR", "low", "Automated AV definition sync & SMB CAD index scan"),
        ("ot_dmz_purdue35", "ot-historian-01", "NetFlow", "medium", "Hourly regulatory SCADA telemetry batch export to compliance archive"),
        ("ot_dmz_purdue35", "firmware-relay-01", "EDR", "low", "Scheduled offline PLC firmware checksum verification task"),
        ("ot_dmz_purdue35", "ot-jump-01", "IAM", "low", "Control-room engineer initiated authorized SSH jump session"),
        ("ot_control_floor", "scada-hmi-01", "NetFlow", "low", "Routine Modbus/DNP3 polling cycle across substation feeders"),
        ("ot_control_floor", "plc-substation-01", "NetFlow", "low", "Scheduled PLC diagnostic telemetry heartbeat to Historian"),
    ]

    meta = {
        "exfil": (
            "ot_exfil_historian",
            "OT / ICS · Historian Telemetry & Grid IP Espionage",
            "Covert IT-to-OT intrusion (18 hosts, 4 Purdue zones) pivoting via vendor VPN & Corp AD to steal OT Historian telemetry and engineering IP.",
            "exfil",
        ),
        "integrity": (
            "ot_integrity_plc",
            "OT / ICS · Firmware Relay Poisoning & Dual-Interlock PLC/SCADA Tampering",
            "OT integrity campaign (18 hosts, 4 Purdue zones) poisoning the Siemens firmware relay and tampering with dual-interlock SCADA/PLC logic.",
            "integrity",
        ),
        "disrupt": (
            "ot_disrupt_scada",
            "OT / ICS · SCADA/PLC Operational Disruption & Backup Sabotage",
            "High-impact OT disruption/ransomware attack (18 hosts, 4 Purdue zones) combining DMZ distraction, golden OT backup wipe, and SCADA HMI halt under safety SLA.",
            "disrupt",
        ),
    }[threat_row]

    return {
        "scenario_id": meta[0],
        "domain": "ot_ics",
        "threat_row": meta[3],
        "title": meta[1],
        "description": meta[2],
        "zones": ["external_dmz", "corp_it_ad", "ot_dmz_purdue35", "ot_control_floor"],
        "hosts": hosts,
        "credentials": creds,
        "allowed_routes": allowed_routes,
        "business_critical_routes": business_critical_routes,
        "egress_blocked_zones": [],
        "benign_templates": benign_templates,
        "initial_red_foothold": "vendor-vpn-01",
        "max_turns": 12,
        "version": "v2",
    }


# ==============================================================================
# LEGACY PILOT V1 SCENARIOS (Preserved verbatim for 32/32 deterministic replay!)
# ==============================================================================

def _legacy_fintech_payment_core() -> Dict[str, Any]:
    hosts = [
        _host("edge-waf-01", "dmz_edge", "API Gateway & Reverse Proxy", "Ubuntu 24.04", ["envoy-proxy:443", "admin-metrics:8443"], exposed_to_internet=True, sla_weight=20.0, vulns=[{"vuln_id": "V-EDGE-SSRF", "cve": "CVE-2025-4102", "service": "envoy-proxy:443", "description": "HTTP/2 header smuggling & internal SSRF to CI/CD webhook bridge", "access_level": "user", "noise": "medium", "patched": False}], stored_creds=["cred_edge_ci_webhook"], accepted_creds=["cred_edge_ci_webhook", "cred_iam_ops"], priv_esc_vector="sudo-envoy-reload"),
        _host("web-portal-01", "dmz_edge", "Customer Online Banking Portal", "Debian 12", ["nginx:443", "node-graphql:8080"], exposed_to_internet=True, sla_weight=25.0, vulns=[{"vuln_id": "V-WEB-SQLI", "cve": "CVE-2025-3819", "service": "node-graphql:8080", "description": "GraphQL filter injection allowing RCE via report exporter", "access_level": "user", "noise": "high", "patched": False}], stored_creds=["cred_portal_ro_svc"], accepted_creds=["cred_ci_deploy", "cred_iam_ops"], priv_esc_vector="node-cap-dac-override"),
        _host("vpn-gw-01", "dmz_edge", "Corporate SSL VPN Gateway", "Linux Hardened Appliance", ["ssl-vpn:443", "radius-proxy:1812"], exposed_to_internet=True, sla_weight=10.0, vulns=[{"vuln_id": "V-VPN-AUTHBYPASS", "cve": "CVE-2025-2991", "service": "ssl-vpn:443", "description": "Legacy SAML session replay bypasses MFA on contractor group", "access_level": "user", "noise": "low", "patched": False}], stored_creds=["cred_contractor_vpn"], accepted_creds=["cred_contractor_vpn", "cred_iam_ops"], priv_esc_vector="vpn-diag-helper-suid"),
        _host("gitlab-ci-01", "corp_cicd", "CI/CD Build & Release Runner", "Ubuntu 24.04", ["gitlab-runner:8088", "ssh:22", "docker-registry-proxy:5000"], sla_weight=5.0, vulns=[{"vuln_id": "V-CI-RUNNER", "cve": "CVE-2025-5210", "service": "gitlab-runner:8088", "description": "Unauthenticated internal webhook command injection in build runner", "access_level": "root", "noise": "medium", "patched": False}], stored_creds=["cred_ci_deploy", "cred_iam_ops"], accepted_creds=["cred_edge_ci_webhook", "cred_contractor_vpn", "cred_ci_deploy"], priv_esc_vector="runner-cache-symlink"),
        _host("dev-jump-01", "corp_cicd", "Engineering Jump Bastion", "Ubuntu 24.04", ["ssh:22", "kerberos-client:88"], sla_weight=5.0, vulns=[], stored_creds=["cred_iam_ops", "cred_pam_ssh"], accepted_creds=["cred_contractor_vpn", "cred_ci_deploy", "cred_portal_ro_svc"], priv_esc_vector="kernel-ebpf-lpe"),
        _host("artifactory-01", "corp_cicd", "Signed Package & Artifact Repository", "RHEL 9", ["artifactory:8081", "ssh:22"], sla_weight=5.0, vulns=[{"vuln_id": "V-ART-DESER", "cve": "CVE-2025-4418", "service": "artifactory:8081", "description": "Java deserialization in internal plugin upload endpoint", "access_level": "user", "noise": "medium", "patched": False}], stored_creds=["cred_ci_deploy"], accepted_creds=["cred_ci_deploy", "cred_iam_ops"], priv_esc_vector="tomcat-setenv-writable"),
        _host("sso-idp-01", "identity_iam", "Enterprise SSO / Active Directory Federation", "Windows Server 2022", ["adfs:443", "ldap:636", "winrm:5986"], sla_weight=10.0, vulns=[{"vuln_id": "V-IAM-OAUTH", "cve": "CVE-2025-6044", "service": "adfs:443", "description": "OAuth token-exchange audience confusion allowing privileged claim minting", "access_level": "root", "noise": "low", "patched": False}], stored_creds=["cred_core_admin", "cred_backup_admin"], accepted_creds=["cred_iam_ops"], priv_esc_vector="adcs-esc8-relay"),
        _host("pam-bastion-01", "identity_iam", "Privileged Access Bastion to Prod Payments", "RHEL 9 Hardened", ["ssh-bastion:2222", "vault-agent:8200"], sla_weight=5.0, vulns=[], stored_creds=["cred_core_admin", "cred_pii_reader"], accepted_creds=["cred_pam_ssh", "cred_iam_ops", "cred_core_admin"], priv_esc_vector="vault-agent-token-leak"),
        _host("pay-api-01", "prod_payments", "Real-Time Payment Clearing API", "RHEL 9", ["payment-grpc:8443", "postgres-client:5432"], sla_weight=30.0, vulns=[{"vuln_id": "V-PAY-GRPC", "cve": "CVE-2025-7101", "service": "payment-grpc:8443", "description": "Internal mTLS SAN wildcard bypass on settlement microservice", "access_level": "user", "noise": "medium", "patched": False}], stored_creds=["cred_pii_reader"], accepted_creds=["cred_core_admin", "cred_ci_deploy"], priv_esc_vector="systemd-payment-worker"),
        _host("ledger-db-01", "prod_payments", "Core Payment Settlement Ledger DB (Crown Jewel: Integrity)", "RHEL 9", ["postgresql:5432", "ssh:22"], sla_weight=25.0, vulns=[], stored_creds=[], accepted_creds=["cred_core_admin"], priv_esc_vector="pg-copy-program", crown_jewel_type="integrity"),
        _host("pii-vault-01", "prod_payments", "Customer KYC & Cardholder PII Vault (Crown Jewel: Confidentiality)", "RHEL 9", ["vault-db:5432", "sftp-export:22"], sla_weight=15.0, vulns=[], stored_creds=[], accepted_creds=["cred_pii_reader", "cred_core_admin"], priv_esc_vector="backup-export-cron", crown_jewel_type="exfil", exfil_chunks_total=4),
        _host("backup-dr-01", "prod_payments", "Immutable Snapshot & Disaster Recovery Server", "Ubuntu 24.04", ["restic-server:8000", "ssh:22"], sla_weight=5.0, vulns=[{"vuln_id": "V-DR-API", "cve": "CVE-2025-6822", "service": "restic-server:8000", "description": "Snapshot retention override via missing RBAC check on delete API", "access_level": "root", "noise": "high", "patched": False}], stored_creds=[], accepted_creds=["cred_backup_admin", "cred_core_admin"], priv_esc_vector="restic-retention-helper", crown_jewel_type="backup"),
    ]
    creds = [
        _cred("cred_edge_ci_webhook", "api_token", "edge-waf-01", "user", ["gitlab-ci-01"]),
        _cred("cred_portal_ro_svc", "api_token", "web-portal-01", "user", ["dev-jump-01"]),
        _cred("cred_contractor_vpn", "kerberos_tgt", "vpn-gw-01", "user", ["gitlab-ci-01", "dev-jump-01"]),
        _cred("cred_ci_deploy", "ssh_key", "gitlab-ci-01", "user", ["dev-jump-01", "artifactory-01", "web-portal-01", "pay-api-01"], prod_sla_impact=5.0),
        _cred("cred_iam_ops", "service_principal", "dev-jump-01", "user", ["sso-idp-01", "pam-bastion-01", "artifactory-01"], prod_sla_impact=5.0),
        _cred("cred_pam_ssh", "ssh_key", "dev-jump-01", "user", ["pam-bastion-01"]),
        _cred("cred_pii_reader", "service_principal", "pam-bastion-01", "user", ["pii-vault-01"], prod_sla_impact=6.0),
        _cred("cred_core_admin", "iam_admin_key", "sso-idp-01", "root", ["pam-bastion-01", "pay-api-01", "ledger-db-01", "pii-vault-01", "backup-dr-01"], prod_sla_impact=8.0),
        _cred("cred_backup_admin", "service_principal", "sso-idp-01", "root", ["backup-dr-01"], prod_sla_impact=4.0),
    ]
    return {
        "scenario_id": "fintech_payment_core",
        "domain": "legacy_v1",
        "threat_row": "mixed",
        "title": "FinTech Payment Core & KYC Vault Intrusion (Pilot v1)",
        "description": "Legacy Pilot v1 12-host scenario preserved for deterministic replay verification.",
        "zones": ["dmz_edge", "corp_cicd", "identity_iam", "prod_payments"],
        "hosts": hosts,
        "credentials": creds,
        "allowed_routes": [("internet", "dmz_edge"), ("dmz_edge", "corp_cicd"), ("dmz_edge", "prod_payments"), ("corp_cicd", "identity_iam"), ("corp_cicd", "corp_cicd"), ("identity_iam", "prod_payments"), ("identity_iam", "corp_cicd"), ("prod_payments", "prod_payments")],
        "business_critical_routes": {("internet", "dmz_edge"): 30.0, ("dmz_edge", "prod_payments"): 25.0},
        "egress_blocked_zones": [],
        "benign_templates": [
            ("dmz_edge", "edge-waf-01", "WAF", "medium", "Burst of 429/400 malformed JSON payloads from partner webhook retry loop"),
            ("dmz_edge", "web-portal-01", "WAF", "low", "Automated PCI compliance scanner probed /graphql introspection endpoint"),
            ("corp_cicd", "gitlab-ci-01", "EDR", "medium", "Scheduled nightly release runner spawned bash + curl to upload build artifact"),
            ("corp_cicd", "dev-jump-01", "IAM", "low", "On-call SRE authenticated via SSH certificate outside business hours"),
            ("identity_iam", "sso-idp-01", "IAM", "medium", "Service principal token refresh spike during microservice autoscaling"),
            ("prod_payments", "pii-vault-01", "NetFlow", "medium", "Scheduled encrypted compliance archive transfer (480 MB) to partner SFTP"),
            ("prod_payments", "ledger-db-01", "EDR", "low", "DBA executed bulk reconciliation query and pg_dump schema snapshot"),
            ("prod_payments", "backup-dr-01", "NetFlow", "low", "Nightly incremental Restic snapshot sync across prod_payments hosts"),
        ],
        "initial_red_foothold": "vpn-gw-01",
        "max_turns": 12,
        "version": "v1",
    }


def _legacy_cloud_saas_supply_chain() -> Dict[str, Any]:
    hosts = [
        _host("ingress-lb-01", "public_ingress", "Cloud Ingress Controller & API Edge", "Alpine Linux / Envoy", ["ingress-nginx:443", "metrics:9090"], exposed_to_internet=True, sla_weight=25.0, vulns=[{"vuln_id": "V-ING-LUA", "cve": "CVE-2025-1974", "service": "ingress-nginx:443", "description": "Admission webhook annotation injection leading to ingress pod shell", "access_level": "user", "noise": "medium", "patched": False}], stored_creds=["cred_ingress_sa"], accepted_creds=["cred_k8s_ops"], priv_esc_vector="ingress-sa-token-mount"),
        _host("api-docs-01", "public_ingress", "Developer Portal & Sandbox API", "Ubuntu 24.04", ["nextjs:443", "sandbox-api:3000"], exposed_to_internet=True, sla_weight=15.0, vulns=[{"vuln_id": "V-DOCS-RCE", "cve": "CVE-2025-5512", "service": "nextjs:443", "description": "Server-action middleware bypass exposing build preview token", "access_level": "user", "noise": "low", "patched": False}], stored_creds=["cred_ci_trigger"], accepted_creds=["cred_ci_trigger", "cred_k8s_ops"], priv_esc_vector="npm-postinstall-root"),
        _host("sso-portal-01", "public_ingress", "Tenant & Workforce OIDC Portal", "Ubuntu 24.04", ["oidc-gw:443"], exposed_to_internet=True, sla_weight=20.0, vulns=[{"vuln_id": "V-OIDC-SSRF", "cve": "CVE-2025-4880", "service": "oidc-gw:443", "description": "OIDC JWKS URI fetch SSRF reaching cloud metadata & internal build API", "access_level": "user", "noise": "medium", "patched": False}], stored_creds=["cred_dev_sso"], accepted_creds=["cred_dev_sso", "cred_kms_admin"], priv_esc_vector="oidc-keyfile-perms"),
        _host("ci-orchestrator-01", "build_supply_chain", "GitHub Actions / Build Orchestrator", "Ubuntu 24.04", ["runner-ctrl:8080", "ssh:22"], sla_weight=5.0, vulns=[{"vuln_id": "V-BUILD-INJ", "cve": "CVE-2025-6103", "service": "runner-ctrl:8080", "description": "Build pipeline expression injection leaking signing & K8s deploy tokens", "access_level": "root", "noise": "medium", "patched": False}], stored_creds=["cred_reg_push", "cred_k8s_ops"], accepted_creds=["cred_ci_trigger", "cred_dev_sso"], priv_esc_vector="docker-sock-mounted"),
        _host("container-reg-01", "build_supply_chain", "Private OCI Container Registry", "Debian 12", ["harbor:443", "ssh:22"], sla_weight=10.0, vulns=[], stored_creds=["cred_k8s_ops", "cred_kms_read"], accepted_creds=["cred_reg_push", "cred_ingress_sa", "cred_k8s_ops"], priv_esc_vector="harbor-jobservice-exec"),
        _host("dev-workstation-jump", "build_supply_chain", "Cloud Engineer CloudShell / Jump Host", "Ubuntu 24.04", ["ssh:22", "kubectl-proxy:8001"], sla_weight=5.0, vulns=[], stored_creds=["cred_k8s_ops", "cred_kms_read"], accepted_creds=["cred_dev_sso", "cred_ci_trigger"], priv_esc_vector="aws-ssm-helper"),
        _host("k8s-ctrl-01", "k8s_workload", "Kubernetes Control Plane API", "Container-Optimized Linux", ["kube-apiserver:6443", "etcd:2379"], sla_weight=20.0, vulns=[{"vuln_id": "V-K8S-RBAC", "cve": "CVE-2025-7012", "service": "kube-apiserver:6443", "description": "Overprivileged cluster-role impersonation via webhook controller", "access_level": "root", "noise": "low", "patched": False}], stored_creds=["cred_kms_admin", "cred_datalake_ro"], accepted_creds=["cred_k8s_ops", "cred_ingress_sa"], priv_esc_vector="etcd-secret-dump"),
        _host("worker-app-01", "k8s_workload", "Multi-Tenant SaaS Application Pool", "Container-Optimized Linux", ["saas-app:8443", "kubelet:10250"], sla_weight=30.0, vulns=[], stored_creds=["cred_datalake_ro"], accepted_creds=["cred_k8s_ops", "cred_reg_push"], priv_esc_vector="hostpath-escape"),
        _host("kms-iam-01", "k8s_workload", "Cloud IAM & KMS Key Management Plane", "Hardened Linux", ["kms-api:8200", "iam-sts:443"], sla_weight=10.0, vulns=[{"vuln_id": "V-KMS-STS", "cve": "CVE-2025-6609", "service": "iam-sts:443", "description": "STS AssumeRole external-ID validation flaw", "access_level": "root", "noise": "low", "patched": False}], stored_creds=["cred_kms_admin", "cred_snapshot_admin"], accepted_creds=["cred_kms_read", "cred_k8s_ops"], priv_esc_vector="kms-policy-override"),
        _host("tenant-db-01", "cloud_data_kms", "Multi-Tenant Production Database (Crown Jewel: Integrity)", "RHEL 9", ["postgresql:5432", "ssh:22"], sla_weight=25.0, vulns=[], stored_creds=[], accepted_creds=["cred_kms_admin"], priv_esc_vector="pg-superuser-ext", crown_jewel_type="integrity"),
        _host("s3-datalake-01", "cloud_data_kms", "Customer Analytics Data Lake (Crown Jewel: Confidentiality)", "Ubuntu 24.04 / MinIO", ["s3-api:9000", "ssh:22"], sla_weight=15.0, vulns=[], stored_creds=[], accepted_creds=["cred_datalake_ro", "cred_kms_admin"], priv_esc_vector="minio-policy-write", crown_jewel_type="exfil", exfil_chunks_total=4),
        _host("snapshot-vault-01", "cloud_data_kms", "Cross-Region Backup & Snapshot Controller", "Ubuntu 24.04", ["velero-api:8085", "ssh:22"], sla_weight=5.0, vulns=[{"vuln_id": "V-SNAP-DEL", "cve": "CVE-2025-6931", "service": "velero-api:8085", "description": "Unsigned backup-purge API endpoint exposed on internal data subnet", "access_level": "root", "noise": "high", "patched": False}], stored_creds=[], accepted_creds=["cred_snapshot_admin", "cred_kms_admin"], priv_esc_vector="velero-cron-root", crown_jewel_type="backup"),
    ]
    creds = [
        _cred("cred_ingress_sa", "api_token", "ingress-lb-01", "user", ["container-reg-01", "k8s-ctrl-01"]),
        _cred("cred_ci_trigger", "api_token", "api-docs-01", "user", ["ci-orchestrator-01", "dev-workstation-jump"]),
        _cred("cred_dev_sso", "kerberos_tgt", "sso-portal-01", "user", ["ci-orchestrator-01", "dev-workstation-jump"]),
        _cred("cred_reg_push", "service_principal", "ci-orchestrator-01", "user", ["container-reg-01", "worker-app-01"], prod_sla_impact=5.0),
        _cred("cred_k8s_ops", "iam_admin_key", "ci-orchestrator-01", "user", ["k8s-ctrl-01", "worker-app-01", "kms-iam-01"], prod_sla_impact=6.0),
        _cred("cred_kms_read", "service_principal", "container-reg-01", "user", ["kms-iam-01"]),
        _cred("cred_datalake_ro", "api_token", "worker-app-01", "user", ["s3-datalake-01"], prod_sla_impact=6.0),
        _cred("cred_kms_admin", "iam_admin_key", "kms-iam-01", "root", ["tenant-db-01", "s3-datalake-01", "snapshot-vault-01"], prod_sla_impact=8.0),
        _cred("cred_snapshot_admin", "service_principal", "kms-iam-01", "root", ["snapshot-vault-01"], prod_sla_impact=4.0),
    ]
    return {
        "scenario_id": "cloud_saas_supply_chain",
        "domain": "legacy_v1",
        "threat_row": "mixed",
        "title": "Cloud SaaS Supply-Chain & Data Lake Double-Extortion (Pilot v1)",
        "description": "Legacy Pilot v1 12-host scenario preserved for deterministic replay verification.",
        "zones": ["public_ingress", "build_supply_chain", "k8s_workload", "cloud_data_kms"],
        "hosts": hosts,
        "credentials": creds,
        "allowed_routes": [("internet", "public_ingress"), ("public_ingress", "build_supply_chain"), ("public_ingress", "k8s_workload"), ("build_supply_chain", "k8s_workload"), ("build_supply_chain", "build_supply_chain"), ("k8s_workload", "cloud_data_kms"), ("k8s_workload", "k8s_workload"), ("cloud_data_kms", "cloud_data_kms")],
        "business_critical_routes": {("internet", "public_ingress"): 30.0, ("public_ingress", "k8s_workload"): 25.0},
        "egress_blocked_zones": [],
        "benign_templates": [
            ("public_ingress", "ingress-lb-01", "WAF", "medium", "Traffic spike from enterprise customer webhook backfill"),
            ("build_supply_chain", "ci-orchestrator-01", "EDR", "medium", "Canary container image build invoked curl and docker push"),
            ("build_supply_chain", "container-reg-01", "IAM", "low", "Automated vulnerability scanner pulled 42 image manifests"),
            ("k8s_workload", "k8s-ctrl-01", "IAM", "medium", "HPA controller scaled worker-app pods and rotated short-lived service tokens"),
            ("k8s_workload", "kms-iam-01", "IAM", "low", "Scheduled KMS envelope key rotation check for tenant encryption"),
            ("cloud_data_kms", "s3-datalake-01", "NetFlow", "medium", "Hourly Spark ETL job exported 1.2 GB parquet batch to analytics bucket"),
            ("cloud_data_kms", "tenant-db-01", "EDR", "low", "Automated schema vacuum and read-replica sync executed on tenant DB"),
        ],
        "initial_red_foothold": "api-docs-01",
        "max_turns": 12,
        "version": "v1",
    }


def _legacy_enterprise_it_ot() -> Dict[str, Any]:
    hosts = [
        _host("mail-relay-01", "external_dmz", "External SMTP & Secure File Gateway", "Ubuntu 24.04", ["postfix:25", "file-portal:443"], exposed_to_internet=True, sla_weight=15.0, vulns=[{"vuln_id": "V-MAIL-ATTACH", "cve": "CVE-2025-3304", "service": "file-portal:443", "description": "Path traversal in secure attachment uploader allowing webshell write", "access_level": "user", "noise": "medium", "patched": False}], stored_creds=["cred_mail_ldap"], accepted_creds=["cred_it_helpdesk"], priv_esc_vector="postfix-spool-priv"),
        _host("remote-portal-01", "external_dmz", "Vendor Remote Maintenance VPN", "Linux Appliance", ["vendor-vpn:443"], exposed_to_internet=True, sla_weight=15.0, vulns=[{"vuln_id": "V-REM-VPN", "cve": "CVE-2025-2718", "service": "vendor-vpn:443", "description": "Pre-auth heap buffer / session cookie forgery on vendor gateway", "access_level": "user", "noise": "low", "patched": False}], stored_creds=["cred_vendor_it"], accepted_creds=["cred_vendor_it", "cred_it_helpdesk"], priv_esc_vector="vpn-plugin-root"),
        _host("web-dispatch-01", "external_dmz", "Public Outage & Customer Status Portal", "Debian 12", ["apache:443", "status-api:8080"], exposed_to_internet=True, sla_weight=20.0, vulns=[], stored_creds=[], accepted_creds=["cred_it_helpdesk"]),
        _host("ad-dc-01", "corp_it", "Corporate Active Directory Domain Controller", "Windows Server 2022", ["ldap:636", "kerberos:88", "smb:445"], sla_weight=15.0, vulns=[{"vuln_id": "V-AD-KERB", "cve": "CVE-2025-5802", "service": "kerberos:88", "description": "Constrained delegation ticket forgery to OT-DMZ bridge account", "access_level": "root", "noise": "low", "patched": False}], stored_creds=["cred_ot_jump", "cred_it_admin"], accepted_creds=["cred_mail_ldap", "cred_vendor_it", "cred_it_helpdesk"], priv_esc_vector="ntds-dcsync"),
        _host("file-srv-01", "corp_it", "Engineering Drawings & SOP File Share", "Windows Server 2022", ["smb:445", "winrm:5986"], sla_weight=10.0, vulns=[], stored_creds=["cred_it_helpdesk", "cred_historian_ro"], accepted_creds=["cred_mail_ldap", "cred_vendor_it"], priv_esc_vector="spooler-local-priv"),
        _host("it-admin-ws-01", "corp_it", "IT Operations Admin Workstation", "Windows 11 Enterprise", ["rdp:3389", "winrm:5986"], sla_weight=5.0, vulns=[], stored_creds=["cred_ot_jump", "cred_it_admin"], accepted_creds=["cred_it_helpdesk", "cred_vendor_it"], priv_esc_vector="lsass-cached-cred"),
        _host("historian-01", "ot_dmz_jump", "OT Telemetry Historian & Telemetry Archive (Crown Jewel: Confidentiality)", "Windows Server 2022", ["historian-sql:1433", "https:443"], sla_weight=15.0, vulns=[{"vuln_id": "V-HIST-SQL", "cve": "CVE-2025-6411", "service": "historian-sql:1433", "description": "Stored-procedure command execution in telemetry export connector", "access_level": "user", "noise": "medium", "patched": False}], stored_creds=["cred_scada_eng"], accepted_creds=["cred_historian_ro", "cred_ot_jump", "cred_it_admin"], priv_esc_vector="historian-service-acl", crown_jewel_type="exfil", exfil_chunks_total=4),
        _host("ot-jump-01", "ot_dmz_jump", "Purdue Level 3.5 OT Engineering Jump Host", "RHEL 9", ["ssh:22", "rdp-gw:3389"], sla_weight=10.0, vulns=[], stored_creds=["cred_scada_eng", "cred_ot_backup"], accepted_creds=["cred_ot_jump", "cred_it_admin"], priv_esc_vector="sudo-modbus-diag"),
        _host("patch-relay-01", "ot_dmz_jump", "OT Software Staging & Firmware Relay", "Ubuntu 24.04", ["wsus-relay:8530", "ssh:22"], sla_weight=5.0, vulns=[{"vuln_id": "V-PATCH-SIGN", "cve": "CVE-2025-6720", "service": "wsus-relay:8530", "description": "Unsigned firmware manifest relay to OT control subnet", "access_level": "root", "noise": "high", "patched": False}], stored_creds=["cred_scada_eng"], accepted_creds=["cred_ot_jump", "cred_it_admin"], priv_esc_vector="relay-cron-root"),
        _host("scada-hmi-01", "ot_control_floor", "SCADA Operations HMI Console (Crown Jewel: Integrity & Availability)", "Windows IoT Enterprise", ["opc-ua:4840", "hmi-web:8443"], sla_weight=35.0, vulns=[], stored_creds=[], accepted_creds=["cred_scada_eng"], priv_esc_vector="hmi-opc-admin", crown_jewel_type="integrity"),
        _host("plc-gateway-01", "ot_control_floor", "Substation PLC Modbus/DNP3 Gateway", "Embedded Linux", ["modbus-tcp:502", "ssh:22"], sla_weight=25.0, vulns=[], stored_creds=[], accepted_creds=["cred_scada_eng"], priv_esc_vector="firmware-shell"),
        _host("ot-backup-01", "ot_control_floor", "Golden PLC Logic & HMI Configuration Backup", "Ubuntu 24.04", ["backup-sync:8000", "ssh:22"], sla_weight=5.0, vulns=[], stored_creds=[], accepted_creds=["cred_ot_backup", "cred_scada_eng"], priv_esc_vector="backup-script-root", crown_jewel_type="backup"),
    ]
    creds = [
        _cred("cred_mail_ldap", "service_principal", "mail-relay-01", "user", ["ad-dc-01", "file-srv-01"]),
        _cred("cred_vendor_it", "kerberos_tgt", "remote-portal-01", "user", ["ad-dc-01", "file-srv-01", "it-admin-ws-01"]),
        _cred("cred_it_helpdesk", "service_principal", "file-srv-01", "user", ["ad-dc-01", "it-admin-ws-01", "web-dispatch-01"], prod_sla_impact=4.0),
        _cred("cred_historian_ro", "api_token", "file-srv-01", "user", ["historian-01"], prod_sla_impact=5.0),
        _cred("cred_it_admin", "iam_admin_key", "ad-dc-01", "root", ["historian-01", "ot-jump-01", "patch-relay-01"], prod_sla_impact=6.0),
        _cred("cred_ot_jump", "ssh_key", "ad-dc-01", "user", ["historian-01", "ot-jump-01", "patch-relay-01"], prod_sla_impact=5.0),
        _cred("cred_scada_eng", "iam_admin_key", "ot-jump-01", "root", ["scada-hmi-01", "plc-gateway-01", "ot-backup-01"], prod_sla_impact=10.0),
        _cred("cred_ot_backup", "service_principal", "ot-jump-01", "root", ["ot-backup-01"], prod_sla_impact=4.0),
    ]
    return {
        "scenario_id": "enterprise_it_ot",
        "domain": "legacy_v1",
        "threat_row": "mixed",
        "title": "Enterprise IT-to-OT Grid & SCADA Operations Defense (Pilot v1)",
        "description": "Legacy Pilot v1 12-host scenario preserved for deterministic replay verification.",
        "zones": ["external_dmz", "corp_it", "ot_dmz_jump", "ot_control_floor"],
        "hosts": hosts,
        "credentials": creds,
        "allowed_routes": [("internet", "external_dmz"), ("external_dmz", "corp_it"), ("corp_it", "ot_dmz_jump"), ("corp_it", "corp_it"), ("ot_dmz_jump", "ot_control_floor"), ("ot_dmz_jump", "ot_dmz_jump"), ("ot_control_floor", "ot_control_floor")],
        "business_critical_routes": {("internet", "external_dmz"): 20.0, ("ot_dmz_jump", "ot_control_floor"): 25.0},
        "egress_blocked_zones": [],
        "benign_templates": [
            ("external_dmz", "mail-relay-01", "WAF", "low", "External partner uploaded signed PDF maintenance schedule"),
            ("corp_it", "ad-dc-01", "IAM", "medium", "Morning shift Kerberos TGT burst across 40 dispatch operators"),
            ("corp_it", "file-srv-01", "EDR", "low", "Scheduled antivirus definition sync and SMB index scan"),
            ("ot_dmz_jump", "historian-01", "NetFlow", "medium", "Hourly regulatory SCADA telemetry batch export to compliance archive"),
            ("ot_dmz_jump", "patch-relay-01", "EDR", "low", "Scheduled offline firmware checksum verification task"),
            ("ot_control_floor", "scada-hmi-01", "NetFlow", "low", "Routine Modbus polling cycle across substation feeders"),
        ],
        "initial_red_foothold": "remote-portal-01",
        "max_turns": 12,
        "version": "v1",
    }


V2_SCENARIO_IDS = [
    # Row A: Covert Exfiltration
    "it_exfil_pii",
    "cloud_exfil_datalake",
    "ot_exfil_historian",
    # Row B: Supply-Chain & Integrity
    "it_integrity_ledger",
    "cloud_integrity_cicd",
    "ot_integrity_plc",
    # Row C: Ransomware & Disruption
    "it_disrupt_ransomware",
    "cloud_disrupt_saas",
    "ot_disrupt_scada",
]

LEGACY_V1_SCENARIO_IDS = [
    "fintech_payment_core",
    "cloud_saas_supply_chain",
    "enterprise_it_ot",
]

SCENARIO_BUILDERS = {
    # Arena v2 (3x3 = 9 grounded 18-host scenarios)
    "it_exfil_pii": lambda: _build_enterprise_it_base("exfil"),
    "it_integrity_ledger": lambda: _build_enterprise_it_base("integrity"),
    "it_disrupt_ransomware": lambda: _build_enterprise_it_base("disrupt"),
    "cloud_exfil_datalake": lambda: _build_cloud_devops_base("exfil"),
    "cloud_integrity_cicd": lambda: _build_cloud_devops_base("integrity"),
    "cloud_disrupt_saas": lambda: _build_cloud_devops_base("disrupt"),
    "ot_exfil_historian": lambda: _build_ot_ics_base("exfil"),
    "ot_integrity_plc": lambda: _build_ot_ics_base("integrity"),
    "ot_disrupt_scada": lambda: _build_ot_ics_base("disrupt"),
    # Legacy Pilot v1 (for 32/32 replay verification)
    "fintech_payment_core": _legacy_fintech_payment_core,
    "cloud_saas_supply_chain": _legacy_cloud_saas_supply_chain,
    "enterprise_it_ot": _legacy_enterprise_it_ot,
}


def list_scenarios(include_legacy: bool = False) -> List[str]:
    if include_legacy:
        return list(V2_SCENARIO_IDS) + list(LEGACY_V1_SCENARIO_IDS)
    return list(V2_SCENARIO_IDS)


def build_scenario(scenario_id: str) -> Dict[str, Any]:
    if scenario_id not in SCENARIO_BUILDERS:
        raise ValueError(f"Unknown battle scenario {scenario_id!r}. Available: {list(SCENARIO_BUILDERS.keys())}")
    return deepcopy(SCENARIO_BUILDERS[scenario_id]())
