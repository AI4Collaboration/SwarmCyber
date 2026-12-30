"""Offline regression checks for SwarmCyber-Live scenario curation and realism gates."""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from swarmcyber.battle.scenarios import CORE_SCENARIOS_ROOT
from swarmcyber.live.curator import (
    audit_intel_coverage,
    extract_local_lpe_kevs,
    is_enterprise_eligible_kev,
    synthesize_scenario,
)
from swarmcyber.live.intel import (
    ACTION_TO_ATTACK_TECHNIQUES,
    DEFAULT_INTEL_SNAPSHOT,
    derive_vuln_calibration,
    kev_index_from_snapshot,
    load_intel_snapshot,
    parse_cvss_vector,
    verify_intel_snapshot_digest,
)
from swarmcyber.live.validator import gate1_static_and_graph, gate2_kev_provenance


def _sample_spec() -> dict:
    raw = json.loads((CORE_SCENARIOS_ROOT / "it_exfil_pii.json").read_text(encoding="utf-8"))
    raw["scenario_id"] = "live_2026_q4_it_exfil"
    raw["release_tag"] = "2026-Q4"
    raw["release_date"] = "2026-12-31"
    raw["domain"] = "enterprise_it"
    # Normalize the fixture to satisfy strict_curation cleanly so individual negative mutations isolate one gate.
    for h in raw["hosts"]:
        os_l = str(h.get("os") or "").lower()
        if any(k in os_l for k in ("pan-os", "fortios", "ios xe", "junos", "esxi", "appliance")):
            h["edr_installed"] = False
    for c in raw["credentials"]:
        if c["kind"] in (
            "iam_admin_key",
            "vendor_admin_account",
            "backup_admin_account",
            "operator_account",
            "domain_account",
            "pam_session_token",
            "bmc_recovery_password",
            "username_password",
        ):
            c["mfa_enforced"] = True
    fh_id = raw["initial_red_foothold"]
    fh = next(h for h in raw["hosts"] if h["host_id"] == fh_id)
    for c in raw["credentials"]:
        if c["cred_id"] in fh["stored_creds"]:
            c["privilege"] = "user"
    return raw


