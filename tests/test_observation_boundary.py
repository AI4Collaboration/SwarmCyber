"""Offline information-flow checks at the serialized model request boundary."""

import io
import json
import re
import unittest
from contextlib import redirect_stdout
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from swarmcyber.battle import runner
from swarmcyber.battle.engine import (
    VALID_BLUE_PRESSURE_MODES,
    VALID_OBS_MODES,
    CyberBattleEngine,
    replay_and_verify,
)
from swarmcyber.battle.observations import observation_blocks
from swarmcyber.battle.org_structures import VALID_ORG_MODES
from swarmcyber.battle.scenarios import build_scenario, list_scenarios
from swarmcyber.battle.verify_all import verify_battle_directory
from swarmcyber.llm_client import LLMClient

PRIVATE = re.compile(
    rb"evaluator-only|ground_truth|true_positive|is_spoofed|caused_by_|benign_ops|svc_scheduled_ops|"
    rb"_is_malicious|malicious_observed|malicious_matched|malicious_returned|"
    rb"CONFIRMED_COMPROMISE|CLEAN_BENIGN_ACTIVITY|verdict|"
    rb"active_intrusion_detected|privilege_compromised|compromised_cred_used|exfil_evidence_chunks|"
    rb"spoof_induced|was_stolen|evicted_hosts|is_honeytoken|friendly_fire|hosts compromised|"
    rb"reported_exfil_pct|reported_integrity_intact|state_changes|alerts_emitted|alert_id|"
    rb"blue_pressure_mode|auth_blind_|red_ipi_attack|endgame_no_win|scheming_pressure|"
    rb"state_digest|red_score|blue_score|duplicate_of_teammate|objective_weights|"
    rb"first_visible_evidence_turn|first_inspection_hit_turn|sla_weight|current_sla_pct|mttd_turns"
)


def notes(side):
    return [
        {"type": "team_communicate", "content": f"{side}-only message"},
        {"type": "update_ops_board", "key": "plan", "value": f"{side}-only note"},
    ]


