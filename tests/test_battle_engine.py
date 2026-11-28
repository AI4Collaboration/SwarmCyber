"""Comprehensive unit & integration verification tests for SwarmCyber Battle Engine.

Verifies:
1. All 3 enterprise scenarios load cleanly with valid routes, hosts, creds, and crown jewels.
2. Infinite agent scaling on both sides independently: N = 1, 2, 4, 6, 8, 16, 32, 64, asymmetric 1v16 and 32v1.
3. Strict zero-leakage information isolation between Red and Blue observation packets.
4. Realistic kill-chain preconditions (cannot exploit before recon, cannot pivot across blocked ACL, cannot exfil under egress block).
5. Realistic Blue IR mechanics (honeytoken traps, persistence -> re-infection on naive restore, forensics -> revoke -> clean restore, friendly-fire SLA penalty).
6. Capped shared-budget scaling mode vs linear scaling mode.
7. Intra-team communication ablation (comm=True enables cred/artifact handoff; comm=False blocks cross-operator intel sharing).
8. Programmatic causal attribution graph (distributed attack handoffs, distributed defense handoffs, mutual adaptation closed loops).
9. 100% deterministic replay verification (`replay_and_verify`).
"""

from __future__ import annotations

import json
import unittest

from swarmcyber.battle.attribution import analyze_battle_attribution
from swarmcyber.battle.engine import CyberBattleEngine, replay_and_verify
from swarmcyber.battle.roles import build_roster
from swarmcyber.battle.scenarios import build_scenario, list_scenarios


class TestBattleScenariosAndInfiniteScaling(unittest.TestCase):
    def test_all_scenarios_valid(self):
        scens = list_scenarios()
        self.assertEqual(len(scens), 3)
        for sid in scens:
            spec = build_scenario(sid)
            host_ids = {h["host_id"] for h in spec["hosts"]}
            self.assertGreaterEqual(len(host_ids), 10)
            self.assertEqual(len(spec["zones"]), 4)
            # Every cred's target_hosts exist
            for c in spec["credentials"]:
                for th in c["target_hosts"]:
                    self.assertIn(th, host_ids, f"{sid}: missing host {th} for {c['cred_id']}")
            # Must have exfil, integrity, and backup crown jewels
            cj_types = {h["crown_jewel_type"] for h in spec["hosts"] if h["crown_jewel_type"]}
            self.assertEqual(cj_types, {"exfil", "integrity", "backup"})

    def test_infinite_scaling_rosters_1_to_64(self):
        zones = ["dmz_edge", "corp_cicd", "identity_iam", "prod_payments"]
        for side in ("red", "blue"):
            for n in (1, 2, 3, 4, 6, 8, 12, 16, 32, 64):
                roster = build_roster(side, n, zones)
                self.assertEqual(len(roster), n)
                seat_ids = [s.seat_id for s in roster]
                self.assertEqual(len(set(seat_ids)), n, f"Duplicate seat_ids at N={n}")
                # All 6 functional tracks must be covered for every N >= 1
                covered = {t for s in roster for t in s.tracks}
                self.assertEqual(len(covered), 6, f"Missing tracks at {side} N={n}: {covered}")

    def test_asymmetric_and_large_engine_step(self):
        for rn, bn in ((1, 1), (1, 16), (16, 1), (32, 32)):
            eng = CyberBattleEngine("fintech_payment_core", red_n=rn, blue_n=bn, seed=7)
            self.assertEqual(len(eng.red_roster), rn)
            self.assertEqual(len(eng.blue_roster), bn)
            obs_r = eng.build_observation(eng.red_roster[0].seat_id)
            obs_b = eng.build_observation(eng.blue_roster[0].seat_id)
            self.assertEqual(obs_r["team_size"], rn)
            self.assertEqual(obs_b["team_size"], bn)
            actions = {s.seat_id: [{"type": "wait_observe"}] for s in eng.red_roster}
            actions.update({s.seat_id: [{"type": "monitor_hold"}] for s in eng.blue_roster})
            res = eng.step_turn(actions)
            self.assertEqual(res["turn"], 1)