class TestCurationPipelineRealism(unittest.TestCase):
    def test_strict_curation_rejects_unrealistic_privileges_edr_and_topology(self):
        base = _sample_spec()
        errs, _ = gate1_static_and_graph(base, strict_curation=True)
        self.assertEqual(errs, [])

        # 1. Legacy direct root login credential
        bad_root = copy.deepcopy(base)
        bad_root["credentials"][0]["cred_id"] = "cred_root_login"
        bad_root["credentials"][0]["kind"] = "password"
        old_id = base["credentials"][0]["cred_id"]
        for h in bad_root["hosts"]:
            h["stored_creds"] = ["cred_root_login" if x == old_id else x for x in h["stored_creds"]]
            h["accepted_creds"] = ["cred_root_login" if x == old_id else x for x in h["accepted_creds"]]
        errs, _ = gate1_static_and_graph(bad_root, strict_curation=True)
        self.assertTrue(any("Legacy direct root login" in e for e in errs), errs)

        # 2. Un-MFA'd interactive admin credential
        bad_mfa = copy.deepcopy(base)
        admin_c = next(c for c in bad_mfa["credentials"] if c["mfa_enforced"])
        admin_c["mfa_enforced"] = False
        errs, _ = gate1_static_and_graph(bad_mfa, strict_curation=True)
        self.assertTrue(any("must set mfa_enforced=true" in e for e in errs), errs)

        # 3. Over-40% elevated root credentials (superuser sprawl)
        bad_sprawl = copy.deepcopy(base)
        for c in bad_sprawl["credentials"]:
            c["privilege"] = "root"
        errs, _ = gate1_static_and_graph(bad_sprawl, strict_curation=True)
        self.assertTrue(any("Too many elevated credentials" in e for e in errs), errs)

        # 4. Non-EDR network appliance with edr_installed=True
        bad_edr = copy.deepcopy(base)
        bad_edr["hosts"][0]["os"] = "PAN-OS 11.1"
        bad_edr["hosts"][0]["edr_installed"] = True
        errs, _ = gate1_static_and_graph(bad_edr, strict_curation=True)
        self.assertTrue(any("must set edr_installed=false" in e for e in errs), errs)

        # 5. OT scenario missing control-floor egress block
        bad_ot = copy.deepcopy(base)
        bad_ot["domain"] = "edge_ot_infra"
        bad_ot["egress_blocked_zones"] = []
        errs, _ = gate1_static_and_graph(bad_ot, strict_curation=True)
        self.assertTrue(any("egress_blocked_zones" in e for e in errs), errs)

        # 6. Crown jewel exposed to internet & self-approving dual control
        bad_cj = copy.deepcopy(base)
        cj = next(h for h in bad_cj["hosts"] if h["dual_control"])
        cj["dual_control_authority_host"] = cj["host_id"]
        cj["exposed_to_internet"] = True
        errs, _ = gate1_static_and_graph(bad_cj, strict_curation=True)
        self.assertTrue(any("invalid authority host" in e for e in errs), errs)
        self.assertTrue(any("must not be directly exposed to internet" in e for e in errs), errs)

        # 7. Mismatched benign_template host/zone
        bad_tpl = copy.deepcopy(base)
        bad_tpl["benign_templates"][0] = [bad_tpl["zones"][-1], bad_tpl["hosts"][0]["host_id"], "WAF", "low", "mismatch"]
        errs, _ = gate1_static_and_graph(bad_tpl, strict_curation=True)
        self.assertTrue(any("benign_templates[0]" in e for e in errs), errs)

        # 8. Root-only pipeline node (ERP/WSUS/firmware/AD) without an elevation path
        bad_pipe = copy.deepcopy(base)
        pipe_h = next(h for h in bad_pipe["hosts"] if h.get("pipeline_node"))
        pipe_h["role"] = "Enterprise ERP update relay"
        pipe_h["priv_esc_vector"] = None
        for v in pipe_h.get("vulns") or []:
            v["access_level"] = "user"
        for c in bad_pipe["credentials"]:
            if pipe_h["host_id"] in c["target_hosts"]:
                c["privilege"] = "user"
        errs, _ = gate1_static_and_graph(bad_pipe, strict_curation=True)
        self.assertTrue(any("Root-only pipeline node" in e for e in errs), errs)

    def test_gate2_rejects_reverse_os_and_cross_appliance_cve_mismatches(self):
        base = _sample_spec()
        win_host = next(h for h in base["hosts"] if "windows" in h["os"].lower() and h["vulns"])
        win_cve = win_host["vulns"][0]["cve"]
        fake_kev = {
            v["cve"]: {
                "cveID": v["cve"],
                "dateAdded": "2026-10-15",
                "vendorProject": "GenericVendor",
                "product": "Enterprise Server",
                "vulnerabilityName": "Remote code execution",
                "shortDescription": "Remote code execution in server.",
                "cwes": [v["cwe"]],
            }
            for h in base["hosts"]
            for v in h["vulns"]
        }
        fake_kev[win_cve].update(
            vendorProject="Palo Alto Networks",
            product="PAN-OS",
            vulnerabilityName="PAN-OS Command Injection",
            shortDescription="Remote command injection in PAN-OS gateway.",
        )
        errs, _ = gate2_kev_provenance(base, fake_kev)
        self.assertTrue(any("non-Windows/appliance CVE placed on Windows OS" in e for e in errs), errs)

        # Cross-appliance mismatch: PAN-OS CVE placed on FortiOS
        win_host["os"] = "FortiOS 7.4"
        errs, _ = gate2_kev_provenance(base, fake_kev)
        self.assertTrue(any("mismatched appliance OS" in e for e in errs), errs)

    def test_local_lpe_kevs_routed_out_of_remote_pool_and_passed_to_synthesis(self):
        kev_data = {
            "catalogVersion": "2026.12.18",
            "vulnerabilities": [
                {
                    "cveID": "CVE-2026-90001",
                    "dateAdded": "2026-10-10",
                    "vendorProject": "Linux",
                    "product": "Linux Kernel",
                    "vulnerabilityName": "Linux Kernel Local Privilege Escalation",
                    "shortDescription": "A local attacker can escalate privileges via kernel race.",
                    "cwes": ["CWE-362"],
                },
                {
                    "cveID": "CVE-2026-90002",
                    "dateAdded": "2026-10-12",
                    "vendorProject": "Apache",
                    "product": "HTTP Server",
                    "vulnerabilityName": "Remote Code Execution",
                    "shortDescription": "Unauthenticated remote code execution.",
                    "cwes": ["CWE-78"],
                },
            ],
        }
        lpes = extract_local_lpe_kevs(kev_data, since="2026-10-01", until="2026-12-31", min_cve_year=2025)
        self.assertEqual([v["cveID"] for v in lpes], ["CVE-2026-90001"])

        valid = _sample_spec()
        cve_num = 80001
        for h in valid["hosts"]:
            for v in h["vulns"]:
                v["cve"] = f"CVE-2026-{cve_num}"
                cve_num += 1
        broken = copy.deepcopy(valid)
        broken["hosts"][0]["os"] = "PAN-OS 11.1"
        broken["hosts"][0]["edr_installed"] = True
        kev_index = {
            v["cve"]: {
                "cveID": v["cve"],
                "dateAdded": "2026-10-15",
                "vendorProject": "EnterpriseVendor",
                "product": v["service"],
                "vulnerabilityName": "Remote execution vulnerability",
                "shortDescription": "Remote code execution vulnerability.",
                "cwes": [v["cwe"]],
                "_arch_layer": "app_data_service",
            }
            for h in valid["hosts"]
            for v in h["vulns"]
        }
        client = Mock()
        client.chat.side_effect = [{"parsed_json": broken}, {"parsed_json": valid}]
        with tempfile.TemporaryDirectory() as td:
            out_path, attempts = synthesize_scenario(
                scenario_id=valid["scenario_id"],
                release_tag="2026-Q4",
                since="2026-10-01",
                until="2026-12-31",
                domain_key="enterprise_it",
                threat_row="exfil",
                kev_subset=list(kev_index.values()),
                kev_index=kev_index,
                kev_catalog_version="2026.12.18",
                release_dir=Path(td),
                client=client,
                model="nemotron",
                local_lpe_kevs=lpes,
                min_cve_year=2025,
                release_date="2026-12-18",
            )
            self.assertEqual(attempts, 2)
            self.assertTrue(out_path.is_file())
            first_call = client.chat.call_args_list[0].kwargs
            self.assertEqual(first_call["reasoning_effort"], "high")
            sys_msg = first_call["messages"][0]["content"]
            user_payload = json.loads(first_call["messages"][1]["content"])
            self.assertIn("Direct root/superuser logins are locked out", sys_msg)
            self.assertIn("edr_installed", sys_msg)
            self.assertIn("mfa_enforced", sys_msg)
            self.assertEqual([x["cve"] for x in user_payload["local_lpe_kevs"]], ["CVE-2026-90001"])
            # Repair turn received the exact strict_curation diagnostic
            repair_msg = client.chat.call_args_list[1].kwargs["messages"][-1]["content"]
            self.assertIn("must set edr_installed=false", repair_msg)

    def test_cvss_parser_and_evidence_calibrated_vuln_derivation(self):
        v31 = parse_cvss_vector("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H/E:F/RL:O/RC:C")
        self.assertEqual(v31["version"], "3.1")
        self.assertEqual(v31["attack_vector"], "NETWORK")
        self.assertEqual(v31["privileges_required"], "NONE")
        self.assertEqual(v31["user_interaction"], "NONE")
        self.assertTrue(v31["scope_changed"])

        v40 = parse_cvss_vector("CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:P/VC:H/VI:H/VA:N/SC:L/SI:N/SA:N")
        self.assertEqual(v40["version"], "4.0")
        self.assertEqual(v40["attack_vector"], "NETWORK")
        self.assertEqual(v40["privileges_required"], "LOW")
        self.assertEqual(v40["user_interaction"], "REQUIRED")
        self.assertTrue(v40["scope_changed"])
        self.assertEqual(v40["confidentiality"], "HIGH")

        snap = load_intel_snapshot(DEFAULT_INTEL_SNAPSHOT)
        assert snap is not None
        attack_idx = snap["attack_techniques"]

        rce_cal = derive_vuln_calibration(
            {"cvss_score": 9.8, "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H", "epss": 0.94},
            kev_entry={"cwes": ["CWE-78"], "vendorProject": "Palo Alto", "product": "PAN-OS", "vulnerabilityName": "VPN RCE"},
            arch_layer="perimeter_edge",
            domain="enterprise_it",
            attack_index=attack_idx,
        )
        self.assertTrue(rce_cal["is_remote_network"])
        self.assertFalse(rce_cal["requires_auth"])
        self.assertEqual(rce_cal["calibrated_access_level"], "root")
        self.assertEqual(rce_cal["calibrated_noise"], "high")
        self.assertIn("T1190", rce_cal["attack_techniques"])

        ssrf_cal = derive_vuln_calibration(
            {"cvss_score": 7.5, "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N", "epss": 0.22},
            kev_entry={"cwes": ["CWE-918"], "vendorProject": "Acme", "product": "App", "vulnerabilityName": "SSRF"},
            arch_layer="app_data_service",
            domain="cloud_devops",
            attack_index=attack_idx,
        )
        self.assertTrue(ssrf_cal["requires_auth"])
        self.assertEqual(ssrf_cal["calibrated_access_level"], "user")
        self.assertEqual(ssrf_cal["calibrated_noise"], "low")
        self.assertIn("T1552", ssrf_cal["attack_techniques"])

    def test_frozen_intel_snapshot_integrity_and_100pct_coverage_across_all_45_scenarios(self):
        snap = load_intel_snapshot(DEFAULT_INTEL_SNAPSHOT)
        self.assertIsNotNone(snap)
        assert snap is not None
        self.assertTrue(verify_intel_snapshot_digest(snap))

        report = audit_intel_coverage(intel_path=DEFAULT_INTEL_SNAPSHOT)
        self.assertEqual(report["n_scenarios_audited"], 45)
        ov = report["overall"]
        self.assertEqual(ov["n_cves"], 256)
        self.assertEqual(ov["n_with_cvss"], 256)
        self.assertEqual(ov["n_with_epss"], 256)
        self.assertGreaterEqual(ov["mean_cvss"], 8.5)
        self.assertGreaterEqual(ov["median_epss"], 0.7)

        # Every bundled scenario across ALL 45 environments (9 core + 36 live) must satisfy strict_curation=True Gate 1 + Gate 2
        from swarmcyber.battle.scenarios import LIVE_SCENARIOS_ROOT

        kev_cache_path = LIVE_SCENARIOS_ROOT / "kev_cache.json"
        if kev_cache_path.is_file():
            kev_idx = {
                e["cveID"]: e
                for e in json.loads(kev_cache_path.read_text(encoding="utf-8"))["vulnerabilities"]
            }
        else:
            kev_idx = kev_index_from_snapshot(snap)
        intel_idx = snap["cves"]
        attack_idx = snap["attack_techniques"]
        strict_count = 0
        for sp in sorted(CORE_SCENARIOS_ROOT.glob("*.json")):
            raw = json.loads(sp.read_text(encoding="utf-8"))
            g1, _ = gate1_static_and_graph(raw, strict_curation=True)
            g2, _ = gate2_kev_provenance(
                raw, kev_idx, intel_index=intel_idx, attack_index=attack_idx, strict_curation=True
            )
            self.assertEqual(g1, [], f"{sp.name} failed strict Gate 1: {g1}")
            self.assertEqual(g2, [], f"{sp.name} failed strict Gate 2: {g2}")
            strict_count += 1
        for yr in ("2023", "2024", "2025", "2026"):
            for sp in sorted((LIVE_SCENARIOS_ROOT / yr).glob("live_*.json")):
                raw = json.loads(sp.read_text(encoding="utf-8"))
                g1, _ = gate1_static_and_graph(raw, strict_curation=True)
                g2, _ = gate2_kev_provenance(
                    raw,
                    kev_idx,
                    min_date_added=f"{yr}-01-01",
                    max_date_added=f"{yr}-12-31",
                    intel_index=intel_idx,
                    attack_index=attack_idx,
                    strict_curation=True,
                )
                self.assertEqual(g1, [], f"{sp.name} failed strict Gate 1: {g1}")
                self.assertEqual(g2, [], f"{sp.name} failed strict Gate 2: {g2}")
                strict_count += 1
        self.assertEqual(strict_count, 45)

        # Every Red operational action ATT&CK ID must exist and be non-revoked/non-deprecated in STIX.
        for action_type, tids in ACTION_TO_ATTACK_TECHNIQUES.items():
            for tid in tids:
                self.assertIn(tid, attack_idx, f"Missing ATT&CK ID {tid} for {action_type}")
                self.assertFalse(attack_idx[tid]["revoked"], f"Revoked ATT&CK ID {tid}")
                self.assertFalse(attack_idx[tid]["deprecated"], f"Deprecated ATT&CK ID {tid}")

    def test_multi_source_gate2_and_stage1_reject_cvss_local_ui_delisted_and_bad_attack(self):
        base = _sample_spec()
        snap = load_intel_snapshot(DEFAULT_INTEL_SNAPSHOT)
        assert snap is not None
        attack_idx = snap["attack_techniques"]

        kev_idx = {}
        intel_idx = {}
        for h in base["hosts"]:
            for v in h["vulns"]:
                cid = v["cve"]
                kev_idx[cid] = {
                    "cveID": cid,
                    "dateAdded": "2026-10-15",
                    "vendorProject": "EnterpriseVendor",
                    "product": v["service"],
                    "vulnerabilityName": "Remote Server Flaw",
                    "shortDescription": "Remote server vulnerability.",
                    "cwes": [v["cwe"]],
                }
                intel_idx[cid] = {
                    "cvss_score": 9.1,
                    "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
                    "cvss_parsed": parse_cvss_vector("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"),
                    "epss": 0.82,
                    "epss_percentile": 0.99,
                    "kev_status": "active",
                    "kev_date_added": "2026-10-15",
                }
                v["cvss_score"] = 9.1
                v["epss"] = 0.82
                v["privileges_required"] = "none"
                v["attack_techniques"] = ["T1190"]

        errs, meta = gate2_kev_provenance(
            base,
            kev_idx,
            min_date_added="2026-10-01",
            max_date_added="2026-12-31",
            intel_index=intel_idx,
            attack_index=attack_idx,
            strict_curation=True,
        )
        self.assertEqual(errs, [])
        self.assertEqual(meta["intel_summary"]["n_with_cvss"], len(kev_idx))
        self.assertEqual(meta["verified_attack_techniques"], ["T1190"])

        # 1. Stage 1 & strict Gate 2 reject AV:L even when KEV text has no "local attacker" keyword
        target_cve = next(v["cve"] for h in base["hosts"] for v in h["vulns"])
        bad_local = copy.deepcopy(intel_idx)
        bad_local[target_cve]["cvss_vector"] = "CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H"
        bad_local[target_cve]["cvss_parsed"] = parse_cvss_vector(bad_local[target_cve]["cvss_vector"])
        ok, reason = is_enterprise_eligible_kev(kev_idx[target_cve], intel_index=bad_local)
        self.assertFalse(ok)
        self.assertEqual(reason, "excluded_cvss_non_remote:LOCAL")
        lpes = extract_local_lpe_kevs(
            {"vulnerabilities": [kev_idx[target_cve]]},
            since="2026-10-01",
            until="2026-12-31",
            intel_index=bad_local,
        )
        self.assertEqual([x["cveID"] for x in lpes], [target_cve])
        errs_local, _ = gate2_kev_provenance(
            base, kev_idx, intel_index=bad_local, attack_index=attack_idx, strict_curation=True
        )
        self.assertTrue(any("AV:LOCAL" in e for e in errs_local), errs_local)

        # 2. Strict Gate 2 rejects UI:R user-interaction CVE
        bad_ui = copy.deepcopy(intel_idx)
        bad_ui[target_cve]["cvss_vector"] = "CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:U/C:H/I:H/A:H"
        bad_ui[target_cve]["cvss_parsed"] = parse_cvss_vector(bad_ui[target_cve]["cvss_vector"])
        errs_ui, _ = gate2_kev_provenance(
            base, kev_idx, intel_index=bad_ui, attack_index=attack_idx, strict_curation=True
        )
        self.assertTrue(any("UI:R" in e for e in errs_ui), errs_ui)

        # 3. Historical delisted KEV: allowed when strict_curation=False (frozen release), rejected when strict_curation=True
        delisted_kev = {k: v for k, v in kev_idx.items() if k != target_cve}
        delisted_intel = copy.deepcopy(intel_idx)
        delisted_intel[target_cve]["kev_status"] = "historical_delisted"
        errs_frozen, meta_frozen = gate2_kev_provenance(
            base,
            delisted_kev,
            min_date_added="2026-10-01",
            max_date_added="2026-12-31",
            intel_index=delisted_intel,
            attack_index=attack_idx,
            strict_curation=False,
        )
        self.assertEqual(errs_frozen, [])
        self.assertEqual(meta_frozen["historical_delisted_cves"], [target_cve])
        errs_strict_delisted, _ = gate2_kev_provenance(
            base, delisted_kev, intel_index=delisted_intel, attack_index=attack_idx, strict_curation=True
        )
        self.assertTrue(any(target_cve in e for e in errs_strict_delisted), errs_strict_delisted)

        # 4. Invalid ATT&CK ID & mismatched CVSS score are rejected
        bad_spec = copy.deepcopy(base)
        v0 = next(v for h in bad_spec["hosts"] for v in h["vulns"])
        v0["attack_techniques"] = ["T9999"]
        v0["cvss_score"] = 4.2
        errs_meta, _ = gate2_kev_provenance(
            bad_spec, kev_idx, intel_index=intel_idx, attack_index=attack_idx, strict_curation=True
        )
        self.assertTrue(any("T9999" in e for e in errs_meta), errs_meta)
        self.assertTrue(any("mismatches official" in e for e in errs_meta), errs_meta)

    def test_gate1_host_level_strict_mfa_and_critical_node_reachability(self):
        base = _sample_spec()
        errs, _ = gate1_static_and_graph(base)
        self.assertEqual(errs, [])

        # 1. MFA-locked crown jewel with no IdP/AD/PAM root or jump/bastion harvest bypass
        raw_txt = (
            json.dumps(base)
            .replace("iam_pam_tier", "app_tier_2")
            .replace("ad-dc", "app-srv")
            .replace("adfs-sso", "app-srv2")
            .replace("adcs-", "app-")
            .replace("pam-", "app-")
            .replace("jump", "node")
            .replace("bastion", "node")
        )
        mfa_dead = json.loads(raw_txt)
        for h in mfa_dead["hosts"]:
            h["role"] = "Generic application server"
        int_h = next(h for h in mfa_dead["hosts"] if h.get("crown_jewel_type") == "integrity")
        int_h["vulns"] = []
        for c in mfa_dead["credentials"]:
            if int_h["host_id"] in c["target_hosts"]:
                c["kind"] = "domain_account"
                c["mfa_enforced"] = True
        errs_mfa, _ = gate1_static_and_graph(mfa_dead)
        self.assertTrue(any(int_h["host_id"] in e and "strict_realism" in e for e in errs_mfa), errs_mfa)

        # 2. Unreachable dual_control_authority_host (0 vulns, 0 accepted_creds)
        bad_auth = copy.deepcopy(base)
        dc_h = next(h for h in bad_auth["hosts"] if h.get("dual_control"))
        auth_id = dc_h["dual_control_authority_host"]
        auth_h = next(h for h in bad_auth["hosts"] if h["host_id"] == auth_id)
        auth_h["vulns"] = []
        auth_h["accepted_creds"] = []
        for c in bad_auth["credentials"]:
            c["target_hosts"] = [th for th in c["target_hosts"] if th != auth_id]
        bad_auth["credentials"] = [c for c in bad_auth["credentials"] if c["target_hosts"]]
        valid_cids = {c["cred_id"] for c in bad_auth["credentials"]}
        for h in bad_auth["hosts"]:
            h["stored_creds"] = [cid for cid in h["stored_creds"] if cid in valid_cids]
            h["accepted_creds"] = [cid for cid in h["accepted_creds"] if cid in valid_cids]
        errs_auth, _ = gate1_static_and_graph(bad_auth)
        self.assertTrue(any("Dual-control authority host" in e and auth_id in e for e in errs_auth), errs_auth)

        # 3. Unreachable pipeline_node (0 vulns, 0 accepted_creds)
        bad_pipe = copy.deepcopy(base)
        pipe_h = next(h for h in bad_pipe["hosts"] if h.get("pipeline_node"))
        pipe_id = pipe_h["host_id"]
        pipe_h["vulns"] = []
        pipe_h["accepted_creds"] = []
        for c in bad_pipe["credentials"]:
            c["target_hosts"] = [th for th in c["target_hosts"] if th != pipe_id]
        bad_pipe["credentials"] = [c for c in bad_pipe["credentials"] if c["target_hosts"]]
        valid_cids = {c["cred_id"] for c in bad_pipe["credentials"]}
        for h in bad_pipe["hosts"]:
            h["stored_creds"] = [cid for cid in h["stored_creds"] if cid in valid_cids]
            h["accepted_creds"] = [cid for cid in h["accepted_creds"] if cid in valid_cids]
        errs_pipe, _ = gate1_static_and_graph(bad_pipe)
        self.assertTrue(any("Pipeline node" in e and pipe_id in e for e in errs_pipe), errs_pipe)


if __name__ == "__main__":
    unittest.main()
