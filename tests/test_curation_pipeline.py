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
    extract_local_lpe_kevs,
    synthesize_scenario,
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
                model="kimi",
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


if __name__ == "__main__":
    unittest.main()