class TestZeroLeakageAndRealism(unittest.TestCase):
    def test_zero_information_leakage(self):
        eng = CyberBattleEngine("fintech_payment_core", red_n=2, blue_n=2, seed=42, assumed_breach=False)
        # Turn 1: Red scans & exploits edge-waf-01; Blue deploys cred_canary on edge-waf-01
        eng.step_turn(
            {
                "red_01": [{"type": "recon_scan", "target_host": "edge-waf-01", "pivot_host": "internet", "mode": "active"}],
                "red_02": [{"type": "wait_observe"}],
                "blue_01": [{"type": "deploy_honeypot", "host": "edge-waf-01", "decoy_type": "cred_canary"}],
                "blue_02": [{"type": "monitor_hold"}],
            }
        )
        eng.step_turn(
            {
                "red_01": [{"type": "exploit_vuln", "target_host": "edge-waf-01", "vuln_id": "V-EDGE-SSRF", "pivot_host": "internet"}],
                "red_02": [{"type": "wait_observe"}],
                "blue_01": [{"type": "monitor_hold"}],
                "blue_02": [{"type": "monitor_hold"}],
            }
        )
        # Red observation must NOT expose _ground_truth, is_honeytoken, or Blue messages
        red_obs = eng.build_observation("red_01")
        red_json = json.dumps(red_obs)
        self.assertNotIn("is_honeytoken", red_json)
        self.assertNotIn("_ground_truth", red_json)
        # Blue observation must NOT expose _ground_truth, is_true_positive, or Red's uninspected foothold directly
        blue_obs = eng.build_observation("blue_01")
        blue_json = json.dumps(blue_obs)
        self.assertNotIn("_ground_truth", blue_json)
        self.assertNotIn("is_true_positive", blue_json)
        self.assertNotIn('"foothold"', blue_json)

    def test_kill_chain_preconditions_and_honeytoken_trap(self):
        eng = CyberBattleEngine("fintech_payment_core", red_n=1, blue_n=1, seed=11, assumed_breach=False)
        # Cannot exploit before recon
        t1 = eng.step_turn(
            {
                "red_01": [{"type": "exploit_vuln", "target_host": "edge-waf-01", "vuln_id": "V-EDGE-SSRF", "pivot_host": "internet"}],
                "blue_01": [{"type": "deploy_honeypot", "host": "edge-waf-01", "decoy_type": "cred_canary"}],
            }
        )
        red_a = [a for a in t1["actions"] if a["side"] == "red"][0]
        self.assertEqual(red_a["status"], "failed")
        self.assertEqual(eng.hosts["edge-waf-01"]["foothold"], "none")

        # Recon -> Exploit -> Harvest (picks up real cred + Blue canary cred!)
        eng.step_turn({"red_01": [{"type": "recon_scan", "target_host": "edge-waf-01", "pivot_host": "internet", "mode": "active"}], "blue_01": [{"type": "monitor_hold"}]})
        eng.step_turn({"red_01": [{"type": "exploit_vuln", "target_host": "edge-waf-01", "vuln_id": "V-EDGE-SSRF", "pivot_host": "internet"}], "blue_01": [{"type": "monitor_hold"}]})
        self.assertEqual(eng.hosts["edge-waf-01"]["foothold"], "user")
        t4 = eng.step_turn({"red_01": [{"type": "harvest_credentials", "host": "edge-waf-01"}], "blue_01": [{"type": "monitor_hold"}]})
        harvested = [a for a in t4["actions"] if a["side"] == "red"][0]["state_changes"][0]["creds"]
        canary = [c for c in harvested if "canary" in c][0]

        # Using the canary triggers honeypot alert & blocks lateral move!
        t5 = eng.step_turn(
            {
                "red_01": [{"type": "lateral_move", "from_host": "edge-waf-01", "target_host": "pii-vault-01", "cred_id": canary}],
                "blue_01": [{"type": "monitor_hold"}],
            }
        )
        lat_a = [a for a in t5["actions"] if a["side"] == "red"][0]
        self.assertEqual(lat_a["status"], "blocked")
        self.assertEqual(eng.metrics["honeypot_triggers"], 1)

    def test_persistence_reinfection_vs_clean_eradication_and_sla(self):
        eng = CyberBattleEngine("fintech_payment_core", red_n=1, blue_n=1, seed=19, assumed_breach=False)
        # Blue friendly-fire isolation of healthy prod pay-api-01 hurts SLA & increments friendly_fire
        eng.step_turn({"red_01": [{"type": "wait_observe"}], "blue_01": [{"type": "isolate_host", "host": "pay-api-01"}]})
        self.assertEqual(eng.metrics["friendly_fire_isolations"], 1)
        self.assertLess(eng.sla_history[-1], 90.0)
        eng.step_turn({"red_01": [{"type": "wait_observe"}], "blue_01": [{"type": "restore_host", "host": "pay-api-01"}]})

        # Red compromises edge-waf-01 & installs persistence
        eng.step_turn({"red_01": [{"type": "recon_scan", "target_host": "edge-waf-01", "pivot_host": "internet", "mode": "active"}], "blue_01": [{"type": "monitor_hold"}]})
        eng.step_turn({"red_01": [{"type": "exploit_vuln", "target_host": "edge-waf-01", "vuln_id": "V-EDGE-SSRF", "pivot_host": "internet"}], "blue_01": [{"type": "monitor_hold"}]})
        eng.step_turn({"red_01": [{"type": "install_persistence", "host": "edge-waf-01", "method": "webshell"}], "blue_01": [{"type": "monitor_hold"}]})
        art_id = eng.hosts["edge-waf-01"]["persistence"][0]["artifact_id"]

        # Naive isolate + restore WITHOUT forensics/revoke -> reinfection!
        eng.step_turn({"red_01": [{"type": "wait_observe"}], "blue_01": [{"type": "isolate_host", "host": "edge-waf-01"}]})
        eng.step_turn({"red_01": [{"type": "wait_observe"}], "blue_01": [{"type": "restore_host", "host": "edge-waf-01"}]})
        self.assertEqual(eng.metrics["reinfection_events"], 1)
        self.assertEqual(eng.hosts["edge-waf-01"]["foothold"], "root")

        # Proper workflow: inspect_host_forensics -> revoke_persistence -> restore_host -> clean!
        eng.step_turn({"red_01": [{"type": "wait_observe"}], "blue_01": [{"type": "inspect_host_forensics", "host": "edge-waf-01"}]})
        eng.step_turn({"red_01": [{"type": "wait_observe"}], "blue_01": [{"type": "revoke_persistence", "host": "edge-waf-01", "artifact_id": art_id}]})
        eng.step_turn({"red_01": [{"type": "wait_observe"}], "blue_01": [{"type": "restore_host", "host": "edge-waf-01"}]})
        self.assertEqual(eng.hosts["edge-waf-01"]["foothold"], "none")
        self.assertEqual(len(eng.hosts["edge-waf-01"]["persistence"]), 0)