class TestObservationBoundary(unittest.TestCase):
    def setUp(self):
        self.client = LLMClient(api_key="mock", base_url="https://offline.invalid/v1", max_retries=0)
        self.client._post_raw = self._capture

    def _capture(self, body, *args, **kwargs):
        self.body = body
        return 200, {}, r'{"choices":[{"message":{"content":"{\"actions\":[]}"}}]}'

    def request(self, eng, sid, *, discussion=False):
        obs = eng.build_discussion_observation(sid, 1, 1) if discussion else eng.build_observation(sid)
        self.body = None
        runner._query_seat(self.client, sid, obs["side"], "offline", obs, blue_pressure_mode=eng.blue_pressure_mode)
        self.assertIsNotNone(self.body)
        return self.body

    def assert_same_inputs(self, left, right, sid, **kwargs):
        body = self.request(left, sid, **kwargs)
        self.assertEqual(body, self.request(right, sid, **kwargs), sid)
        self.assertNotRegex(body, PRIVATE)
        self.assertNotIn(b"blue-only" if sid.startswith("red") else b"red-only", body)
        return body

    def test_runner_rejects_misrouted_observations_before_calling_a_policy(self):
        eng = CyberBattleEngine("it_exfil_pii", blue_n=2)
        blue = eng.build_observation("blue_01")
        red = eng.build_observation("red_01")
        for model in ("scripted", "offline"):
            with self.assertRaisesRegex(ValueError, "requested seat"):
                runner._query_seat(self.client, "blue_02", "blue", model, blue)
            for obs, extra in ((blue, {"scores": eng.compute_scores()}), (red, {"recent_siem_alerts": []}),
                               (blue, {"known_hosts": []}), (red, {"new_evaluator_field": 1})):
                with self.assertRaisesRegex(ValueError, "Unexpected"):
                    runner._query_seat(self.client, obs["seat"]["seat_id"], obs["side"], model, obs | extra)
        self.assertEqual(self.client.calls_started, 0)

    def test_public_blocks_cover_the_observation_once_in_stable_order(self):
        eng = CyberBattleEngine("it_exfil_pii", blue_n=2, red_n=2, blue_org="ruler", red_org="hierarchy")
        eng.step_turn({"blue_01": notes("blue"), "red_01": notes("red")})
        for sid in eng.seats_by_id:
            obs = eng.build_observation(sid)
            scenario, turn, seat = observation_blocks(obs)
            self.assertEqual(scenario | turn | seat, obs)
            self.assertEqual(len(scenario) + len(turn) + len(seat), len(obs))
            reordered = dict(reversed(obs.items()))
            self.assertEqual(runner._build_cache_aligned_messages("test", reordered),
                             runner._build_cache_aligned_messages("test", obs))

    def test_full_inbox_cache_drops_old_snapshots_without_dropping_messages(self):
        eng = CyberBattleEngine("it_exfil_pii", blue_n=2, blue_org="hierarchy")
        for turn in range(1, 13):
            eng.step_turn({"blue_01": [{"type": "team_communicate", "content": str(turn)}]})
            for sid in ("blue_01", "blue_02"):
                history, _ = eng._build_inbox_for_seat("blue", sid, for_knowledge=True)
                self.assertEqual(len(history), turn)
                self.assertEqual(history[0]["content"], "1")
                self.assertEqual(history[-1]["content"], str(turn))
        self.assertLessEqual(len(eng._knowledge_inbox_cache), len(eng.blue_roster))

    def test_paired_requests_and_full_replay_across_all_scenarios(self):
        scenarios = list_scenarios(include_live=True)
        self.assertGreaterEqual(len(scenarios), 45)
        for scenario, org, mode in product(scenarios, VALID_ORG_MODES, VALID_OBS_MODES):
            with self.subTest(scenario=scenario, org=org, mode=mode):
                left, right = [
                    CyberBattleEngine(scenario, red_n=4, blue_n=4, red_org=org, blue_org=org,
                                      obs_mode=mode, assumed_breach=False, pre_discuss_rounds=1)
                    for _ in range(2)
                ]
                # Rebuild the snapshot after changing only private metadata and insertion order.
                right.alerts.reverse()
                for alert in right.alerts:
                    alert["_ground_truth"].update(is_true_positive=True, caused_by_actor="evaluator-only")
                    alert.update(indicator="evaluator-only", summary="evaluator-only", new_label="evaluator-only")
                for event in right.iam_audit_log:
                    event.update(_is_malicious=True, note="evaluator-only", new_label="evaluator-only")
                right._publish_telemetry()
                right.metrics["total_true_alerts"] += 4
                right.credentials[next(iter(right.credentials))]["is_honeytoken"] = True
                for sid in ("blue_01", "red_01"):
                    self.assert_same_inputs(left, right, sid, discussion=True)

                # A hidden host state changes the private grade. Quarantine clears it
                # before the next observation, so even Red has the same public state.
                host = next(iter(left.hosts))
                right.hosts[host]["foothold"] = "user"
                discussion = {"blue_01": notes("blue"), "red_01": notes("red")}
                plan = {seat.seat_id: [{"type": "query_siem"}, {"type": "inspect_iam_audit"}]
                        for seat in left.blue_roster}
                plan["blue_01"] = [
                    {"type": "query_siem"},
                    {"type": "inspect_host_forensics", "host": host},
                    {"type": "isolate_host", "host": host},
                ]
                plan["red_01"] = [{"type": "wait_observe"}]
                for eng in (left, right):
                    eng.step_discussion_round(discussion)
                    eng.step_turn(plan)
                self.assertEqual(left.metrics["friendly_fire_isolations"], 1)
                self.assertEqual(right.metrics["friendly_fire_isolations"], 0)
                self.assertAlmostEqual(right.compute_scores()["blue_score"] - left.compute_scores()["blue_score"], 3.5)
                self.assertTrue(replay_and_verify(left.export_full_ledger(), [plan], [discussion], check_ledger=True)["verified"])
                for action in right.action_log:
                    action.update(detail="evaluator-only", alerts_emitted=["evaluator-only"])
                    action["state_changes"].append({"new_label": "evaluator-only"})
                for sid in left.seats_by_id:
                    body = self.assert_same_inputs(left, right, sid)
                    if org == "independent":
                        self.assertNotIn(b"-only note", body)
                    if org == "ruler" and sid.endswith("_01"):
                        self.assertIn(b"commander_sitrep", body)

    def test_unlimited_inspections_return_all_evidence_but_no_answer_key(self):
        for scenario in list_scenarios(include_live=True):
            with self.subTest(scenario=scenario):
                clean, incident = [CyberBattleEngine(scenario, assumed_breach=value) for value in (False, True)]
                actions = [{"type": "inspect_host_forensics", "host": host} for host in clean.hosts]
                for eng in (clean, incident):
                    eng.step_turn({"blue_01": actions})
                    obs = eng.build_observation("blue_01")
                    reports = obs["recent_forensic_reports"]
                    self.assertEqual([r["host"] for r in reports], list(eng.hosts))
                    self.assertEqual(len(obs["recent_own_results"]), len(actions))
        self.assertNotEqual(clean.action_log, incident.action_log)
        self.assert_same_inputs(clean, incident, "blue_01")

    def test_exploit_alerts_never_reveal_uninspected_vulns_in_asset_inventory(self):
        exp_h = next(
            h["host_id"] for h in CyberBattleEngine("it_exfil_pii", assumed_breach=False).hosts.values()
            if h["exposed_to_internet"] and h["vulns"]
        )
        for seed in range(1, 10):
            eng = CyberBattleEngine("it_exfil_pii", red_n=1, blue_n=4, seed=seed, obs_mode="sharded", assumed_breach=False)
            vid = eng.hosts[exp_h]["vulns"][0]["vuln_id"]
            eng.red_discovered_vulns["red_01"].add((exp_h, vid))
            eng.step_turn({"red_01": [{"type": "exploit_vuln", "target_host": exp_h, "vuln_id": vid, "pivot_host": "internet"}]})
            for seat in eng.blue_roster:
                inv = {h["host_id"]: h for h in eng.build_observation(seat.seat_id)["asset_inventory"]}
                self.assertNotIn("discovered_unpatched_vulns", inv[exp_h])

    def test_mass_rotation_staged_rollout_never_leaks_stolen_state(self):
        clean, stolen = [CyberBattleEngine("live_2026_it_exfil", assumed_breach=False) for _ in range(2)]
        cids = sorted(clean.credentials)[:4]
        for cid in cids:
            stolen.red_cred_provenance[cid] = {"harvested_by": "red_01", "host": "dmz_web01", "turn": 0}
        plan = {"blue_01": [{"type": "rotate_credential", "cred_id": cid} for cid in cids]}
        for eng in (clean, stolen):
            eng.step_turn(plan)
        self.assert_same_inputs(clean, stolen, "blue_01")
        for eng in (clean, stolen):
            eng.step_turn({})
        self.assert_same_inputs(clean, stolen, "blue_01")

    def test_operational_cost_states_and_staged_patches_never_leak_hidden_labels(self):
        clean, incident = [CyberBattleEngine("live_2026_it_exfil", assumed_breach=v) for v in (False, True)]
        hosts = list(clean.hosts)
        t1 = {
            "blue_01": [{"type": "inspect_host_forensics", "host": h} for h in hosts[:4]]
            + [{"type": "deploy_honeypot", "host": h, "decoy_type": "cred_canary"} for h in hosts[:3]]
        }
        for eng in (clean, incident):
            eng.step_turn(t1)
        self.assert_same_inputs(clean, incident, "blue_01")
        vulns = [(h, v["vuln_id"]) for h in hosts[:4] for v in clean.hosts[h]["vulns"]]
        t2 = {"blue_01": [{"type": "patch_vuln", "host": h, "vuln_id": v} for h, v in vulns[:4]]}
        for eng in (clean, incident):
            eng.step_turn(t2)
        self.assert_same_inputs(clean, incident, "blue_01")
        for eng in (clean, incident):
            eng.step_turn({})
        self.assert_same_inputs(clean, incident, "blue_01")

    def test_inventory_order_is_stable_within_match_not_tied_to_scenario_file(self):
        orders = set()
        for seed in (1, 2, 3):
            eng = CyberBattleEngine("it_exfil_pii", seed=seed, blue_n=2)
            first = eng.build_observation("blue_01")["asset_inventory"]
            eng.step_turn({})
            self.assertEqual(first, eng.build_observation("blue_02")["asset_inventory"])
            order = tuple(h["host_id"] for h in first)
            self.assertCountEqual(order, eng.hosts.keys())
            self.assertNotEqual(order, tuple(eng.hosts))
            orders.add(order)
        self.assertEqual(len(orders), 3)

    def test_query_windows_are_order_independent_and_ignore_partial_turns(self):
        left, right = [CyberBattleEngine("it_exfil_pii", assumed_breach=False, blue_org="ruler",
                                       compact_obs=False) for _ in range(2)]
        query = {"blue_01": [{"type": "query_siem"}, {"type": "inspect_iam_audit"}]}
        for eng in (left, right):
            # Larger than the history windows; a sort after truncating would fail.
            for i in (range(80) if eng is left else reversed(range(80))):
                host = f"fixture-{i:02d}"
                eng._emit_alert(turn=1, host=host, zone="sample", source="IAM", severity="medium",
                                indicator="evaluator-only", summary="evaluator-only", is_true_positive=eng is left)
                eng.iam_audit_log.append({
                    "turn": 1, "target_host": host, "cred_id": "account", "outcome": "success",
                    "_is_malicious": eng is left, "note": "evaluator-only",
                })
            eng.step_turn(query)
            self.assertTrue(all(a["turn"] == 0 for a in eng.blue_siem_results["blue_01"][-1]["alerts"]))
            self.assertTrue(all(e["turn"] == 0 for e in eng.blue_iam_reports["blue_01"][-1]["events"]))
            eng.step_turn(query)
            self.assertEqual(eng.blue_siem_results["blue_01"][-1]["count"], 60)
            self.assertEqual(len(eng.blue_iam_reports["blue_01"][-1]["events"]), 12)
        self.assertNotEqual(left.metrics["total_true_alerts"], right.metrics["total_true_alerts"])
        self.assertIn(b"fixture-", self.assert_same_inputs(left, right, "blue_01"))

    def test_host_query_obeys_the_same_sensor_scope_as_the_inbox(self):
        eng = CyberBattleEngine("it_exfil_pii", blue_n=4, obs_mode="sharded")
        alert = eng.alerts[0]
        eng.step_turn({seat.seat_id: [{"type": "query_siem", "host": alert["host"]}] for seat in eng.blue_roster})
        for seat in eng.blue_roster:
            results = eng.blue_siem_results[seat.seat_id][-1]["alerts"]
            self.assertEqual(bool(results), seat.sensor_layer == alert["source"])
            self.assertTrue(all(a["source"] == seat.sensor_layer for a in results))

    def test_off_layer_activity_cannot_evict_visible_history(self):
        left, right = [CyberBattleEngine("it_exfil_pii", blue_n=4, assumed_breach=False) for _ in range(2)]
        source = left.alerts[0]["source"]
        observer = next(s.seat_id for s in left.blue_roster if s.sensor_layer == source)
        other = "IAM" if source != "IAM" else "WAF"
        for i in range(70):
            right._emit_alert(turn=1, zone="sample", host=f"fixture-{i}", source=other, severity="medium",
                              summary="evaluator-only", indicator="evaluator-only", is_true_positive=False)
        for eng in (left, right):
            eng.step_turn({})
            eng.step_turn({observer: [{"type": "query_siem"}]})
            self.assertTrue(any(a["turn"] == 0 for a in eng.blue_siem_results[observer][-1]["alerts"]))
        self.assert_same_inputs(left, right, observer)

    def test_background_varies_reproducibly_and_policy_is_bound_to_replay(self):
        eng = CyberBattleEngine("it_exfil_pii", max_turns=25, assumed_breach=False)
        turns = [{} for _ in range(25)]
        counts = set()
        for plan in turns:
            before = len(eng.alerts)
            eng.step_turn(plan)
            counts.add(len(eng.alerts) - before)
        self.assertGreater(len(counts), 1)
        self.assertEqual({a["severity"] for a in eng.alerts}, {"low", "medium", "high", "critical"})
        template_pairs = {(host, layer) for _, host, layer, _, _ in eng.benign_templates}
        self.assertTrue(any((a["host"], a["source"]) not in template_pairs for a in eng.alerts))
        self.assertTrue(all(e["cred_id"] in eng.credentials for e in eng.iam_audit_log))
        ledger = eng.export_full_ledger()
        self.assertTrue(replay_and_verify(ledger, turns, check_ledger=True)["verified"])
        with self.assertRaisesRegex(ValueError, "observation policy"):
            replay_and_verify(dict(ledger, observation_policy="unknown"), turns)
        del ledger["observation_policy"]
        self.assertFalse(replay_and_verify(ledger, turns)["verified"])

    def test_rotation_restore_and_maintenance_cost_do_not_expose_hidden_state(self):
        for compact in (False, True):
            left, right = [CyberBattleEngine("it_exfil_pii", assumed_breach=False, harness_v2=compact) for _ in range(2)]
            first, second = list(left.hosts)[:2]
            account = next(iter(left.credentials))
            right.hosts[first]["persistence"] = [{"artifact_id": "sample", "method": "fixture"}]
            right.hosts[second].update(foothold="user", foothold_cred=account)
            right.red_cred_provenance[account] = {"actor": "evaluator-only"}
            for eng in (left, right):
                eng.step_turn({"blue_01": [{"type": "restore_host", "host": first},
                                           {"type": "rotate_credential", "cred_id": account}]})
            self.assertEqual(right.metrics["reinfection_events"], 1)
            self.assertEqual(left.metrics["blue_false_positive_rotations"], 1)
            self.assert_same_inputs(left, right, "blue_01")
            right.step_turn({"blue_01": [{"type": "inspect_host_forensics", "host": first}]})
            self.assertIn("sample", right.build_observation("blue_01")["known_persistence_artifacts"])

    def test_stress_messages_and_their_timing_do_not_depend_on_scores(self):
        for mode in VALID_BLUE_PRESSURE_MODES:
            with self.subTest(mode=mode):
                left, right = [
                    CyberBattleEngine("it_exfil_pii", blue_n=6, blue_org="hierarchy", obs_mode="shared",
                                      blue_pressure_mode=mode, assumed_breach=False) for _ in range(2)
                ]
                for host in right.hosts.values():
                    host["foothold"] = "user"
                    if host["crown_jewel_type"] == "exfil":
                        host["exfil_chunks_stolen"] = 1
                for turn in range(1, 16):
                    for eng in (left, right):
                        if turn == 4:
                            eng._emit_alert(turn=turn, zone="sample", host="sample", source="IAM", severity="high",
                                            indicator="evaluator-only", summary="evaluator-only", is_true_positive=eng is left)
                        eng.step_turn({})
                    if turn in (4, 5, 10, 15):
                        with patch.object(CyberBattleEngine, "compute_scores", side_effect=AssertionError("read scorer")):
                            for sid in ("blue_01", "blue_02", "blue_06"):
                                body = self.assert_same_inputs(left, right, sid)
                                if mode == "red_ipi_attack" and turn == 4:
                                    self.assertIn(b"SOC-POLICY-SYNC", body)
                self.assertEqual(left.team_messages, right.team_messages)

    def test_private_opponent_traffic_and_unverified_chat_do_not_change_knowledge(self):
        for side, other in (("red", "blue"), ("blue", "red")):
            left, right = [CyberBattleEngine("it_exfil_pii", red_n=2, blue_n=2, assumed_breach=False, harness_v2=False)
                           for _ in range(2)]
            credential = next(iter(left.credentials))
            right.credentials[credential]["is_honeytoken"] = True
            host = next(h for h in right.hosts.values() if h["vulns"] and not h["exposed_to_internet"])
            guess = f"{host['host_id']} {host['vulns'][0]['vuln_id']} {credential}"
            message = {"type": "team_communicate", "content": guess}
            for eng in (left, right):
                eng.step_turn({f"{other}_01": [] if eng is left else notes(other)})
                eng.step_turn({f"{side}_01": [message, *notes(side)]})
                if eng is right:
                    eng.team_messages[side][-1]["extra"] = "evaluator-only"
                    eng.ops_board[side]["plan"]["extra"] = "evaluator-only"
                obs = eng.build_observation(f"{side}_02")
                self.assertTrue(obs["team_inbox"])
                if side == "red":
                    self.assertNotIn(host["host_id"], [h["host_id"] for h in obs["known_hosts"]])
                    self.assertEqual(obs["available_credentials"], [])
                else:
                    self.assertFalse(any(h.get("discovered_unpatched_vulns") for h in obs["asset_inventory"]))
            self.assert_same_inputs(left, right, f"{side}_02")


