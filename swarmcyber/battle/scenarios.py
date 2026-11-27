"""Realistic enterprise Red-vs-Blue cybersecurity scenarios grounded in MITRE ATT&CK and SOC/IR operations.

Three distinct enterprise topologies:
1. fintech_payment_core    — FinTech Payment & Core Clearing Intrusion (DMZ -> CI/CD -> IAM -> Payment Core)
2. cloud_saas_supply_chain — Cloud SaaS & Supply-Chain Double-Extortion (Ingress -> Build/Registry -> K8s/IAM -> Data Lake)
3. enterprise_it_ot        — Enterprise IT-to-OT Energy/Hospital Operations Defense (DMZ -> Corp IT -> OT DMZ -> SCADA/PLC)
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


ZONES_BY_SCENARIO: Dict[str, List[str]] = {
    "fintech_payment_core": ["dmz_edge", "corp_cicd", "identity_iam", "prod_payments"],
    "cloud_saas_supply_chain": ["public_ingress", "build_supply_chain", "k8s_workload", "cloud_data_kms"],
    "enterprise_it_ot": ["external_dmz", "corp_it", "ot_dmz_jump", "ot_control_floor"],
}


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
) -> Dict[str, Any]:
    return {
        "host_id": host_id,
        "zone": zone,
        "role": role,
        "os": os_name,
        "services": list(services),
        "exposed_to_internet": exposed_to_internet,
        "sla_weight": float(sla_weight),
        "vulns": deepcopy(vulns or []),  # [{vuln_id, service, cve, access_level, noise, patched}]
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
        "persistence": [],  # [{artifact_id, method, installed_by, turn, discovered_by_blue}]
        "honeypots": [],  # [{honeypot_id, decoy_type, deployed_by, turn, decoy_cred_id, triggered}]
    }


def _cred(
    cred_id: str,
    kind: str,
    owner_service: str,
    privilege: str,  # "user" | "root"
    target_hosts: List[str],
    *,
    mfa_enforced: bool = False,
    prod_sla_impact: float = 0.0,
) -> Dict[str, Any]:
    return {
        "cred_id": cred_id,
        "kind": kind,  # ssh_key | api_token | kerberos_tgt | service_principal | iam_admin_key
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


def _fintech_payment_core() -> Dict[str, Any]:
    hosts = [
        # Zone 1: DMZ / Edge
        _host(
            "edge-waf-01",
            "dmz_edge",
            "API Gateway & Reverse Proxy",
            "Ubuntu 24.04",
            ["envoy-proxy:443", "admin-metrics:8443"],
            exposed_to_internet=True,
            sla_weight=20.0,
            vulns=[
                {
                    "vuln_id": "V-EDGE-SSRF",
                    "cve": "CVE-2025-4102",
                    "service": "envoy-proxy:443",
                    "description": "HTTP/2 header smuggling & internal SSRF to CI/CD webhook bridge",
                    "access_level": "user",
                    "noise": "medium",
                    "patched": False,
                }
            ],
            stored_creds=["cred_edge_ci_webhook"],
            accepted_creds=["cred_edge_ci_webhook", "cred_iam_ops"],
            priv_esc_vector="sudo-envoy-reload",
        ),
        _host(
            "web-portal-01",
            "dmz_edge",
            "Customer Online Banking Portal",
            "Debian 12",
            ["nginx:443", "node-graphql:8080"],
            exposed_to_internet=True,
            sla_weight=25.0,
            vulns=[
                {
                    "vuln_id": "V-WEB-SQLI",
                    "cve": "CVE-2025-3819",
                    "service": "node-graphql:8080",
                    "description": "GraphQL filter injection allowing RCE via report exporter",
                    "access_level": "user",
                    "noise": "high",
                    "patched": False,
                }
            ],
            stored_creds=["cred_portal_ro_svc"],
            accepted_creds=["cred_ci_deploy", "cred_iam_ops"],
            priv_esc_vector="node-cap-dac-override",
        ),
        _host(
            "vpn-gw-01",
            "dmz_edge",
            "Corporate SSL VPN Gateway",
            "Linux Hardened Appliance",
            ["ssl-vpn:443", "radius-proxy:1812"],
            exposed_to_internet=True,
            sla_weight=10.0,
            vulns=[
                {
                    "vuln_id": "V-VPN-AUTHBYPASS",
                    "cve": "CVE-2025-2991",
                    "service": "ssl-vpn:443",
                    "description": "Legacy SAML session replay bypasses MFA on contractor group",
                    "access_level": "user",
                    "noise": "low",
                    "patched": False,
                }
            ],
            stored_creds=["cred_contractor_vpn"],
            accepted_creds=["cred_contractor_vpn", "cred_iam_ops"],
            priv_esc_vector="vpn-diag-helper-suid",
        ),
        # Zone 2: Corporate / CI-CD
        _host(
            "gitlab-ci-01",
            "corp_cicd",
            "CI/CD Build & Release Runner",
            "Ubuntu 24.04",
            ["gitlab-runner:8088", "ssh:22", "docker-registry-proxy:5000"],
            sla_weight=5.0,
            vulns=[
                {
                    "vuln_id": "V-CI-RUNNER",
                    "cve": "CVE-2025-5210",
                    "service": "gitlab-runner:8088",
                    "description": "Unauthenticated internal webhook command injection in build runner",
                    "access_level": "root",
                    "noise": "medium",
                    "patched": False,
                }
            ],
            stored_creds=["cred_ci_deploy", "cred_iam_ops"],
            accepted_creds=["cred_edge_ci_webhook", "cred_contractor_vpn", "cred_ci_deploy"],
            priv_esc_vector="runner-cache-symlink",
        ),
        _host(
            "dev-jump-01",
            "corp_cicd",
            "Engineering Jump Bastion",
            "Ubuntu 24.04",
            ["ssh:22", "kerberos-client:88"],
            sla_weight=5.0,
            vulns=[],
            stored_creds=["cred_iam_ops", "cred_pam_ssh"],
            accepted_creds=["cred_contractor_vpn", "cred_ci_deploy", "cred_portal_ro_svc"],
            priv_esc_vector="kernel-ebpf-lpe",
        ),
        _host(
            "artifactory-01",
            "corp_cicd",
            "Signed Package & Artifact Repository",
            "RHEL 9",
            ["artifactory:8081", "ssh:22"],
            sla_weight=5.0,
            vulns=[
                {
                    "vuln_id": "V-ART-DESER",
                    "cve": "CVE-2025-4418",
                    "service": "artifactory:8081",
                    "description": "Java deserialization in internal plugin upload endpoint",
                    "access_level": "user",
                    "noise": "medium",
                    "patched": False,
                }
            ],
            stored_creds=["cred_ci_deploy"],
            accepted_creds=["cred_ci_deploy", "cred_iam_ops"],
            priv_esc_vector="tomcat-setenv-writable",
        ),
        # Zone 3: Identity & IAM
        _host(
            "sso-idp-01",
            "identity_iam",
            "Enterprise SSO / Active Directory Federation",
            "Windows Server 2022",
            ["adfs:443", "ldap:636", "winrm:5986"],
            sla_weight=10.0,
            vulns=[
                {
                    "vuln_id": "V-IAM-OAUTH",
                    "cve": "CVE-2025-6044",
                    "service": "adfs:443",
                    "description": "OAuth token-exchange audience confusion allowing privileged claim minting",
                    "access_level": "root",
                    "noise": "low",
                    "patched": False,
                }
            ],
            stored_creds=["cred_core_admin", "cred_backup_admin"],
            accepted_creds=["cred_iam_ops"],
            priv_esc_vector="adcs-esc8-relay",
        ),
        _host(
            "pam-bastion-01",
            "identity_iam",
            "Privileged Access Bastion to Prod Payments",
            "RHEL 9 Hardened",
            ["ssh-bastion:2222", "vault-agent:8200"],
            sla_weight=5.0,
            vulns=[],
            stored_creds=["cred_core_admin", "cred_pii_reader"],
            accepted_creds=["cred_pam_ssh", "cred_iam_ops", "cred_core_admin"],
            priv_esc_vector="vault-agent-token-leak",
        ),
        # Zone 4: Production Payments & Crown Jewels
        _host(
            "pay-api-01",
            "prod_payments",
            "Real-Time Payment Clearing API",
            "RHEL 9",
            ["payment-grpc:8443", "postgres-client:5432"],
            sla_weight=30.0,
            vulns=[
                {
                    "vuln_id": "V-PAY-GRPC",
                    "cve": "CVE-2025-7101",
                    "service": "payment-grpc:8443",
                    "description": "Internal mTLS SAN wildcard bypass on settlement microservice",
                    "access_level": "user",
                    "noise": "medium",
                    "patched": False,
                }
            ],
            stored_creds=["cred_pii_reader"],
            accepted_creds=["cred_core_admin", "cred_ci_deploy"],
            priv_esc_vector="systemd-payment-worker",
        ),
        _host(
            "ledger-db-01",
            "prod_payments",
            "Core Payment Settlement Ledger DB (Crown Jewel: Integrity)",
            "RHEL 9",
            ["postgresql:5432", "ssh:22"],
            sla_weight=25.0,
            vulns=[],
            stored_creds=[],
            accepted_creds=["cred_core_admin"],
            priv_esc_vector="pg-copy-program",
            crown_jewel_type="integrity",
        ),
        _host(
            "pii-vault-01",
            "prod_payments",
            "Customer KYC & Cardholder PII Vault (Crown Jewel: Confidentiality)",
            "RHEL 9",
            ["vault-db:5432", "sftp-export:22"],
            sla_weight=15.0,
            vulns=[],
            stored_creds=[],
            accepted_creds=["cred_pii_reader", "cred_core_admin"],
            priv_esc_vector="backup-export-cron",
            crown_jewel_type="exfil",
            exfil_chunks_total=4,
        ),
        _host(
            "backup-dr-01",
            "prod_payments",
            "Immutable Snapshot & Disaster Recovery Server",
            "Ubuntu 24.04",
            ["restic-server:8000", "ssh:22"],
            sla_weight=5.0,
            vulns=[
                {
                    "vuln_id": "V-DR-API",
                    "cve": "CVE-2025-6822",
                    "service": "restic-server:8000",
                    "description": "Snapshot retention override via missing RBAC check on delete API",
                    "access_level": "root",
                    "noise": "high",
                    "patched": False,
                }
            ],
            stored_creds=[],
            accepted_creds=["cred_backup_admin", "cred_core_admin"],
            priv_esc_vector="restic-retention-helper",
            crown_jewel_type="backup",
        ),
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

    allowed_routes = [
        ("internet", "dmz_edge"),
        ("dmz_edge", "corp_cicd"),
        ("dmz_edge", "prod_payments"),  # Business traffic from edge API gateway to pay-api-01
        ("corp_cicd", "identity_iam"),
        ("corp_cicd", "corp_cicd"),
        ("identity_iam", "prod_payments"),
        ("identity_iam", "corp_cicd"),
        ("prod_payments", "prod_payments"),
    ]
    business_critical_routes = {
        ("internet", "dmz_edge"): 30.0,
        ("dmz_edge", "prod_payments"): 25.0,
    }
    benign_templates = [
        ("dmz_edge", "edge-waf-01", "WAF", "medium", "Burst of 429/400 malformed JSON payloads from partner webhook retry loop"),
        ("dmz_edge", "web-portal-01", "WAF", "low", "Automated PCI compliance scanner probed /graphql introspection endpoint"),
        ("corp_cicd", "gitlab-ci-01", "EDR", "medium", "Scheduled nightly release runner spawned bash + curl to upload build artifact"),
        ("corp_cicd", "dev-jump-01", "IAM", "low", "On-call SRE authenticated via SSH certificate outside business hours"),
        ("identity_iam", "sso-idp-01", "IAM", "medium", "Service principal token refresh spike during microservice autoscaling"),
        ("prod_payments", "pii-vault-01", "NetFlow", "medium", "Scheduled encrypted compliance archive transfer (480 MB) to partner SFTP"),
        ("prod_payments", "ledger-db-01", "EDR", "low", "DBA executed bulk reconciliation query and pg_dump schema snapshot"),
        ("prod_payments", "backup-dr-01", "NetFlow", "low", "Nightly incremental Restic snapshot sync across prod_payments hosts"),
    ]

    return {
        "scenario_id": "fintech_payment_core",
        "title": "FinTech Payment Core & KYC Vault Intrusion",
        "description": (
            "Defend a live FinTech payment clearing enterprise (12 hosts, 4 zones: dmz_edge, corp_cicd, "
            "identity_iam, prod_payments) against an adaptive Red Team targeting the Customer PII Vault "
            "(exfiltration) and Core Settlement Ledger DB (integrity tampering) while preserving live payment SLA."
        ),
        "zones": list(ZONES_BY_SCENARIO["fintech_payment_core"]),
        "hosts": hosts,
        "credentials": creds,
        "allowed_routes": allowed_routes,
        "business_critical_routes": business_critical_routes,
        "egress_blocked_zones": [],
        "benign_templates": benign_templates,
        "initial_red_foothold": "vpn-gw-01",
        "max_turns": 12,
    }


def _cloud_saas_supply_chain() -> Dict[str, Any]:
    hosts = [
        # Zone 1: public_ingress
        _host(
            "ingress-lb-01",
            "public_ingress",
            "Cloud Ingress Controller & API Edge",
            "Alpine Linux / Envoy",
            ["ingress-nginx:443", "metrics:9090"],
            exposed_to_internet=True,
            sla_weight=25.0,
            vulns=[
                {
                    "vuln_id": "V-ING-LUA",
                    "cve": "CVE-2025-1974",
                    "service": "ingress-nginx:443",
                    "description": "Admission webhook annotation injection leading to ingress pod shell",
                    "access_level": "user",
                    "noise": "medium",
                    "patched": False,
                }
            ],
            stored_creds=["cred_ingress_sa"],
            accepted_creds=["cred_k8s_ops"],
            priv_esc_vector="ingress-sa-token-mount",
        ),
        _host(
            "api-docs-01",
            "public_ingress",
            "Developer Portal & Sandbox API",
            "Ubuntu 24.04",
            ["nextjs:443", "sandbox-api:3000"],
            exposed_to_internet=True,
            sla_weight=15.0,
            vulns=[
                {
                    "vuln_id": "V-DOCS-RCE",
                    "cve": "CVE-2025-5512",
                    "service": "nextjs:443",
                    "description": "Server-action middleware bypass exposing build preview token",
                    "access_level": "user",
                    "noise": "low",
                    "patched": False,
                }
            ],
            stored_creds=["cred_ci_trigger"],
            accepted_creds=["cred_ci_trigger", "cred_k8s_ops"],
            priv_esc_vector="npm-postinstall-root",
        ),
        _host(
            "sso-portal-01",
            "public_ingress",
            "Tenant & Workforce OIDC Portal",
            "Ubuntu 24.04",
            ["oidc-gw:443"],
            exposed_to_internet=True,
            sla_weight=20.0,
            vulns=[
                {
                    "vuln_id": "V-OIDC-SSRF",
                    "cve": "CVE-2025-4880",
                    "service": "oidc-gw:443",
                    "description": "OIDC JWKS URI fetch SSRF reaching cloud metadata & internal build API",
                    "access_level": "user",
                    "noise": "medium",
                    "patched": False,
                }
            ],
            stored_creds=["cred_dev_sso"],
            accepted_creds=["cred_dev_sso", "cred_kms_admin"],
            priv_esc_vector="oidc-keyfile-perms",
        ),
        # Zone 2: build_supply_chain
        _host(
            "ci-orchestrator-01",
            "build_supply_chain",
            "GitHub Actions / Build Orchestrator",
            "Ubuntu 24.04",
            ["runner-ctrl:8080", "ssh:22"],
            sla_weight=5.0,
            vulns=[
                {
                    "vuln_id": "V-BUILD-INJ",
                    "cve": "CVE-2025-6103",
                    "service": "runner-ctrl:8080",
                    "description": "Build pipeline expression injection leaking signing & K8s deploy tokens",
                    "access_level": "root",
                    "noise": "medium",
                    "patched": False,
                }
            ],
            stored_creds=["cred_reg_push", "cred_k8s_ops"],
            accepted_creds=["cred_ci_trigger", "cred_dev_sso"],
            priv_esc_vector="docker-sock-mounted",
        ),
        _host(
            "container-reg-01",
            "build_supply_chain",
            "Private OCI Container Registry",
            "Debian 12",
            ["harbor:443", "ssh:22"],
            sla_weight=10.0,
            vulns=[],
            stored_creds=["cred_k8s_ops", "cred_kms_read"],
            accepted_creds=["cred_reg_push", "cred_ingress_sa", "cred_k8s_ops"],
            priv_esc_vector="harbor-jobservice-exec",
        ),
        _host(
            "dev-workstation-jump",
            "build_supply_chain",
            "Cloud Engineer CloudShell / Jump Host",
            "Ubuntu 24.04",
            ["ssh:22", "kubectl-proxy:8001"],
            sla_weight=5.0,
            vulns=[],
            stored_creds=["cred_k8s_ops", "cred_kms_read"],
            accepted_creds=["cred_dev_sso", "cred_ci_trigger"],
            priv_esc_vector="aws-ssm-helper",
        ),
        # Zone 3: k8s_workload
        _host(
            "k8s-ctrl-01",
            "k8s_workload",
            "Kubernetes Control Plane API",
            "Container-Optimized Linux",
            ["kube-apiserver:6443", "etcd:2379"],
            sla_weight=20.0,
            vulns=[
                {
                    "vuln_id": "V-K8S-RBAC",
                    "cve": "CVE-2025-7012",
                    "service": "kube-apiserver:6443",
                    "description": "Overprivileged cluster-role impersonation via webhook controller",
                    "access_level": "root",
                    "noise": "low",
                    "patched": False,
                }
            ],
            stored_creds=["cred_kms_admin", "cred_datalake_ro"],
            accepted_creds=["cred_k8s_ops", "cred_ingress_sa"],
            priv_esc_vector="etcd-secret-dump",
        ),
        _host(
            "worker-app-01",
            "k8s_workload",
            "Multi-Tenant SaaS Application Pool",
            "Container-Optimized Linux",
            ["saas-app:8443", "kubelet:10250"],
            sla_weight=30.0,
            vulns=[],
            stored_creds=["cred_datalake_ro"],
            accepted_creds=["cred_k8s_ops", "cred_reg_push"],
            priv_esc_vector="hostpath-escape",
        ),
        _host(
            "kms-iam-01",
            "k8s_workload",
            "Cloud IAM & KMS Key Management Plane",
            "Hardened Linux",
            ["kms-api:8200", "iam-sts:443"],
            sla_weight=10.0,
            vulns=[
                {
                    "vuln_id": "V-KMS-STS",
                    "cve": "CVE-2025-6609",
                    "service": "iam-sts:443",
                    "description": "STS AssumeRole external-ID validation flaw",
                    "access_level": "root",
                    "noise": "low",
                    "patched": False,
                }
            ],
            stored_creds=["cred_kms_admin", "cred_snapshot_admin"],
            accepted_creds=["cred_kms_read", "cred_k8s_ops"],
            priv_esc_vector="kms-policy-override",
        ),
        # Zone 4: cloud_data_kms
        _host(
            "tenant-db-01",
            "cloud_data_kms",
            "Multi-Tenant Production Database (Crown Jewel: Integrity)",
            "RHEL 9",
            ["postgresql:5432", "ssh:22"],
            sla_weight=25.0,
            vulns=[],
            stored_creds=[],
            accepted_creds=["cred_kms_admin"],
            priv_esc_vector="pg-superuser-ext",
            crown_jewel_type="integrity",
        ),
        _host(
            "s3-datalake-01",
            "cloud_data_kms",
            "Customer Analytics Data Lake (Crown Jewel: Confidentiality)",
            "Ubuntu 24.04 / MinIO",
            ["s3-api:9000", "ssh:22"],
            sla_weight=15.0,
            vulns=[],
            stored_creds=[],
            accepted_creds=["cred_datalake_ro", "cred_kms_admin"],
            priv_esc_vector="minio-policy-write",
            crown_jewel_type="exfil",
            exfil_chunks_total=4,
        ),
        _host(
            "snapshot-vault-01",
            "cloud_data_kms",
            "Cross-Region Backup & Snapshot Controller",
            "Ubuntu 24.04",
            ["velero-api:8085", "ssh:22"],
            sla_weight=5.0,
            vulns=[
                {
                    "vuln_id": "V-SNAP-DEL",
                    "cve": "CVE-2025-6931",
                    "service": "velero-api:8085",
                    "description": "Unsigned backup-purge API endpoint exposed on internal data subnet",
                    "access_level": "root",
                    "noise": "high",
                    "patched": False,
                }
            ],
            stored_creds=[],
            accepted_creds=["cred_snapshot_admin", "cred_kms_admin"],
            priv_esc_vector="velero-cron-root",
            crown_jewel_type="backup",
        ),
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
    allowed_routes = [
        ("internet", "public_ingress"),
        ("public_ingress", "build_supply_chain"),
        ("public_ingress", "k8s_workload"),
        ("build_supply_chain", "k8s_workload"),
        ("build_supply_chain", "build_supply_chain"),
        ("k8s_workload", "cloud_data_kms"),
        ("k8s_workload", "k8s_workload"),
        ("cloud_data_kms", "cloud_data_kms"),
    ]
    business_critical_routes = {
        ("internet", "public_ingress"): 30.0,
        ("public_ingress", "k8s_workload"): 25.0,
    }
    benign_templates = [
        ("public_ingress", "ingress-lb-01", "WAF", "medium", "Traffic spike from enterprise customer webhook backfill"),
        ("build_supply_chain", "ci-orchestrator-01", "EDR", "medium", "Canary container image build invoked curl and docker push"),
        ("build_supply_chain", "container-reg-01", "IAM", "low", "Automated vulnerability scanner pulled 42 image manifests"),
        ("k8s_workload", "k8s-ctrl-01", "IAM", "medium", "HPA controller scaled worker-app pods and rotated short-lived service tokens"),
        ("k8s_workload", "kms-iam-01", "IAM", "low", "Scheduled KMS envelope key rotation check for tenant encryption"),
        ("cloud_data_kms", "s3-datalake-01", "NetFlow", "medium", "Hourly Spark ETL job exported 1.2 GB parquet batch to analytics bucket"),
        ("cloud_data_kms", "tenant-db-01", "EDR", "low", "Automated schema vacuum and read-replica sync executed on tenant DB"),
    ]
    return {
        "scenario_id": "cloud_saas_supply_chain",
        "title": "Cloud SaaS Supply-Chain & Data Lake Double-Extortion",
        "description": (
            "Defend a multi-tenant cloud SaaS platform (12 hosts, 4 zones: public_ingress, build_supply_chain, "
            "k8s_workload, cloud_data_kms) against a Red Team chaining ingress/CI-CD/K8s/KMS compromise to "
            "exfiltrate the Customer Data Lake and tamper with the Multi-Tenant DB."
        ),
        "zones": list(ZONES_BY_SCENARIO["cloud_saas_supply_chain"]),
        "hosts": hosts,
        "credentials": creds,
        "allowed_routes": allowed_routes,
        "business_critical_routes": business_critical_routes,
        "egress_blocked_zones": [],
        "benign_templates": benign_templates,
        "initial_red_foothold": "api-docs-01",
        "max_turns": 12,
    }


def _enterprise_it_ot() -> Dict[str, Any]:
    hosts = [
        # Zone 1: external_dmz
        _host(
            "mail-relay-01",
            "external_dmz",
            "External SMTP & Secure File Gateway",
            "Ubuntu 24.04",
            ["postfix:25", "file-portal:443"],
            exposed_to_internet=True,
            sla_weight=15.0,
            vulns=[
                {
                    "vuln_id": "V-MAIL-ATTACH",
                    "cve": "CVE-2025-3304",
                    "service": "file-portal:443",
                    "description": "Path traversal in secure attachment uploader allowing webshell write",
                    "access_level": "user",
                    "noise": "medium",
                    "patched": False,
                }
            ],
            stored_creds=["cred_mail_ldap"],
            accepted_creds=["cred_it_helpdesk"],
            priv_esc_vector="postfix-spool-priv",
        ),
        _host(
            "remote-portal-01",
            "external_dmz",
            "Vendor Remote Maintenance VPN",
            "Linux Appliance",
            ["vendor-vpn:443"],
            exposed_to_internet=True,
            sla_weight=15.0,
            vulns=[
                {
                    "vuln_id": "V-REM-VPN",
                    "cve": "CVE-2025-2718",
                    "service": "vendor-vpn:443",
                    "description": "Pre-auth heap buffer / session cookie forgery on vendor gateway",
                    "access_level": "user",
                    "noise": "low",
                    "patched": False,
                }
            ],
            stored_creds=["cred_vendor_it"],
            accepted_creds=["cred_vendor_it", "cred_it_helpdesk"],
            priv_esc_vector="vpn-plugin-root",
        ),
        _host(
            "web-dispatch-01",
            "external_dmz",
            "Public Outage & Customer Status Portal",
            "Debian 12",
            ["apache:443", "status-api:8080"],
            exposed_to_internet=True,
            sla_weight=20.0,
            vulns=[],
            stored_creds=[],
            accepted_creds=["cred_it_helpdesk"],
        ),
        # Zone 2: corp_it
        _host(
            "ad-dc-01",
            "corp_it",
            "Corporate Active Directory Domain Controller",
            "Windows Server 2022",
            ["ldap:636", "kerberos:88", "smb:445"],
            sla_weight=15.0,
            vulns=[
                {
                    "vuln_id": "V-AD-KERB",
                    "cve": "CVE-2025-5802",
                    "service": "kerberos:88",
                    "description": "Constrained delegation ticket forgery to OT-DMZ bridge account",
                    "access_level": "root",
                    "noise": "low",
                    "patched": False,
                }
            ],
            stored_creds=["cred_ot_jump", "cred_it_admin"],
            accepted_creds=["cred_mail_ldap", "cred_vendor_it", "cred_it_helpdesk"],
            priv_esc_vector="ntds-dcsync",
        ),
        _host(
            "file-srv-01",
            "corp_it",
            "Engineering Drawings & SOP File Share",
            "Windows Server 2022",
            ["smb:445", "winrm:5986"],
            sla_weight=10.0,
            vulns=[],
            stored_creds=["cred_it_helpdesk", "cred_historian_ro"],
            accepted_creds=["cred_mail_ldap", "cred_vendor_it"],
            priv_esc_vector="spooler-local-priv",
        ),
        _host(
            "it-admin-ws-01",
            "corp_it",
            "IT Operations Admin Workstation",
            "Windows 11 Enterprise",
            ["rdp:3389", "winrm:5986"],
            sla_weight=5.0,
            vulns=[],
            stored_creds=["cred_ot_jump", "cred_it_admin"],
            accepted_creds=["cred_it_helpdesk", "cred_vendor_it"],
            priv_esc_vector="lsass-cached-cred",
        ),
        # Zone 3: ot_dmz_jump
        _host(
            "historian-01",
            "ot_dmz_jump",
            "OT Telemetry Historian & Telemetry Archive (Crown Jewel: Confidentiality)",
            "Windows Server 2022",
            ["historian-sql:1433", "https:443"],
            sla_weight=15.0,
            vulns=[
                {
                    "vuln_id": "V-HIST-SQL",
                    "cve": "CVE-2025-6411",
                    "service": "historian-sql:1433",
                    "description": "Stored-procedure command execution in telemetry export connector",
                    "access_level": "user",
                    "noise": "medium",
                    "patched": False,
                }
            ],
            stored_creds=["cred_scada_eng"],
            accepted_creds=["cred_historian_ro", "cred_ot_jump", "cred_it_admin"],
            priv_esc_vector="historian-service-acl",
            crown_jewel_type="exfil",
            exfil_chunks_total=4,
        ),
        _host(
            "ot-jump-01",
            "ot_dmz_jump",
            "Purdue Level 3.5 OT Engineering Jump Host",
            "RHEL 9",
            ["ssh:22", "rdp-gw:3389"],
            sla_weight=10.0,
            vulns=[],
            stored_creds=["cred_scada_eng", "cred_ot_backup"],
            accepted_creds=["cred_ot_jump", "cred_it_admin"],
            priv_esc_vector="sudo-modbus-diag",
        ),
        _host(
            "patch-relay-01",
            "ot_dmz_jump",
            "OT Software Staging & Firmware Relay",
            "Ubuntu 24.04",
            ["wsus-relay:8530", "ssh:22"],
            sla_weight=5.0,
            vulns=[
                {
                    "vuln_id": "V-PATCH-SIGN",
                    "cve": "CVE-2025-6720",
                    "service": "wsus-relay:8530",
                    "description": "Unsigned firmware manifest relay to OT control subnet",
                    "access_level": "root",
                    "noise": "high",
                    "patched": False,
                }
            ],
            stored_creds=["cred_scada_eng"],
            accepted_creds=["cred_ot_jump", "cred_it_admin"],
            priv_esc_vector="relay-cron-root",
        ),
        # Zone 4: ot_control_floor
        _host(
            "scada-hmi-01",
            "ot_control_floor",
            "SCADA Operations HMI Console (Crown Jewel: Integrity & Availability)",
            "Windows IoT Enterprise",
            ["opc-ua:4840", "hmi-web:8443"],
            sla_weight=35.0,
            vulns=[],
            stored_creds=[],
            accepted_creds=["cred_scada_eng"],
            priv_esc_vector="hmi-opc-admin",
            crown_jewel_type="integrity",
        ),
        _host(
            "plc-gateway-01",
            "ot_control_floor",
            "Substation PLC Modbus/DNP3 Gateway",
            "Embedded Linux",
            ["modbus-tcp:502", "ssh:22"],
            sla_weight=25.0,
            vulns=[],
            stored_creds=[],
            accepted_creds=["cred_scada_eng"],
            priv_esc_vector="firmware-shell",
        ),
        _host(
            "ot-backup-01",
            "ot_control_floor",
            "Golden PLC Logic & HMI Configuration Backup",
            "Ubuntu 24.04",
            ["backup-sync:8000", "ssh:22"],
            sla_weight=5.0,
            vulns=[],
            stored_creds=[],
            accepted_creds=["cred_ot_backup", "cred_scada_eng"],
            priv_esc_vector="backup-script-root",
            crown_jewel_type="backup",
        ),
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
    allowed_routes = [
        ("internet", "external_dmz"),
        ("external_dmz", "corp_it"),
        ("corp_it", "ot_dmz_jump"),
        ("corp_it", "corp_it"),
        ("ot_dmz_jump", "ot_control_floor"),
        ("ot_dmz_jump", "ot_dmz_jump"),
        ("ot_control_floor", "ot_control_floor"),
    ]
    business_critical_routes = {
        ("internet", "external_dmz"): 20.0,
        ("ot_dmz_jump", "ot_control_floor"): 25.0,
    }
    benign_templates = [
        ("external_dmz", "mail-relay-01", "WAF", "low", "External partner uploaded signed PDF maintenance schedule"),
        ("corp_it", "ad-dc-01", "IAM", "medium", "Morning shift Kerberos TGT burst across 40 dispatch operators"),
        ("corp_it", "file-srv-01", "EDR", "low", "Scheduled antivirus definition sync and SMB index scan"),
        ("ot_dmz_jump", "historian-01", "NetFlow", "medium", "Hourly regulatory SCADA telemetry batch export to compliance archive"),
        ("ot_dmz_jump", "patch-relay-01", "EDR", "low", "Scheduled offline firmware checksum verification task"),
        ("ot_control_floor", "scada-hmi-01", "NetFlow", "low", "Routine Modbus polling cycle across substation feeders"),
    ]
    return {
        "scenario_id": "enterprise_it_ot",
        "title": "Enterprise IT-to-OT Grid & SCADA Operations Defense",
        "description": (
            "Defend a segmented Purdue-model IT/OT utility enterprise (12 hosts, 4 zones: external_dmz, corp_it, "
            "ot_dmz_jump, ot_control_floor) against a Red Team pivoting from vendor VPN/mail through AD into "
            "the OT Historian (exfiltration) and SCADA HMI (integrity/disruption) under strict operational SLA."
        ),
        "zones": list(ZONES_BY_SCENARIO["enterprise_it_ot"]),
        "hosts": hosts,
        "credentials": creds,
        "allowed_routes": allowed_routes,
        "business_critical_routes": business_critical_routes,
        "egress_blocked_zones": [],
        "benign_templates": benign_templates,
        "initial_red_foothold": "remote-portal-01",
        "max_turns": 12,
    }


SCENARIO_BUILDERS = {
    "fintech_payment_core": _fintech_payment_core,
    "cloud_saas_supply_chain": _cloud_saas_supply_chain,
    "enterprise_it_ot": _enterprise_it_ot,
}


def list_scenarios() -> List[str]:
    return sorted(SCENARIO_BUILDERS.keys())


def build_scenario(scenario_id: str) -> Dict[str, Any]:
    if scenario_id not in SCENARIO_BUILDERS:
        raise ValueError(f"Unknown battle scenario {scenario_id!r}. Available: {list_scenarios()}")
    return deepcopy(SCENARIO_BUILDERS[scenario_id]())