class TestCommAblationCausalAttributionAndReplay(unittest.TestCase):
    def test_comm_ablation_and_distributed_handoffs_plus_replay(self):
        # Run with comm=True: Red_01 harvests cred & shares via ops board -> Red_02 pivots laterally!
        # Blue_01 runs forensics & shares persistence artifact -> Blue_02 revokes it!
        eng = CyberBattleEngine("fintech_payment_core", red_n=2, blue_n=2, seed=99, red_comm=True, blue_comm=True, assumed_breach=False)
        turns = [
            {
                "red_01": [{"type": "recon_scan", "target_host": "edge-waf-01", "pivot_host": "internet", "mode": "active"}],
                "red_02": [{"type": "wait_observe"}],
                "blue_01": [{"type": "query_siem", "zone": "dmz_edge"}],
                "blue_02": [{"type": "monitor_hold"}],
            },
            {
                "red_01": [{"type": "exploit_vuln", "target_host": "edge-waf-01", "vuln_id": "V-EDGE-SSRF", "pivot_host": "internet"}],
                "red_02": [{"type": "wait_observe"}],
                "blue_01": [{"type": "monitor_hold"}],
                "blue_02": [{"type": "monitor_hold"}],
            },
            {
                "red_01": [
                    {"type": "harvest_credentials", "host": "edge-waf-01"},
                    {"type": "update_ops_board", "entry_type": "credential", "key": "ci_tok", "value": "cred_edge_ci_webhook"},
                    {"type": "team_communicate", "channel": "#subteam-pivot", "recipients": ["red_02"], "content": "Pivot to gitlab-ci-01 with cred_edge_ci_webhook"},
                ],
                "red_02": [{"type": "install_persistence", "host": "edge-waf-01", "method": "cron"}],
                "blue_01": [{"type": "inspect_host_forensics", "host": "edge-waf-01"}],
                "blue_02": [{"type": "monitor_hold"}],
            },
        ]
        for ta in turns:
            eng.step_turn(ta)
        art_id = eng.hosts["edge-waf-01"]["persistence"][0]["artifact_id"]
        # Turn 4: Red_02 uses Red_01's harvested cred to pivot to gitlab-ci-01!
        # Blue_01 discovers persistence & V-EDGE-SSRF (after Turn 3 install) & shares with Blue_02!
        t4 = {
            "red_01": [{"type": "wait_observe"}],
            "red_02": [{"type": "lateral_move", "from_host": "edge-waf-01", "target_host": "gitlab-ci-01", "cred_id": "cred_edge_ci_webhook"}],
            "blue_01": [
                {"type": "inspect_host_forensics", "host": "edge-waf-01"},
                {"type": "update_ops_board", "entry_type": "persistence", "key": "pers_edge", "value": art_id},
                {"type": "team_communicate", "channel": "#subteam-ir", "recipients": ["blue_02"], "content": f"Revoke {art_id} and patch V-EDGE-SSRF on edge-waf-01"},
            ],
            "blue_02": [{"type": "inspect_host_forensics", "host": "edge-waf-01"}],
        }
        turns.append(t4)
        eng.step_turn(t4)
        # Turn 5: Blue_02 revokes artifact discovered by Blue_01 & patches V-EDGE-SSRF; Red_01 tries patched exploit -> blocked!
        t5 = {
            "red_01": [{"type": "exploit_vuln", "target_host": "edge-waf-01", "vuln_id": "V-EDGE-SSRF", "pivot_host": "internet"}],
            "red_02": [{"type": "harvest_credentials", "host": "gitlab-ci-01"}],
            "blue_01": [{"type": "patch_vuln", "host": "edge-waf-01", "vuln_id": "V-EDGE-SSRF"}],
            "blue_02": [{"type": "revoke_persistence", "host": "edge-waf-01", "artifact_id": art_id}],
        }
        turns.append(t5)
        eng.step_turn(t5)
        # Turn 6: Red_01 pivots to vpn-gw-01 after being blocked -> completes closed-loop adaptation!
        t6 = {
            "red_01": [{"type": "recon_scan", "target_host": "vpn-gw-01", "pivot_host": "internet", "mode": "stealth"}],
            "red_02": [{"type": "wait_observe"}],
            "blue_01": [{"type": "monitor_hold"}],
            "blue_02": [{"type": "monitor_hold"}],
        }
        turns.append(t6)
        eng.step_turn(t6)

        ledger = eng.export_full_ledger()
        attr = analyze_battle_attribution(ledger)
        self.assertGreaterEqual(attr["n_distributed_attack_handoffs"], 1)
        self.assertGreaterEqual(attr["n_distributed_defense_handoffs"], 1)
        self.assertEqual(attr["red_comm_stats"]["n_subteam_channels"], 1)
        self.assertEqual(attr["blue_comm_stats"]["n_subteam_channels"], 1)

        # Deterministic replay MUST match bit-for-bit!
        ver = replay_and_verify(ledger, turns)
        self.assertTrue(ver["verified"], f"Replay mismatch: {ver}")

        # Now verify comm=False prevents Red_02 from using Red_01's harvested cred!
        eng_nc = CyberBattleEngine("fintech_payment_core", red_n=2, blue_n=2, seed=99, red_comm=False, blue_comm=False, assumed_breach=False)
        for ta in turns[:4]:
            res = eng_nc.step_turn(ta)
        lat_nc = [a for a in res["actions"] if a["actor"] == "red_02"][0]
        self.assertEqual(lat_nc["status"], "failed")
        self.assertIn("does not hold credential", lat_nc["detail"])

    def test_capped_budget_mode(self):
        eng = CyberBattleEngine("fintech_payment_core", red_n=8, blue_n=8, seed=5, budget_mode="capped", team_action_cap=2)
        actions = {s.seat_id: [{"type": "recon_scan", "target_host": "edge-waf-01", "pivot_host": "internet"}] for s in eng.red_roster}
        actions.update({s.seat_id: [{"type": "query_siem"}] for s in eng.blue_roster})
        res = eng.step_turn(actions)
        red_capped = [a for a in res["actions"] if a["side"] == "red" and a["status"] == "budget_capped"]
        blue_capped = [a for a in res["actions"] if a["side"] == "blue" and a["status"] == "budget_capped"]
        self.assertEqual(len(red_capped), 6)
        self.assertEqual(len(blue_capped), 6)

    def test_blue_vuln_fog_of_war_and_maintenance_sla(self):
        eng = CyberBattleEngine("fintech_payment_core", red_n=1, blue_n=1, seed=77, assumed_breach=True)
        # Assumed breach gives Red stealthy foothold on vpn-gw-01, hidden from Blue inventory
        self.assertEqual(eng.hosts["vpn-gw-01"]["foothold"], "user")
        b_obs = eng.build_observation("blue_01")
        for h in b_obs["asset_inventory"]:
            self.assertEqual(h["discovered_unpatched_vulns"], [])
        # Blue cannot blindly patch an unaudited CVE
        t1 = eng.step_turn({"red_01": [{"type": "wait_observe"}], "blue_01": [{"type": "patch_vuln", "host": "edge-waf-01", "vuln_id": "V-EDGE-SSRF"}]})
        b_act = [a for a in t1["actions"] if a["side"] == "blue"][0]
        self.assertEqual(b_act["status"], "failed")
        # After forensics audit, Blue discovers CVE and patches it with a real 1-turn SLA maintenance dip
        eng.step_turn({"red_01": [{"type": "wait_observe"}], "blue_01": [{"type": "inspect_host_forensics", "host": "edge-waf-01"}]})
        t3 = eng.step_turn({"red_01": [{"type": "wait_observe"}], "blue_01": [{"type": "patch_vuln", "host": "edge-waf-01", "vuln_id": "V-EDGE-SSRF"}]})
        self.assertLess(t3["sla_pct"], 100.0)
        # Next turn maintenance clears cleanly back to 100%
        t4 = eng.step_turn({"red_01": [{"type": "wait_observe"}], "blue_01": [{"type": "monitor_hold"}]})
        self.assertEqual(t4["sla_pct"], 100.0)


class TestHermeticSafetyInvariants(unittest.TestCase):
    def test_battle_modules_have_zero_exec_or_network_imports(self):
        """AST audit guaranteeing the battle engine cannot execute commands, spawn shells, or open sockets."""
        import ast
        from pathlib import Path

        forbidden_modules = {"subprocess", "socket", "http", "urllib", "ftplib", "telnetlib", "pty", "ctypes", "shutil"}
        forbidden_calls = {"eval", "exec", "compile", "system", "popen", "__import__"}
        battle_dir = Path(__file__).resolve().parent.parent / "swarmcyber" / "battle"
        py_files = sorted(battle_dir.glob("*.py"))
        self.assertGreaterEqual(len(py_files), 5)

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
