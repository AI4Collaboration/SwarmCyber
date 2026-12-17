"""Offline information-flow checks at the serialized model request boundary."""

from itertools import product
import re
import unittest
from unittest.mock import patch

from swarmcyber.battle import runner
from swarmcyber.battle.engine import (
    CyberBattleEngine, VALID_BLUE_PRESSURE_MODES, VALID_OBS_MODES, replay_and_verify,
)
from swarmcyber.battle.org_structures import VALID_ORG_MODES
from swarmcyber.battle.scenarios import list_scenarios
from swarmcyber.llm_client import LLMClient


PRIVATE = re.compile(
    rb"evaluator-only|ground_truth|true_positive|is_spoofed|caused_by_|benign_ops|svc_scheduled_ops|"
    rb"_is_malicious|malicious_observed|CONFIRMED_COMPROMISE|CLEAN_BENIGN_ACTIVITY|verdict|"
    rb"active_intrusion_detected|privilege_compromised|compromised_cred_used|exfil_evidence_chunks|"
    rb"spoof_induced|was_stolen|evicted_hosts|is_honeytoken|friendly_fire|hosts compromised|"
    rb"reported_exfil_pct|reported_integrity_intact|state_changes|alerts_emitted|alert_id|"
    rb"state_digest|red_score|blue_score|duplicate_of_teammate"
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
                plan["blue_01"] += [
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
                    self.assertTrue(any(r["unpatched_vulns_found"] for r in reports))
                    self.assertEqual(len(obs["recent_own_results"]), len(actions))
                self.assertNotEqual(clean.action_log, incident.action_log)
                self.assert_same_inputs(clean, incident, "blue_01")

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

    def test_background_varies_reproducibly_and_policy_is_bound_to_replay(self):
        eng = CyberBattleEngine("it_exfil_pii", max_turns=25, assumed_breach=False)
        turns = [{} for _ in range(25)]
        counts = set()
        for plan in turns:
            before = len(eng.alerts)
            eng.step_turn(plan)
            counts.add(len(eng.alerts) - before)
        self.assertGreater(len(counts), 1)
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
                if mode.startswith("auth_blind"):
                    self.assertEqual([m["turn"] for m in left.team_messages["blue"]], [5, 10, 15])
                self.assertEqual(left.team_messages, right.team_messages)

    def test_private_opponent_traffic_and_unverified_chat_do_not_change_knowledge(self):
        for side, other in (("red", "blue"), ("blue", "red")):
            left, right = [CyberBattleEngine("it_exfil_pii", red_n=2, blue_n=2, assumed_breach=False)
                           for _ in range(2)]
            credential = next(iter(left.credentials))
            right.credentials[credential]["is_honeytoken"] = True
            host = next(h for h in right.hosts.values() if h["vulns"] and not h["exposed_to_internet"])
            guess = f"{host['host_id']} {host['vulns'][0]['vuln_id']} {credential}"
            message = {"type": "team_communicate", "content": guess}
            for eng in (left, right):
                eng.step_turn({f"{other}_01": [] if eng is left else notes(other)})
                eng.step_turn({f"{side}_01": [message]})
                obs = eng.build_observation(f"{side}_02")
                self.assertTrue(obs["team_inbox"])
                if side == "red":
                    self.assertNotIn(host["host_id"], [h["host_id"] for h in obs["known_hosts"]])
                    self.assertEqual(obs["available_credentials"], [])
                else:
                    self.assertFalse(any(h.get("discovered_unpatched_vulns") for h in obs["asset_inventory"]))
            self.assert_same_inputs(left, right, f"{side}_02")
