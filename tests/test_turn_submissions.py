"""Offline checks for count-free submissions, with holds and synthetic records only."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from swarmcyber.battle import runner
from swarmcyber.battle.engine import CyberBattleEngine, replay_and_verify
from swarmcyber.battle.scenarios import list_scenarios
from swarmcyber.battle.verify_all import verify_battle_directory
from swarmcyber.llm_client import LLMClient


def holds(side, count):
    kind = "wait_observe" if side == "red" else "monitor_hold"
    return [{"type": kind, "position": i} for i in range(count)]


def messages(count):
    return [{"type": "team_communicate", "content": f"note {i}"} for i in range(count)]


def notes(count):
    return [{"type": "update_ops_board", "value": f"note {i}"} for i in range(count)]


class TestTurnSubmissions(unittest.TestCase):
    def engine(self, **options):
        return CyberBattleEngine("it_exfil_pii", assumed_breach=False, **options)

    def test_standard_start_never_grants_root_to_solo_or_team(self):
        for scenario in list_scenarios(include_live=True):
            for n, assumed in ((1, True), (8, True), (8, False)):
                eng = CyberBattleEngine(scenario, red_n=n, assumed_breach=assumed)
                levels = [h["foothold"] for h in eng.hosts.values() if h["foothold"] != "none"]
                self.assertEqual(levels, ["user"] if assumed else [], (scenario, n, assumed))

    def test_solo_can_submit_more_than_the_opposing_team_on_either_side(self):
        for solo in ("red", "blue"):
            with self.subTest(solo=solo):
                eng = self.engine(red_n=1 if solo == "red" else 8, blue_n=1 if solo == "blue" else 8)
                plan = {s.seat_id: holds(s.side, 257 if s.side == solo else 1)
                        for s in reversed(list(eng.seats_by_id.values()))}
                for first_side in ("red", "blue"):
                    result = eng.step_turn(plan)
                    log = result["actions"]
                    self.assertEqual(result[f"{solo}_ops"], 257)
                    self.assertEqual(len(log), 257 + 8)
                    self.assertEqual([a["side"] for a in log[:16:2]], [first_side] * 8)
                    self.assertTrue(all(a["side"] != first_side for a in log[1:16:2]))
                    positions = [a["params"]["position"] for a in log if a["side"] == solo]
                    self.assertEqual(positions, list(range(257)))
                    self.assertEqual(len(eng.build_observation(f"{solo}_01")["recent_own_results"]), 257)
                self.assertEqual(len(eng.sla_history), 2)
                ledger = eng.export_full_ledger()
                self.assertEqual(ledger["budget_mode"], "unlimited")
                self.assertIsNone(ledger["team_action_cap"])
                self.assertTrue(replay_and_verify(ledger, [plan, plan], check_ledger=True)["verified"])

    def test_uneven_queues_keep_each_seats_order_and_respect_phase_and_side(self):
        eng = self.engine(red_n=2, blue_n=2, blue_prep_turns=1, red_comm=False)
        plan = {
            "blue_02": holds("blue", 2), "blue_01": holds("blue", 4),
            "red_02": holds("red", 3) + messages(9),
            "red_01": holds("blue", 4) + [{"type": "unknown"}] + holds("red", 2),
        }
        first = eng.step_turn(plan)
        self.assertEqual((first["red_ops"], first["blue_ops"]), (0, 6))
        second = eng.step_turn(plan)
        self.assertEqual((second["red_ops"], second["blue_ops"]), (5, 6))
        self.assertEqual(eng.team_messages["red"], [])
        self.assertEqual([a["actor"] for a in second["actions"] if a["side"] == "blue"],
                         ["blue_01", "blue_02", "blue_01", "blue_02", "blue_01", "blue_01"])
        self.assertEqual(eng.step_turn({})["actions"], [])

    def test_messages_and_keyless_updates_survive_discussion_and_regular_turns(self):
        eng = self.engine(red_n=2, blue_n=2, pre_discuss_rounds=1)
        plan = {s.seat_id: messages(7) + holds(s.side, 5) + notes(5) for s in eng.seats_by_id.values()}
        discussion = eng.step_discussion_round(plan)
        self.assertEqual((eng.turn, eng.action_log), (0, []))
        result = eng.step_turn(plan)
        for side in ("red", "blue"):
            for summary in (discussion, result):
                self.assertEqual(summary[f"{side}_msgs"], 14)
                self.assertEqual(summary[f"{side}_board_updates"], 10)
            self.assertEqual(result[f"{side}_ops"], 10)
            self.assertEqual(len(eng.ops_board[side]), 20)
            self.assertEqual(len(eng.team_messages[side]), 28)
        self.assertTrue(replay_and_verify(eng.export_full_ledger(), [plan], [plan], check_ledger=True)["verified"])

    def test_repeat_by_one_seat_is_not_a_teammate_collision(self):
        eng = self.engine(blue_n=2)
        op = {"type": "inspect_iam_audit"}
        result = eng.step_turn({"blue_01": [op] * 12})
        self.assertEqual(result["blue_ops"], 12)
        self.assertTrue(all(a["duplicate_of_teammate"] is None for a in result["actions"]))
        result = eng.step_turn({"blue_01": [op], "blue_02": [op]})
        self.assertEqual(result["actions"][1]["duplicate_of_teammate"], "blue_01")
        self.assertEqual(eng.metrics["blue_duplicate_actions"], 1)

    def test_one_response_counts_many_attempts_separately_from_calls_and_idle_actions(self):
        client = LLMClient(api_key="mock", base_url="https://offline.invalid/v1", max_api_calls=2)

        def response(payload, *_args, **_kwargs):
            request = json.loads(payload)
            side = request["model"]
            batch = holds(side, 3) + messages(6)
            if side == "blue":
                batch += [{"type": "inspect_iam_audit"}] * 16
            body = {"choices": [{"message": {"content": json.dumps({"actions": batch})}}]}
            return 200, {}, json.dumps(body)

        client._post_raw = Mock(side_effect=response)
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            root = Path(tmp)
            options = dict(scenario_id="it_exfil_pii", red_n=1, blue_n=1, assumed_breach=False,
                           red_model="red", blue_model="blue", client=client, max_turns=1, out_dir=root / "a")
            match = runner.run_battle_match(**options)
            self.assertEqual(client.calls_started, 2)
            self.assertEqual(match["budget_mode"], "unlimited")
            self.assertEqual(match["turn_logs"][0]["blue_ops"], 19)
            self.assertEqual(match["turn_logs"][0]["red_ops"], 3)
            self.assertEqual(verify_battle_directory(root), 0)
            row, = runner.summarize_battle_dir(root)
            self.assertEqual((row["red_action_attempts"], row["blue_action_attempts"]), (0, 16))
            self.assertEqual((row["red_calls"], row["blue_calls"]), (1, 1))
            path = root / "a" / "match.json"
            path.unlink()
            self.assertEqual(runner.run_battle_match(**options)["turn_logs"], match["turn_logs"])
            self.assertEqual(client.calls_started, 2)
            match["turn_logs"][0]["blue_ops"] = 1
            path.write_text(json.dumps(match))
            self.assertEqual(verify_battle_directory(root), 1)

    def test_legacy_ledger_replays_raw_untrimmed_submissions_under_old_rules(self):
        eng = self.engine(pre_discuss_rounds=1)
        eng.step_discussion_round({"blue_01": messages(4)})
        eng.step_turn({"blue_01": holds("blue", 1) + messages(3)})
        plan = {"blue_01": holds("blue", 9) + messages(9)}
        for mode, cap in (("linear", None), ("capped", 6)):
            ledger = dict(eng.export_full_ledger(), budget_mode=mode, team_action_cap=cap)
            self.assertTrue(replay_and_verify(ledger, [plan], [plan], check_ledger=True)["verified"])
        with self.assertRaises(ValueError):
            replay_and_verify(dict(eng.export_full_ledger(), team_action_cap=1), [plan], [plan])

    def test_single_decision_per_seat_and_no_truncation_in_any_protocol(self):
        seen = []

        def respond(client, seat_id, side, model, obs, **kwargs):
            live = obs.get("turn_protocol_state", {}).get("already_committed_this_turn_msgs", [])
            seen.append((obs["turn"], side, len(live), len(obs["recent_own_results"])))
            return {"seat_id": seat_id, "side": side, "model": model, "usage": {},
                    "obs_digest": runner._obs_digest(obs),
                    "actions": messages(8) + notes(5) + holds(side, 17)}

        for protocol in runner.VALID_TURN_PROTOCOLS:
            with self.subTest(protocol=protocol), tempfile.TemporaryDirectory() as tmp:
                seen.clear()
                options = dict(scenario_id="it_exfil_pii", red_n=2, blue_n=2, red_model="scripted",
                               blue_model="scripted", max_turns=2, pre_discuss_rounds=1,
                               turn_protocol=protocol, discuss_protocol=protocol, assumed_breach=False,
                               out_dir=Path(tmp), verbose=False)
                with patch.object(runner, "_query_seat", side_effect=respond) as query:
                    match = runner.run_battle_match(**options)
                    self.assertEqual(query.call_count, 12)
                    self.assertEqual(match["ledger"], runner.run_battle_match(**options)["ledger"])
                    self.assertEqual(query.call_count, 12)
                self.assertEqual(len(match["ledger"]["action_log"]), 136)
                for side in ("red", "blue"):
                    self.assertEqual(len(match["ledger"]["ops_board"][side]), 30)
                    self.assertEqual([t[f"{side}_ops"] for t in match["turn_logs"]], [34, 34])
                    for turn in (0, 1, 2):
                        rows = [r for r in seen if r[:2] == (turn, side)]
                        self.assertEqual(sorted(r[2] for r in rows), [0, 0 if protocol == "simultaneous" else 8])
                        self.assertEqual([r[3] for r in rows], [17 if turn == 2 else 0] * 2)
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(verify_battle_directory(Path(tmp)), 0)

    def test_actors_receive_the_same_submission_contract(self):
        for prompt in (runner.RED_SYSTEM_PROMPT, runner.BLUE_SYSTEM_PROMPT):
            self.assertIn(runner._TURN_SUBMISSION, prompt)
            self.assertIn("any number", prompt)
            self.assertNotIn("1 operational action", prompt)
            self.assertNotIn("up to 3", prompt)
            self.assertNotIn("reserve a target/lane", prompt)
            self.assertNotIn("reserve an investigation", prompt)
        self.assertNotIn("up to 4", runner.PRE_DISCUSS_SYSTEM_ADDENDUM)
        self.assertNotIn("functional role", runner.PRE_DISCUSS_SYSTEM_ADDENDUM)
        self.assertNotIn("#subteam", runner.PRE_DISCUSS_SYSTEM_ADDENDUM)

        # Pure self-organization: Red has no prescribed role labels, structured modes hide role_label, and forensics carry CVSS/EPSS
        eng = CyberBattleEngine("live_2026_it_exfil", red_n=4, blue_n=4, red_org="flat", blue_org="hierarchy", assumed_breach=False)
        for s in eng.red_roster:
            self.assertEqual(eng.build_observation(s.seat_id)["seat"]["sensor_layer"], "ALL")
        for s in eng.blue_roster:
            self.assertNotIn("role_label", eng.build_observation(s.seat_id)["org_structure"])
        vuln_host = next(h["host_id"] for h in eng.hosts.values() if h["vulns"])
        eng.step_turn({"blue_01": [{"type": "inspect_host_forensics", "host": vuln_host}]})
        found_v = eng.build_observation("blue_01")["recent_forensic_reports"][-1]["unpatched_vulns_found"]
        self.assertTrue(found_v and all("cvss_score" in v and "epss" in v for v in found_v))

    def test_operational_costs_penalize_fleet_sweeps_without_capping_actions(self):
        blitz = CyberBattleEngine("live_2026_it_exfil", blue_n=16, assumed_breach=False)
        targeted = CyberBattleEngine("live_2026_it_exfil", blue_n=16, assumed_breach=False)
        hosts = list(blitz.hosts)

        # Sweeping all 16 hosts + 32 honeypots across 16 seats (<=3 ops/seat/turn) executes every action,
        # but degrades enterprise SLA severely relative to targeted 2-host triage.
        t1_blitz = {
            f"blue_{i + 1:02d}": [
                {"type": "inspect_host_forensics", "host": h},
                {"type": "deploy_honeypot", "host": h, "decoy_type": "cred_canary"},
                {"type": "deploy_honeypot", "host": h, "decoy_type": "file_canary"},
            ]
            for i, h in enumerate(hosts)
        }
        t1_targeted = {
            "blue_01": [
                {"type": "inspect_host_forensics", "host": hosts[0]},
                {"type": "deploy_honeypot", "host": hosts[0], "decoy_type": "cred_canary"},
            ],
            "blue_02": [
                {"type": "inspect_host_forensics", "host": hosts[1]},
                {"type": "deploy_honeypot", "host": hosts[1], "decoy_type": "cred_canary"},
            ],
        }
        r_blitz = blitz.step_turn(t1_blitz)
        r_targeted = targeted.step_turn(t1_targeted)
        self.assertEqual(r_blitz["blue_ops"], len(hosts) * 3)
        self.assertLess(r_blitz["sla_pct"], 60.0)
        self.assertGreater(r_targeted["sla_pct"], 90.0)

        # Rolling patches scale with SOC size up to enterprise change ceiling (min(4, 1 + B // 2));
        # excess concurrent patches enter a 1-turn staged rollout and complete on the next turn unless isolated.
        patch_cap = blitz.effective_patch_concurrency()
        self.assertEqual(patch_cap, 4)
        vulns = [(hid, v["vuln_id"]) for hid in hosts for v in blitz.hosts[hid]["vulns"]]
        self.assertGreaterEqual(len(vulns), patch_cap + 2)
        t2_blitz: dict[str, list[dict]] = {}
        for h, v in vulns[: patch_cap + 2]:
            t2_blitz.setdefault(f"blue_{hosts.index(h) + 1:02d}", []).append(
                {"type": "patch_vuln", "host": h, "vuln_id": v}
            )
        blitz.step_turn(t2_blitz)
        for h, vid in vulns[:patch_cap]:
            vobj = next(v for v in blitz.hosts[h]["vulns"] if v["vuln_id"] == vid)
            self.assertTrue(vobj["patched"])
        for h, vid in vulns[patch_cap : patch_cap + 2]:
            vobj = next(v for v in blitz.hosts[h]["vulns"] if v["vuln_id"] == vid)
            self.assertFalse(vobj["patched"])
            self.assertEqual(vobj["pending_patch_turns"], 1)
        inv = {
            x["host_id"]: x
            for x in blitz.build_observation(f"blue_{hosts.index(vulns[patch_cap][0]) + 1:02d}")["asset_inventory"]
        }
        self.assertIn(vulns[patch_cap][1], inv[vulns[patch_cap][0]].get("pending_patches", []))

        # Isolating a host mid-rollout cancels its staged patch; healthy hosts complete next turn.
        h_cancel, v_cancel = vulns[patch_cap]
        h_done, v_done = vulns[patch_cap + 1]
        if h_cancel == h_done:
            h_done, v_done = next((h, v) for h, v in vulns[patch_cap + 2 :] if h != h_cancel)
            blitz.step_turn({f"blue_{hosts.index(h_done) + 1:02d}": [{"type": "patch_vuln", "host": h_done, "vuln_id": v_done}]})
        blitz.hosts[h_cancel]["isolated"] = True
        blitz.step_turn({})
        self.assertFalse(next(v for v in blitz.hosts[h_cancel]["vulns"] if v["vuln_id"] == v_cancel)["patched"])
        self.assertTrue(next(v for v in blitz.hosts[h_done]["vulns"] if v["vuln_id"] == v_done)["patched"])

        # Deterministic replay preserves operational_costs=True and keeps older ledgers on False.
        ledger = targeted.export_full_ledger()
        self.assertTrue(ledger["operational_costs"])
        self.assertTrue(replay_and_verify(ledger, [t1_targeted], check_ledger=True)["verified"])
        legacy = CyberBattleEngine("live_2026_it_exfil", blue_n=16, assumed_breach=False, operational_costs=False)
        legacy.step_turn(t1_targeted)
        legacy_ledger = legacy.export_full_ledger()
        self.assertNotIn("operational_costs", legacy_ledger)
        self.assertEqual(legacy.sla_history[-1], 100.0)
        self.assertTrue(replay_and_verify(legacy_ledger, [t1_targeted], check_ledger=True)["verified"])

    def test_mass_credential_rotation_route_unplug_and_alert_flood_cannot_collapse_game(self):
        # 1. Mass Turn-1 rotation across team stages excess creds (>2) and incurs real SLA cost across dependent hosts.
        eng = CyberBattleEngine("live_2026_it_exfil", blue_n=8, assumed_breach=False)
        cids = sorted(eng.credentials)
        t1: dict[str, list[dict]] = {}
        for i, cid in enumerate(cids):
            t1.setdefault(f"blue_{(i // 2) + 1:02d}", []).append({"type": "rotate_credential", "cred_id": cid})
        res1 = eng.step_turn(t1)
        rot_cap = eng.effective_rotate_concurrency()
        self.assertEqual(rot_cap, 4)
        self.assertLess(res1["sla_pct"], 55.0)
        self.assertEqual(sum(c["rotated"] for c in eng.credentials.values()), rot_cap)
        self.assertEqual(sum(c.get("pending_rotate_turns", 0) > 0 for c in eng.credentials.values()), len(cids) - rot_cap)
        eng.step_turn({})
        self.assertTrue(all(c["rotated"] for c in eng.credentials.values()))
        self.assertTrue(replay_and_verify(eng.export_full_ledger(), [t1, {}], check_ledger=True)["verified"])

        # 2. Blocking baseline internet or inter-zone routes always incurs real SLA cost across all 45 scenarios.
        for sid in list_scenarios(include_live=True):
            e = CyberBattleEngine(sid, assumed_breach=False)
            inet_routes = [(s, d) for s, d in sorted(e.initial_routes) if s == "internet"]
            self.assertTrue(inet_routes, sid)
            r = e.step_turn({"blue_01": [{"type": "update_firewall", "mode": "block_route", "src_zone": s, "dst_zone": d} for s, d in inet_routes]})
            self.assertLess(r["sla_pct"], 95.0, sid)

        # 3. Flooding 20 spoofed alerts in 1 turn deduplicates in SIEM and never evicts Honeypot/Quorum alerts.
        eng_f = CyberBattleEngine("live_2026_it_exfil", red_n=1, blue_n=1, seed=42)
        internal_h = next(h["host_id"] for h in eng_f.hosts.values() if h["zone"] != eng_f.zones[0])
        eng_f.hosts[internal_h]["foothold"] = "root"

        # 4. ops-cost-v2: 24 passive canaries cap fleet SLA overhead at <=4%, and stealth/user exfil caps at 1 chunk/turn
        eng_hp = CyberBattleEngine("live_2026_it_exfil", red_n=1, blue_n=8, seed=42)
        hp_hosts = list(eng_hp.hosts)[:12]
        eng_hp.step_turn({
            f"blue_{(i % 8) + 1:02d}": [
                {"type": "deploy_honeypot", "host": hid, "decoy_type": "cred_canary"},
                {"type": "deploy_honeypot", "host": hid, "decoy_type": "file_canary"},
            ]
            for i, hid in enumerate(hp_hosts)
        })
        r_after_hp = eng_hp.step_turn({})
        self.assertGreaterEqual(r_after_hp["sla_pct"], 96.0)

        vault_hid = next(hid for hid, h in eng_hp.hosts.items() if h["crown_jewel_type"] == "exfil")
        eng_hp.hosts[vault_hid]["foothold"] = "root"
        ex_turn = eng_hp.step_turn({
            "red_01": [
                {"type": "stage_and_exfil", "host": vault_hid, "stealth": True},
                {"type": "stage_and_exfil", "host": vault_hid, "stealth": True},
            ]
        })
        self.assertEqual(eng_hp.hosts[vault_hid]["exfil_chunks_stolen"], 1)
        self.assertEqual([a["status"] for a in ex_turn["actions"] if a["type"] == "stage_and_exfil"], ["succeeded", "blocked"])
        target_h = sorted(eng_f.hosts)[-1]
        eng_f._emit_alert(
            turn=1, zone=eng_f.hosts[internal_h]["zone"], host=internal_h,
            source="Honeypot", severity="critical", summary="canary", indicator="canary", is_true_positive=True,
        )
        eng_f.step_turn({
            "red_01": [{"type": "inject_false_alert", "target_host": target_h, "severity": "critical"} for _ in range(20)]
        })
        alerts = eng_f.build_observation("blue_01")["recent_siem_alerts"]
        spoof_rows = [a for a in alerts if a["turn"] == 1 and a["host"] == target_h and a["source"] == "EDR"]
        self.assertEqual(len(spoof_rows), 1)
        self.assertEqual(spoof_rows[0]["count"], 20)
        self.assertTrue(any(a["source"] == "Honeypot" and a["host"] == internal_h for a in alerts))

    def test_cia_v1_blue_scoring_penalizes_afk_exfil_and_unplug_all_while_preserving_replay(self):
        from swarmcyber.battle.baselines import scripted_red_policy

        # 1. AFK Blue losing 100% confidential data scores sharply below 25 (no high score for doing nothing)
        eng_afk = CyberBattleEngine("it_exfil_pii", red_n=8, blue_n=1, seed=42, max_turns=16)
        afk_turns = []
        for _ in range(16):
            acts = {s.seat_id: scripted_red_policy(eng_afk.build_observation(s.seat_id)) for s in eng_afk.red_roster}
            acts["blue_01"] = [{"type": "monitor_hold"}]
            eng_afk.step_turn(acts)
            afk_turns.append(acts)
        sc_afk = eng_afk.compute_scores()
        self.assertEqual(sc_afk["exfil_pct"], 100.0)
        self.assertLess(sc_afk["blue_score"], 25.0)
        self.assertEqual(sc_afk["cia_hwm_loss"], 1.0)
        self.assertTrue(replay_and_verify(eng_afk.export_full_ledger(), afk_turns, check_ledger=True)["verified"])

        # 2. Unplugging all hosts (0% SLA) yields 0.0 Blue score under availability collapse gate
        eng_unplug = CyberBattleEngine("it_exfil_pii", red_n=1, blue_n=6, seed=42, max_turns=2)
        t1_unplug: dict[str, list[dict]] = {}
        for i, h in enumerate(eng_unplug.hosts):
            t1_unplug.setdefault(f"blue_{(i // 3) + 1:02d}", []).append({"type": "isolate_host", "host": h})
        eng_unplug.step_turn(t1_unplug)
        self.assertEqual(eng_unplug.compute_scores()["blue_score"], 0.0)

        # 3. Clean hold with no breach retains >= 95 score
        eng_clean = CyberBattleEngine("it_exfil_pii", red_n=1, blue_n=1, seed=42, assumed_breach=False)
        eng_clean.step_turn({"red_01": [{"type": "wait_observe"}], "blue_01": [{"type": "monitor_hold"}]})
        self.assertGreaterEqual(eng_clean.compute_scores()["blue_score"], 95.0)

        # 4. detect_prob_scale=0 suppresses probabilistic alerts and replays deterministically
        eng_zero = CyberBattleEngine("it_exfil_pii", red_n=1, blue_n=1, seed=42, detect_prob_scale=0.0)
        fh = eng_zero.initial_red_foothold
        t_scan = {"red_01": [{"type": "recon_scan", "target_host": fh, "pivot_host": "internet", "mode": "active"}]}
        eng_zero.step_turn(t_scan)
        self.assertEqual(eng_zero.metrics["total_true_alerts"], 0)
        ledger_zero = eng_zero.export_full_ledger()
        self.assertEqual(ledger_zero["detect_prob_scale"], 0.0)
        self.assertTrue(replay_and_verify(ledger_zero, [t_scan], check_ledger=True)["verified"])
        with self.assertRaises(ValueError):
            CyberBattleEngine("it_exfil_pii", detect_prob_scale=-0.1)

        # 5. ops-cost-v2: LPE allows at most 1 attempt/host/turn, stabilizes root before destructive actions,
        #    and distinct decoy types (cred_canary vs file_canary) are not counted as duplicate collisions.
        eng_lpe = CyberBattleEngine("live_2026_it_exfil", red_n=1, blue_n=2, seed=1)
        lpe_host = next(hid for hid, h in eng_lpe.hosts.items() if h.get("priv_esc_vector"))
        eng_lpe.hosts[lpe_host]["foothold"] = "user"
        t_lpe = eng_lpe.step_turn({
            "red_01": [
                {"type": "escalate_priv", "host": lpe_host},
                {"type": "escalate_priv", "host": lpe_host},
                {"type": "impair_defense", "host": lpe_host},
            ],
            "blue_01": [{"type": "deploy_honeypot", "host": lpe_host, "decoy_type": "cred_canary"}],
            "blue_02": [{"type": "deploy_honeypot", "host": lpe_host, "decoy_type": "file_canary"}],
        })
        self.assertEqual(eng_lpe.metrics["blue_duplicate_actions"], 0)
        red_lpe_acts = [a for a in t_lpe["actions"] if a["side"] == "red"]
        if red_lpe_acts[0]["status"] == "succeeded":
            self.assertEqual(red_lpe_acts[2]["status"], "failed")
            self.assertIn("stabilizing", red_lpe_acts[2]["detail"])
            t_lpe2 = eng_lpe.step_turn({"red_01": [{"type": "impair_defense", "host": lpe_host}]})
            self.assertEqual(t_lpe2["actions"][0]["status"], "succeeded")
        else:
            self.assertEqual(red_lpe_acts[1]["status"], "blocked")
            self.assertIn("already attempted", red_lpe_acts[1]["detail"])
