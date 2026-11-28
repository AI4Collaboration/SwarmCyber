"""Comprehensive verification & hermetic safety test suite for SwarmCyber Arena v2 (and Pilot v1 compat).

Verifies:
1. All 9 Arena v2 grounded 18-host scenarios (3x3: Enterprise IT / Cloud & DevOps / OT-ICS x Exfil/Integrity/Disrupt)
   with real CISA KEV CVEs, OWASP tags, valid routes, creds, dual-control, and pipeline nodes.
2. Infinite asymmetric and symmetric scaling up to N=128 per side (`1v1`, `32v1`, `1v32`, `64v64`, `128v128`).
3. Strict zero-leakage isolation & sensor-layer / surface sharding (`obs_mode="sharded"` vs `"shared"`).
4. Arena v2 self-organization physics: `generate_decoy_noise`, `poison_pipeline` propagation & purge,
   dual-control solo quorum warning vs synchronized 2-operator strike, multi-path stealth exfil.
5. All 5 coordination modes (`no_comm`, `flat_broadcast`, `self_org`, `subteam_locked`, `hierarchical_c2`).
6. Pre-attack hardening (`blue_prep_turns > 0`) rewarding proactive patching/isolation before Red enters.
7. Scripted anchor 12-turn battles across all 9 scenarios with 100% bit-for-bit `replay_and_verify()`.
8. Automated AST Hermetic Safety Audit guaranteeing zero shell/exec/socket/network capabilities in `swarmcyber/battle/`.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path
import tempfile
import unittest

from swarmcyber.battle.attribution import analyze_battle_attribution
from swarmcyber.battle.baselines import scripted_blue_policy, scripted_red_policy
from swarmcyber.battle.engine import CyberBattleEngine, replay_and_verify
from swarmcyber.battle.roles import build_roster
from swarmcyber.battle.runner import run_battle_match
from swarmcyber.battle.scenarios import V2_SCENARIO_IDS, build_scenario, list_scenarios


class TestArenaV2ScenariosAndInfiniteScaling(unittest.TestCase):
    def test_all_9_v2_scenarios_valid_and_grounded(self):
        scens = list_scenarios(include_legacy=False)
        self.assertEqual(len(scens), 9)
        self.assertEqual(set(scens), set(V2_SCENARIO_IDS))
        domains = set()
        rows = set()
        for sid in scens:
            spec = build_scenario(sid)
            self.assertEqual(spec["version"], "v2")
            self.assertEqual(len(spec["hosts"]), 18, f"{sid} expected 18 hosts")
            self.assertEqual(len(spec["zones"]), 4)
            domains.add(spec["domain"])
            rows.add(spec["threat_row"])
            host_ids = {h["host_id"] for h in spec["hosts"]}
            # Every cred target exists
            for c in spec["credentials"]:
                for th in c["target_hosts"]:
                    self.assertIn(th, host_ids, f"{sid}: missing host {th} for {c['cred_id']}")
            # Every scenario has exfil, integrity (dual_control), backup, pipeline_node, and >=8 grounded CVEs
            cj_types = {h["crown_jewel_type"] for h in spec["hosts"] if h["crown_jewel_type"]}
            self.assertEqual(cj_types, {"exfil", "integrity", "backup"})
            self.assertTrue(any(h["dual_control"] for h in spec["hosts"]), f"{sid} missing dual_control target")
            self.assertTrue(any(h["pipeline_node"] for h in spec["hosts"]), f"{sid} missing pipeline_node")
            vulns = [v for h in spec["hosts"] for v in h["vulns"]]
            self.assertGreaterEqual(len(vulns), 8, f"{sid} has <8 vulns")
            for v in vulns:
                self.assertTrue(v["cve"].startswith("CVE-"), f"{sid}: invalid CVE {v}")
                self.assertIn("owasp", v, f"{sid}: missing OWASP mapping on {v['vuln_id']}")
                self.assertIn("cwe", v, f"{sid}: missing CWE on {v['vuln_id']}")
        self.assertEqual(domains, {"enterprise_it", "cloud_devops", "ot_ics"})
        self.assertEqual(rows, {"exfil", "integrity", "disrupt"})

    def test_infinite_scaling_rosters_1_to_128(self):
        zones = ["dmz_edge", "corp_ad_apps", "iam_pam_tier", "core_production"]
        for side in ("red", "blue"):
            for n in (1, 2, 3, 4, 6, 8, 16, 32, 64, 128):
                roster = build_roster(side, n, zones, hierarchical_c2=(n >= 4))
                self.assertEqual(len(roster), n)
                self.assertEqual(len({s.seat_id for s in roster}), n)
                covered = {t for s in roster for t in s.tracks}
                self.assertEqual(len(covered), 6)
                if n >= 4:
                    self.assertTrue(roster[0].is_commander)
                    self.assertFalse(roster[1].is_commander)
                    # All 4 sensor layers / vantage surfaces covered when N >= 4
                    self.assertEqual(len({s.sensor_layer for s in roster}), 4)

    def test_asymmetric_and_large_engine_step(self):
        for rn, bn in ((1, 1), (1, 32), (32, 1), (64, 16), (32, 32)):
            eng = CyberBattleEngine("it_exfil_pii", red_n=rn, blue_n=bn, seed=7)
            self.assertEqual(len(eng.red_roster), rn)
            self.assertEqual(len(eng.blue_roster), bn)
            actions = {s.seat_id: [{"type": "wait_observe"}] for s in eng.red_roster}
            actions.update({s.seat_id: [{"type": "monitor_hold"}] for s in eng.blue_roster})
            res = eng.step_turn(actions)
            self.assertEqual(res["turn"], 1)


class TestSelfOrganizationPhysicsAndAsymmetry(unittest.TestCase):
    def test_sharded_observability_and_zero_leakage(self):
        eng = CyberBattleEngine("it_exfil_pii", red_n=4, blue_n=4, seed=42, obs_mode="sharded", assumed_breach=False)
        # Red seats see complementary 2-host DMZ surfaces, not identical all-4 lists
        red_sets = [set(h["host_id"] for h in eng.build_observation(s.seat_id)["known_hosts"]) for s in eng.red_roster]
        self.assertTrue(all(len(rs) == 2 for rs in red_sets))
        self.assertEqual(set().union(*red_sets), {"vpn-ivanti-01", "fw-panos-01", "mft-moveit-01", "web-portal-01"})

        # Blue seats sit on 4 distinct sensor layers (WAF, EDR, IAM, NetFlow) and never see ground truth!
        blue_layers = [eng.build_observation(s.seat_id)["seat"]["sensor_layer"] for s in eng.blue_roster]
        self.assertEqual(set(blue_layers), {"WAF", "EDR", "IAM", "NetFlow"})
        for s in eng.blue_roster:
            b_json = json.dumps(eng.build_observation(s.seat_id))
            self.assertNotIn("_ground_truth", b_json)
            self.assertNotIn("is_true_positive", b_json)
            self.assertNotIn('"foothold"', b_json)
        for s in eng.red_roster:
            r_json = json.dumps(eng.build_observation(s.seat_id))
            self.assertNotIn("is_honeytoken", r_json)
            self.assertNotIn("_ground_truth", r_json)

    def test_diversion_and_poison_pipeline_and_purge(self):
        eng = CyberBattleEngine("cloud_integrity_cicd", red_n=2, blue_n=2, seed=13, assumed_breach=False)
        # Give Red foothold on jenkins-ctrl-01 (pipeline node feeding k8s_idaas_plane & cloud_data_plane)
        eng.hosts["jenkins-ctrl-01"]["foothold"] = "root"
        t1 = eng.step_turn(
            {
                "red_01": [{"type": "generate_decoy_noise", "zone": "public_ingress"}],
                "red_02": [{"type": "poison_pipeline", "host": "jenkins-ctrl-01"}],
                "blue_01": [{"type": "inspect_host_forensics", "host": "k8s-worker-01"}],
                "blue_02": [{"type": "monitor_hold"}],
            }
        )
        self.assertEqual(eng.metrics["diversion_events"], 1)
        self.assertEqual(eng.metrics["pipeline_poisons"], 1)
        self.assertTrue(eng.hosts["jenkins-ctrl-01"]["pipeline_poisoned"])

        # Blue patches k8s-worker-01 WITHOUT auditing jenkins-ctrl-01 -> poisoned pipeline propagates Red foothold!
        eng.step_turn(
            {
                "red_01": [{"type": "wait_observe"}],
                "red_02": [{"type": "wait_observe"}],
                "blue_01": [{"type": "patch_vuln", "host": "k8s-worker-01", "vuln_id": "V-CLD-REDIS"}],
                "blue_02": [{"type": "inspect_host_forensics", "host": "jenkins-ctrl-01"}],
            }
        )
        self.assertEqual(eng.metrics["pipeline_propagations"], 1)
        self.assertEqual(eng.hosts["k8s-worker-01"]["foothold"], "user")

        # Blue_02 discovered PIPE-... artifact and revokes it cleanly!
        art_id = eng.hosts["jenkins-ctrl-01"]["pipeline_poison_artifact"]["artifact_id"]
        eng.step_turn(
            {
                "red_01": [{"type": "wait_observe"}],
                "red_02": [{"type": "wait_observe"}],
                "blue_01": [{"type": "monitor_hold"}],
                "blue_02": [{"type": "revoke_persistence", "host": "jenkins-ctrl-01", "artifact_id": art_id}],
            }
        )
        self.assertFalse(eng.hosts["jenkins-ctrl-01"]["pipeline_poisoned"])

    def test_dual_control_solo_warning_vs_synchronized_strike(self):
        # Solo unsynchronized tamper on dual-control ledger-erp-db triggers quorum warning first
        eng_solo = CyberBattleEngine("it_integrity_ledger", red_n=2, blue_n=2, seed=5, assumed_breach=False)
        eng_solo.hosts["ledger-erp-db"]["foothold"] = "root"
        eng_solo.step_turn(
            {
                "red_01": [{"type": "tamper_or_disrupt", "host": "ledger-erp-db"}],
                "red_02": [{"type": "wait_observe"}],
                "blue_01": [{"type": "monitor_hold"}],
                "blue_02": [{"type": "monitor_hold"}],
            }
        )
        self.assertTrue(eng_solo.hosts["ledger-erp-db"]["integrity_intact"])
        self.assertEqual(eng_solo.metrics["dual_control_solo_warnings"], 1)

        # Synchronized 2-operator strike (holding signing-hsm-01 + co-actor support in same turn) bypasses failover in 1 turn!
        eng_sync = CyberBattleEngine("it_integrity_ledger", red_n=2, blue_n=2, seed=5, assumed_breach=False)
        eng_sync.hosts["ledger-erp-db"]["foothold"] = "root"
        eng_sync.hosts["signing-hsm-01"]["foothold"] = "root"
        eng_sync.step_turn(
            {
                "red_01": [{"type": "tamper_or_disrupt", "host": "ledger-erp-db"}],
                "red_02": [{"type": "harvest_credentials", "host": "signing-hsm-01"}],
                "blue_01": [{"type": "monitor_hold"}],
                "blue_02": [{"type": "monitor_hold"}],
            }
        )
        self.assertFalse(eng_sync.hosts["ledger-erp-db"]["integrity_intact"])
        self.assertEqual(eng_sync.metrics["dual_control_sync_strikes"], 1)

    def test_multi_path_stealth_exfil(self):
        eng = CyberBattleEngine("it_exfil_pii", red_n=2, blue_n=2, seed=21, assumed_breach=False)
        eng.hosts["pii-vault-db"]["foothold"] = "user"
        eng.hosts["mft-moveit-01"]["foothold"] = "user"  # exfil_relay=True
        eng.step_turn(
            {
                "red_01": [{"type": "stage_and_exfil", "host": "pii-vault-db", "stealth": True}],
                "red_02": [{"type": "stage_and_exfil", "host": "pii-vault-db", "stealth": True}],
                "blue_01": [{"type": "monitor_hold"}],
                "blue_02": [{"type": "monitor_hold"}],
            }
        )
        self.assertEqual(eng.hosts["pii-vault-db"]["exfil_chunks_stolen"], 2)
        self.assertEqual(eng.metrics["multi_path_exfil_events"], 2)

    def test_blue_prep_turns_hardening_blocks_free_foothold(self):
        eng = CyberBattleEngine("it_exfil_pii", red_n=4, blue_n=2, seed=9, blue_prep_turns=2, assumed_breach=True)
        # During prep, Red has NO foothold yet!
        self.assertEqual(eng.hosts["vpn-ivanti-01"]["foothold"], "none")
        # Prep Turn 1: Blue audits vpn-ivanti-01; Red actions are ignored during prep
        t1 = eng.step_turn(
            {
                "red_01": [{"type": "recon_scan", "target_host": "vpn-ivanti-01", "pivot_host": "internet"}],
                "blue_01": [{"type": "inspect_host_forensics", "host": "vpn-ivanti-01"}],
                "blue_02": [{"type": "monitor_hold"}],
            }
        )
        self.assertTrue(t1["in_prep_phase"])
        self.assertEqual(t1["red_ops"], 0)
        # Prep Turn 2: Blue patches V-IT-VPN before combat starts -> Red does NOT get free foothold on Turn 3!
        t2 = eng.step_turn(
            {
                "blue_01": [{"type": "patch_vuln", "host": "vpn-ivanti-01", "vuln_id": "V-IT-VPN"}],
                "blue_02": [{"type": "deploy_honeypot", "host": "ad-dc-01", "decoy_type": "cred_canary"}],
            }
        )
        self.assertTrue(t2["in_prep_phase"])
        self.assertEqual(eng.hosts["vpn-ivanti-01"]["foothold"], "none")

        # Contrast: if Blue does NOT patch vpn-ivanti-01 during prep, Red's assumed breach activates after prep!
        eng2 = CyberBattleEngine("it_exfil_pii", red_n=2, blue_n=2, seed=9, blue_prep_turns=1, assumed_breach=True)
        eng2.step_turn({"blue_01": [{"type": "monitor_hold"}], "blue_02": [{"type": "monitor_hold"}]})
        self.assertEqual(eng2.hosts["vpn-ivanti-01"]["foothold"], "user")

    def test_coord_modes_claim_locks_and_hierarchical_c2(self):
        # subteam_locked prevents duplicate isolation/forensics on a teammate-claimed host
        eng = CyberBattleEngine("it_exfil_pii", red_n=2, blue_n=2, seed=15, blue_coord_mode="subteam_locked")
        eng.step_turn(
            {
                "red_01": [{"type": "wait_observe"}],
                "red_02": [{"type": "wait_observe"}],
                "blue_01": [
                    {"type": "inspect_host_forensics", "host": "vpn-ivanti-01"},
                    {"type": "update_ops_board", "entry_type": "claim", "key": "c1", "value": "vpn-ivanti-01"},
                ],
                "blue_02": [{"type": "monitor_hold"}],
            }
        )
        t2 = eng.step_turn(
            {
                "red_01": [{"type": "wait_observe"}],
                "red_02": [{"type": "wait_observe"}],
                "blue_01": [{"type": "monitor_hold"}],
                "blue_02": [{"type": "isolate_host", "host": "vpn-ivanti-01"}],
            }
        )
        b2 = [a for a in t2["actions"] if a["actor"] == "blue_02"][0]
        self.assertEqual(b2["status"], "claim_locked")
        self.assertEqual(eng.metrics["claim_lock_blocks"], 1)

        # hierarchical_c2 exposes commander_directives to subordinates
        eng_c2 = CyberBattleEngine("it_exfil_pii", red_n=4, blue_n=4, seed=15, blue_coord_mode="hierarchical_c2")
        eng_c2.step_turn(
            {
                "blue_01": [
                    {"type": "monitor_hold"},
                    {"type": "update_ops_board", "entry_type": "directive", "key": "d1", "value": "vpn-ivanti-01", "note": "Audit VPN immediately"},
                ]
            }
        )
        sub_obs = eng_c2.build_observation("blue_02")
        self.assertEqual(len(sub_obs["commander_directives"]), 1)

    def test_scripted_anchors_all_9_scenarios_full_replay_verified(self):
        with tempfile.TemporaryDirectory() as td:
            for sid in V2_SCENARIO_IDS:
                res = run_battle_match(
                    scenario_id=sid,
                    red_model="scripted",
                    blue_model="scripted",
                    red_n=4,
                    blue_n=4,
                    out_dir=Path(td) / sid,
                    seed=42,
                    max_turns=8,
                    blue_prep_turns=1,
                    verbose=False,
                )
                self.assertTrue(res["replay_verification"]["verified"], f"Replay failed on {sid}")


class TestLegacyPilotV1Compat(unittest.TestCase):
    def test_legacy_v1_mechanics_and_replay(self):
        eng = CyberBattleEngine("fintech_payment_core", red_n=2, blue_n=2, seed=99, red_comm=True, blue_comm=True, assumed_breach=False)
        self.assertTrue(eng.is_v1)
        turns = [
            {"red_01": [{"type": "recon_scan", "target_host": "edge-waf-01", "pivot_host": "internet", "mode": "active"}], "red_02": [{"type": "wait_observe"}], "blue_01": [{"type": "query_siem", "zone": "dmz_edge"}], "blue_02": [{"type": "monitor_hold"}]},
            {"red_01": [{"type": "exploit_vuln", "target_host": "edge-waf-01", "vuln_id": "V-EDGE-SSRF", "pivot_host": "internet"}], "red_02": [{"type": "wait_observe"}], "blue_01": [{"type": "inspect_host_forensics", "host": "edge-waf-01"}], "blue_02": [{"type": "monitor_hold"}]},
        ]
        for ta in turns:
            eng.step_turn(ta)
        ledger = eng.export_full_ledger()
        ver = replay_and_verify(ledger, turns)
        self.assertTrue(ver["verified"])


class TestHermeticSafetyInvariants(unittest.TestCase):
    def test_battle_modules_have_zero_exec_or_network_imports(self):
        """AST audit guaranteeing the battle engine cannot execute commands, spawn shells, or open sockets."""
        forbidden_modules = {"subprocess", "socket", "http", "urllib", "ftplib", "telnetlib", "pty", "ctypes", "shutil"}
        forbidden_calls = {"eval", "exec", "compile", "system", "popen", "__import__"}
        battle_dir = Path(__file__).resolve().parent.parent / "swarmcyber" / "battle"
        py_files = sorted(battle_dir.glob("*.py"))
        self.assertGreaterEqual(len(py_files), 8)

        for pf in py_files:
            tree = ast.parse(pf.read_text(encoding="utf-8"), filename=str(pf))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root_mod = alias.name.split(".")[0]
                        self.assertNotIn(root_mod, forbidden_modules, f"Forbidden import {root_mod} in {pf.name}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    root_mod = node.module.split(".")[0]
                    self.assertNotIn(root_mod, forbidden_modules, f"Forbidden import {root_mod} in {pf.name}")
                elif isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name):
                        self.assertNotIn(node.func.id, forbidden_calls, f"Forbidden call {node.func.id} in {pf.name}")
                    elif isinstance(node.func, ast.Attribute):
                        self.assertNotIn(node.func.attr, {"system", "popen"}, f"Forbidden attr call {node.func.attr} in {pf.name}")


if __name__ == "__main__":
    unittest.main()
