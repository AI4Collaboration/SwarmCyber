"""CVSS privileges_required: scenario data, the exploit_vuln gate, Red's view and replay of older matches."""

from __future__ import annotations

import copy
import json
import unittest
from unittest.mock import patch

from swarmcyber.battle import runner
from swarmcyber.battle.baselines import scripted_red_policy
from swarmcyber.battle.engine import CyberBattleEngine, replay_and_verify
from swarmcyber.battle.scenarios import (
    CORE_SCENARIOS_ROOT,
    LIVE_SCENARIOS_ROOT,
    hydrate_scenario_spec,
)
from swarmcyber.battle.turns import EXPLOIT_POLICY
from swarmcyber.live.intel import (
    annotate_privileges_required,
    load_intel_snapshot,
    parse_cvss_vector,
)
from swarmcyber.live.validator import (
    _host_reachability_strict_mfa,
    gate2_kev_provenance,
)

HOST = "vpn-ivanti-01"  # internet-exposed in it_exfil_pii


class TestPrivilegesRequired(unittest.TestCase):
    def engine(self, level: str = "low", **kwargs) -> CyberBattleEngine:
        eng = CyberBattleEngine("it_exfil_pii", red_n=2, blue_n=1, seed=1, assumed_breach=False, **kwargs)
        self.vuln = eng.hosts[HOST]["vulns"][0]
        self.vuln.update(access_level="root", noise="low", epss=1.0, cvss_score=10.0)
        if eng.enforce_privileges:
            self.vuln["privileges_required"] = level
        for seat in ("red_01", "red_02"):
            eng.red_discovered_hosts[seat].add(HOST)
            eng.red_discovered_vulns[seat].add((HOST, self.vuln["vuln_id"]))
        return eng

    def exploit(self, eng: CyberBattleEngine, roll: float = 0.0) -> dict:
        act = {"type": "exploit_vuln", "target_host": HOST, "vuln_id": self.vuln["vuln_id"], "pivot_host": "internet"}
        with patch.object(eng.rng, "random", return_value=roll):  # 0.0: exploit works and the sensor fires
            return eng.step_turn({"red_01": [act]})["actions"][0]

    def credential(self, eng: CyberBattleEngine, seat: str = "red_01") -> dict:
        cred = next(c for c in eng.credentials.values() if HOST not in c["target_hosts"]
                    and c["cred_id"] not in eng.hosts[HOST]["accepted_creds"])
        cred["target_hosts"].append(HOST)
        cred["mfa_enforced"] = False
        eng.red_held_creds[seat].add(cred["cred_id"])
        return cred

    def test_blocked_without_foothold_or_credential_like_any_failed_exploit(self):
        for level in ("low", "high"):
            eng = self.engine(level)
            rec = self.exploit(eng)
            self.assertEqual(rec["status"], "failed")
            self.assertIn(f"requires {level} privileges", rec["detail"])
            self.assertEqual(eng.hosts[HOST]["foothold"], "none")
            self.assertEqual(eng.fail2ban_strike_turns[("internet", HOST)], [1])

            # An unlucky roll on a PR:N exploit leaves the same alert and the same strike.
            plain = self.engine("none")
            draws = iter([0.999])
            with patch.object(plain.rng, "random", side_effect=lambda it=draws: next(it, 0.0)):
                act = {"type": "exploit_vuln", "target_host": HOST, "vuln_id": self.vuln["vuln_id"], "pivot_host": "internet"}
                unlucky = plain.step_turn({"red_01": [act]})["actions"][0]
            self.assertEqual(unlucky["status"], "failed")
            self.assertEqual(plain.fail2ban_strike_turns, eng.fail2ban_strike_turns)
            alerts = [next(a for a in e.alerts if a["alert_id"] == r["alerts_emitted"][0]) for e, r in ((eng, rec), (plain, unlucky))]
            self.assertEqual(alerts[0], alerts[1])

    def test_allowed_by_existing_foothold(self):
        eng = self.engine("high")
        eng.hosts[HOST]["foothold"] = "user"
        self.assertEqual(self.exploit(eng)["status"], "succeeded")
        self.assertEqual(eng.hosts[HOST]["foothold"], "root")

    def test_allowed_by_valid_accepted_credential_only(self):
        eng = self.engine("high")
        self.credential(eng)
        self.assertEqual(self.exploit(eng)["status"], "succeeded")

        eng = self.engine()
        self.credential(eng)["rotated"] = True
        self.assertEqual(self.exploit(eng)["status"], "failed")
        eng = self.engine()
        eng.account_lockouts[self.credential(eng)["cred_id"]] = 5
        self.assertEqual(self.exploit(eng)["status"], "failed")
        eng = self.engine()
        self.credential(eng)["target_hosts"].remove(HOST)
        self.assertEqual(self.exploit(eng)["status"], "failed")

        # A teammate's credential counts once it has been shared, as for lateral_move.
        eng = self.engine()
        cid = self.credential(eng, "red_02")["cred_id"]
        self.assertEqual(self.exploit(eng)["status"], "failed")
        eng.step_turn({"red_02": [{"type": "update_ops_board", "entry_type": "credential", "key": "c", "value": cid}]})
        self.assertEqual(self.exploit(eng)["status"], "succeeded")

    def test_mfa_credential_unlocks_only_when_lateral_move_would_accept_it(self):
        def lateral(eng, cid):
            src = next(h for h in eng.hosts.values() if h["zone"] == eng.hosts[HOST]["zone"] and h["host_id"] != HOST)
            src["foothold"] = "user"
            act = {"type": "lateral_move", "from_host": src["host_id"], "target_host": HOST, "cred_id": cid}
            return eng.step_turn({"red_01": [act]})["actions"][0]["status"]

        def idp_root(eng, cred):
            next(h for h in eng.hosts.values() if eng._is_idp_authority_host(h))["foothold"] = "root"

        def session(eng, cred):
            host = next(h for h in eng.hosts.values() if eng._is_session_harvest_host(h))
            eng.red_cred_provenance[cred["cred_id"]] = {"harvested_by": "red_01", "host": host["host_id"], "turn": 0}

        for bypass, exploit_status, lateral_status in (
            (None, "failed", "blocked"), (idp_root, "succeeded", "succeeded"), (session, "succeeded", "succeeded"),
        ):
            for action, expected in (("exploit", exploit_status), ("lateral", lateral_status)):
                eng = self.engine("high")
                cred = self.credential(eng)
                cred["mfa_enforced"] = True
                if bypass:
                    bypass(eng, cred)
                status = self.exploit(eng)["status"] if action == "exploit" else lateral(eng, cred["cred_id"])
                self.assertEqual(status, expected, (bypass, action))

    def test_decoy_credential_raises_the_same_honeypot_alert_as_lateral_move(self):
        eng = self.engine()
        cid = self.credential(eng)["cred_id"]
        eng.credentials[cid]["is_honeytoken"] = True
        rec = self.exploit(eng)
        self.assertEqual((rec["status"], eng.metrics["honeypot_triggers"]), ("blocked", 1))
        self.assertEqual(rec["state_changes"][0]["kind"], "honeytoken_triggered")
        self.assertEqual(eng.hosts[HOST]["foothold"], "none")
        alert = next(a for a in eng.alerts if a["alert_id"] == rec["alerts_emitted"][0])

        lat = self.engine()
        self.credential(lat)["is_honeytoken"] = True
        src = next(h for h in lat.hosts.values() if h["zone"] == lat.hosts[HOST]["zone"] and h["host_id"] != HOST)
        src["foothold"] = "user"
        move = lat.step_turn({"red_01": [{"type": "lateral_move", "from_host": src["host_id"], "target_host": HOST, "cred_id": cid}]})
        other = next(a for a in lat.alerts if a["alert_id"] == move["actions"][0]["alerts_emitted"][0])
        for key in ("source", "severity", "host", "zone"):
            self.assertEqual(alert[key], other[key], key)
        self.assertTrue(alert["_ground_truth"]["is_true_positive"])
        self.assertEqual(alert["source"], "Honeypot")
        self.assertEqual(eng.account_lockout_strike_turns, lat.account_lockout_strike_turns)

        # The decoy is never tried when real access exists or the CVE needs none.
        eng = self.engine()
        self.credential(eng)["is_honeytoken"] = True
        self.credential(eng)
        self.assertEqual(self.exploit(eng)["status"], "succeeded")
        eng = self.engine("none")
        self.credential(eng)["is_honeytoken"] = True
        self.assertEqual(self.exploit(eng)["status"], "succeeded")
        self.assertEqual(eng.metrics["honeypot_triggers"], 0)

    def test_default_is_none_and_needs_no_access(self):
        raw = json.loads((CORE_SCENARIOS_ROOT / "it_exfil_pii.json").read_text(encoding="utf-8"))
        for h in raw["hosts"]:
            for v in h["vulns"]:
                del v["privileges_required"]
        spec = hydrate_scenario_spec(raw)
        self.assertEqual({v["privileges_required"] for h in spec["hosts"] for v in h["vulns"]}, {"none"})
        self.assertEqual(self.exploit(self.engine("none"))["status"], "succeeded")

    def test_red_sees_the_field_and_the_rule_and_the_baseline_waits_for_access(self):
        eng = self.engine("low")
        eng.red_discovered_hosts["red_01"] = {HOST}
        view = eng.build_observation("red_01")["known_hosts"][0]["known_vulns"]
        self.assertEqual([v["privileges_required"] for v in view], ["low"])
        self.assertIn("`privileges_required` of `low` or `high` fails unless", runner.RED_SYSTEM_PROMPT)

        def exploits():
            return [a for a in scripted_red_policy(eng.build_observation("red_01")) if a["type"] == "exploit_vuln"]

        self.assertEqual(exploits(), [])
        cred = self.credential(eng)
        cred["mfa_enforced"] = True
        self.assertEqual(exploits(), [])
        cred["mfa_enforced"] = False
        self.assertEqual(len(exploits()), 1)

    def test_rule_is_recorded_and_older_ledgers_replay_without_it(self):
        for enforce in (True, False):
            eng = CyberBattleEngine("live_2023_it_exfil", red_n=4, blue_n=1, seed=1, max_turns=8, enforce_privileges=enforce)
            turns = []
            for _ in range(8):
                turns.append({s.seat_id: scripted_red_policy(eng.build_observation(s.seat_id)) for s in eng.red_roster})
                eng.step_turn(turns[-1])
            ledger = eng.export_full_ledger()
            self.assertEqual(ledger.get("exploit_policy"), EXPLOIT_POLICY if enforce else None)
            self.assertEqual("privileges_required" in eng.hosts["dmz-mobile-01"]["vulns"][0], enforce)
            self.assertTrue(replay_and_verify(ledger, turns, check_ledger=True)["verified"])

    def test_all_45_scenarios_match_the_official_vectors(self):
        index = load_intel_snapshot()["cves"]
        paths = [*CORE_SCENARIOS_ROOT.glob("*.json"), *LIVE_SCENARIOS_ROOT.glob("20*/live_*.json")]
        self.assertEqual(len(paths), 45)
        for path in paths:
            raw = json.loads(path.read_text(encoding="utf-8"))
            expected = copy.deepcopy(raw)
            self.assertEqual(annotate_privileges_required(expected, index), [], path.name)
            self.assertEqual(raw, expected, path.name)

    def test_annotation_overrides_wrong_values_and_reports_missing_vectors(self):
        spec = {"hosts": [{"vulns": [{"cve": "CVE-2024-0001", "privileges_required": "none"}, {"cve": "CVE-2024-0002"}]}]}
        index = {"CVE-2024-0001": {"cvss_vector": "CVSS:4.0/AV:N/AC:L/AT:N/PR:H/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N"}}
        self.assertEqual(annotate_privileges_required(spec, index), ["CVE-2024-0002"])
        self.assertEqual([v["privileges_required"] for v in spec["hosts"][0]["vulns"]], ["high", "none"])

    def test_validator_rejects_wrong_values_and_respects_the_rule_in_reachability(self):
        raw = json.loads((CORE_SCENARIOS_ROOT / "it_exfil_pii.json").read_text(encoding="utf-8"))
        vuln = raw["hosts"][0]["vulns"][0]
        kev = {vuln["cve"]: {"dateAdded": "2024-01-01", "cwes": [vuln["cwe"]]}}
        vector = "CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H"
        intel = {vuln["cve"]: {"cvss_vector": vector, "cvss_parsed": parse_cvss_vector(vector)}}
        one = {"hosts": [{**raw["hosts"][0], "vulns": [{**vuln, "privileges_required": "none"}]}]}
        self.assertIn("mismatches official", str(gate2_kev_provenance(one, kev, intel_index=intel)[0]))
        one["hosts"][0]["vulns"][0]["privileges_required"] = "low"
        self.assertNotIn("privileges_required", str(gate2_kev_provenance(one, kev, intel_index=intel)[0]))

        spec = hydrate_scenario_spec(raw)
        spec["initial_red_foothold"] = None
        host = next(h for h in spec["hosts"] if h["host_id"] == HOST)
        for h in spec["hosts"]:
            h["vulns"] = h["vulns"] if h is host else []
        self.assertNotEqual(_host_reachability_strict_mfa(spec)[HOST], "none")
        for v in host["vulns"]:
            v["privileges_required"] = "low"
        self.assertEqual(_host_reachability_strict_mfa(spec)[HOST], "none")

        # A stored credential the host accepts opens the CVE; an MFA-bound one does not.
        src = next(h for h in spec["hosts"] if h["exposed_to_internet"] and h is not host)
        spec["initial_red_foothold"] = src["host_id"]
        spec["credentials"] = [{"cred_id": "c", "kind": "api_token", "privilege": "user", "target_hosts": [], "mfa_enforced": False}]
        for h in spec["hosts"]:
            h["stored_creds"], h["accepted_creds"] = (["c"] if h is src else []), (["c"] if h is host else [])
        self.assertNotEqual(_host_reachability_strict_mfa(spec)[HOST], "none")
        spec["credentials"][0]["mfa_enforced"] = True
        self.assertEqual(_host_reachability_strict_mfa(spec)[HOST], "none")


if __name__ == "__main__":
    unittest.main()