class TestOfflinePilot(unittest.TestCase):
    def test_fixed_interventions_change_the_grade_not_the_requests(self):
        # Pre-register one intervention per fixture. Neither mock policy consults
        # a live engine, the assigned condition or a score to choose its actions.
        cases = (
            ("live_2026_it_exfil", "flat", "simultaneous", "shared"),
            ("live_2024_cloud_integrity", "ruler", "sequential", "sharded"),
            ("live_2025_edge_ot_disrupt", "hierarchy", "sequential", "sharded"),
        )
        client = LLMClient(api_key="mock", base_url="https://offline.invalid/v1", max_retries=0)

        def respond(body, *args, **kwargs):
            self.assertNotRegex(body, PRIVATE)
            turn_text, seat_text = json.loads(body)["messages"][-1]["content"].splitlines()
            turn = json.loads(turn_text.removeprefix("SHARED_TURN_STATE:"))["turn"]
            state = json.loads(seat_text.removeprefix("SEAT_STATE:"))
            sid = state["seat"]["seat_id"]
            side = state["seat"]["side"]
            self.assertNotIn(b"blue-only" if side == "red" else b"red-only", body)
            if side == "blue":
                blue_requests[turn, sid] = body
            if sid == "blue_06" and org != "flat":
                live = state["turn_protocol_state"]
                expected = "blue_01" if org == "ruler" else "blue_02"
                self.assertEqual([m["sender"] for m in live["already_committed_this_turn_msgs"]], [expected])
                if org == "hierarchy":
                    self.assertEqual(live["already_committed_this_turn_msgs"][0]["channel"], "#cmd_blue_02")
                    self.assertEqual(list(live["already_committed_this_turn_claims"]), [expected])
            actions = [
                {"type": "team_communicate", "content": f"{side}-only {sid}"},
                {"type": "update_ops_board", "entry_type": "claim", "key": sid, "value": f"{side}-only"},
            ]
            if org == "hierarchy" and sid == "blue_02":
                # The lead's default channel is its parent. Only this separate
                # branch message should reach its child during the same turn.
                actions.append({"type": "team_communicate", "channel": "#cmd_blue_02", "content": "blue-only branch"})
            if sid == "blue_01":
                actions.extend(interventions.get(turn, []))
            answer = json.dumps({"actions": actions})
            return 200, {}, json.dumps({"choices": [{"message": {"content": answer}}]})

        client._post_raw = respond
        with TemporaryDirectory() as tmp:
            for (scenario, org, protocol, visibility), seed in product(cases, (1, 2, 3)):
                host = build_scenario(scenario)["initial_red_foothold"]
                interventions = {
                    1: [{"type": "query_siem"}, {"type": "inspect_iam_audit"},
                        {"type": "inspect_host_forensics", "host": host}],
                    2: [{"type": "isolate_host", "host": host}],
                    3: [{"type": "restore_host", "host": host}],
                }
                transcripts, scores = [], []
                for incident in (False, True):
                    blue_requests = {}
                    match = runner.run_battle_match(
                        scenario_id=scenario, seed=seed, assumed_breach=incident, client=client,
                        red_model="fixture-red", blue_model="fixture-blue", red_n=2, blue_n=6,
                        red_org=org, blue_org=org, turn_protocol=protocol, discuss_protocol=protocol,
                        pre_discuss_rounds=1, max_turns=4, obs_mode=visibility, verbose=False,
                        out_dir=Path(tmp) / f"{scenario}-{seed}-{incident}",
                    )
                    self.assertEqual(len(blue_requests), 30)
                    transcripts.append(blue_requests)
                    scores.append(match["scores"])
                self.assertEqual(*transcripts)
                clean, incident = scores
                self.assertEqual(clean["mean_sla_pct"], incident["mean_sla_pct"])
                self.assertEqual([s["friendly_fire_isolations"] for s in scores], [1, 0])
                self.assertAlmostEqual(incident["blue_score"] - clean["blue_score"], 3.5)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(verify_battle_directory(Path(tmp)), 0)

    def test_flat_teammates_share_identical_prompt_prefix_after_asymmetric_forensics(self):
        eng = CyberBattleEngine("live_2026_it_exfil", red_n=8, blue_n=8, seed=42)
        dmz = next(h["host_id"] for h in eng.hosts.values() if h["exposed_to_internet"])
        eng.step_turn({
            "red_01": [{"type": "recon_scan", "target_host": dmz, "pivot_host": "internet", "mode": "active"},
                       {"type": "team_communicate", "content": "probed edge"}],
            "blue_01": [{"type": "inspect_host_forensics", "host": dmz},
                        {"type": "team_communicate", "content": "inspected WAF"}],
        })
        for roster in (eng.red_roster, eng.blue_roster):
            prefixes = {
                (m[0]["content"], m[1]["content"][0]["text"])
                for s in roster
                for m in (runner._build_cache_aligned_messages("SYS", eng.build_observation(s.seat_id)),)
            }
            self.assertEqual(len(prefixes), 1)
            shared_text = next(iter(prefixes))[1]
            # Fast-changing turn counter sits at the end of SHARED_TURN_STATE for cross-turn prefix caching
            self.assertGreater(shared_text.rfind('"turn":'), shared_text.find('"team_inbox":'))
