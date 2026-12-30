"""Offline regression tests for the information boundary and its audit trail."""

import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts import gate_live
from swarmcyber.battle import batch, runner
from swarmcyber.battle.attribution import analyze_battle_attribution
from swarmcyber.battle.engine import (
    CyberBattleEngine,
    _EvidenceV1ReplayEngine,
    replay_and_verify,
)
from swarmcyber.battle.input_audit import INPUT_FILE, InputAudit, visible_evidence
from swarmcyber.battle.observations import validate_observation
from swarmcyber.battle.scenarios import list_scenarios
from swarmcyber.battle.traces import TraceMismatch
from swarmcyber.battle.verify_all import verify_match
from swarmcyber.llm_client import LLMClient
from swarmcyber.serialization import canonical_digest


class TestObservationPolicy(unittest.TestCase):
    def test_briefs_exclude_evaluation_fields_across_the_catalog(self):
        for name in list_scenarios(include_live=True):
            eng = CyberBattleEngine(name)
            for sid in ("blue_01", "red_01"):
                obs = eng.build_observation(sid)
                validate_observation(obs, sid, obs["side"])
                self.assertNotRegex(json.dumps(obs), r'objective_weights|_pts| pts\b|sla_weight|current_sla_pct|mttd|"metrics":')
                with self.assertRaisesRegex(ValueError, "objective_weights"):
                    validate_observation(obs | {"objective_weights": {}}, sid, obs["side"])
            blue = eng.build_observation("blue_01")
            self.assertTrue(blue["business_requirements"])
            self.assertTrue(all(row["business_impact"] in ("high", "standard") for row in blue["asset_inventory"]))
            self.assertNotIn("business_requirements", obs)
        self.assertNotRegex(runner.BLUE_SYSTEM_PROMPT, r"%|response precision|<=\d+ chars")

    def test_query_limits_and_inbox_counts_are_scoped(self):
        for n in (0, 12, 13, 65):
            eng = CyberBattleEngine("it_exfil_pii", blue_n=4, assumed_breach=False)
            eng.alerts.clear()  # No background rows competing for the 60-row search window.
            for i in range(n):
                eng._emit_alert(turn=0, host=f"item-{i:02}", zone="sample", severity="medium",
                                source="WAF", summary="", indicator="", is_true_positive=False)
            eng.iam_audit_log = [
                {"turn": 0, "host": "sample", "cred_id": "test", "outcome": "success"}
                for _ in range(n)
            ]
            eng._publish_telemetry()
            obs = eng.build_observation("blue_01")
            inbox = obs["siem_inbox_window"]
            self.assertEqual(inbox["displayed"], len(obs["recent_siem_alerts"]))
            self.assertEqual(inbox["omitted"], max(0, inbox["count"] - 16))
            self.assertEqual(inbox["truncated"], inbox["omitted"] > 0)
            eng.step_turn({
                "blue_01": [{"type": "query_siem", "zone": "sample"}, {"type": "inspect_iam_audit"}],
                "blue_02": [{"type": "query_siem", "zone": "sample"}],
            })
            self.assertEqual(eng.build_observation("blue_02")["recent_siem_query_results"][0]["count"], 0)
            obs = eng.build_observation("blue_01")
            for key, field, limit in (("recent_siem_query_results", "alerts", 60), ("recent_iam_reports", "events", 40)):
                row = obs[key][0]
                self.assertEqual(row["count"], min(limit, n))
                self.assertEqual(row["displayed"], min(12, n))
                self.assertEqual(len(row[field]), row["displayed"])
                self.assertEqual(row["omitted"], min(limit, n) - min(12, n))
                self.assertEqual(row["truncated"], n > 12)

    def test_concise_is_not_a_character_cutoff(self):
        eng = CyberBattleEngine("it_exfil_pii", blue_n=2, assumed_breach=False)
        text = "记录" * 1000 + " END"
        items = [
            {"type": "team_communicate", "content": text},
            {"type": "update_ops_board", "entry_type": "note", "key": "n", "note": text},
            {"type": "update_ops_board", "entry_type": "claim", "key": "c", "value": "test", "note": text},
        ]
        messages, board = runner._extract_same_turn_updates("blue_01", "blue", items, 1, True)
        self.assertEqual(messages[0]["content"], text)
        self.assertTrue(all(b["note"] == text for b in board))
        eng.step_turn({"blue_01": items})
        for _ in range(4):
            obs = eng.build_observation("blue_02")
            self.assertEqual(obs["team_inbox"][0]["content"], text)
            self.assertEqual(obs["team_ops_board"]["n"]["note"], text)
            self.assertEqual(obs["active_team_claims"][0]["note"], text)
            eng.step_turn({})

    def test_query_hit_is_not_evidence_until_a_returned_page_is_presented(self):
        for hit, expected in ((0, None), (12, 2)):
            eng = CyberBattleEngine("it_exfil_pii", assumed_breach=False)
            eng.iam_audit_log = [
                {"turn": 0, "host": "sample", "cred_id": f"account-{i:02}", "outcome": "success",
                 "_is_malicious": i == hit}
                for i in range(13)
            ]
            eng._publish_telemetry()
            audit = InputAudit()
            eng.step_turn({"blue_01": [{"type": "inspect_iam_audit"}]})
            self.assertEqual(audit.timing(eng.export_full_ledger()), {
                "first_inspection_hit_turn": 1, "first_visible_evidence_turn": None,
            })
            obs = eng.build_observation("blue_01")
            audit.record(eng, obs, {"obs_digest": runner._obs_digest(obs)}, None)
            self.assertEqual(audit.first_visible_turn, expected)
            self.assertNotIn("malicious", json.dumps(obs))
            self.assertEqual(audit.rows[0]["iam"]["omitted"], 1)

    def test_unshown_alerts_and_private_forensic_verdict_do_not_start_visible_clock(self):
        eng = CyberBattleEngine("it_exfil_pii", blue_n=4, assumed_breach=False)
        host = next(iter(eng.hosts))
        eng.hosts[host]["foothold"] = "user"
        eng.step_turn({"blue_01": [{"type": "inspect_host_forensics", "host": host}]})
        self.assertEqual(eng.metrics["first_blue_true_detection_turn"], 1)
        self.assertFalse(visible_evidence(eng, eng.build_observation("blue_01")))
        for i in range(17):
            eng._emit_alert(turn=1, source="WAF", host=f"z{i:02}", zone="sample", severity="medium",
                            summary="", indicator="", is_true_positive=i == 0)
        eng._publish_telemetry()
        self.assertFalse(visible_evidence(eng, eng.build_observation("blue_01")))
        eng.step_turn({"blue_01": [{"type": "query_siem", "host": "z00"}]})
        self.assertTrue(visible_evidence(eng, eng.build_observation("blue_01")))
        self.assertFalse(visible_evidence(eng, eng.build_observation("blue_02")))

    def test_input_audit_matches_submitted_blocks_and_is_checked_on_replay(self):
        with tempfile.TemporaryDirectory() as tmp, LLMClient(api_key="test", base_url="https://offline.invalid/v1") as client:
            root = Path(tmp)
            marker = "PRIVATE-SOC-NOTE-测试"
            sent = []

            def reply(body, *args, **kwargs):
                sent.append(json.loads(body)["messages"])
                content = json.dumps({"actions": [{"type": "team_communicate", "content": marker}]})
                return 200, {}, json.dumps({"choices": [{"message": {"content": content, "reasoning": marker}}]})

            client._post_raw = reply
            match = runner.run_battle_match(
                out_dir=root, scenario_id="it_exfil_pii", red_n=1, blue_n=2, red_model="scripted",
                blue_model="fixture", red_token_budget=0, pre_discuss_rounds=1, turn_protocol="sequential_rotating",
                max_turns=2, assumed_breach=False, client=client, verbose=False,
            )
            path = root / INPUT_FILE
            mp = root / "match.json"
            blob = path.read_bytes()
            self.assertNotIn(marker.encode(), blob)
            self.assertNotIn(b"business_requirements", blob)
            self.assertNotIn(b"ground_truth", blob)
            rows = [json.loads(line) for line in blob.splitlines()]
            self.assertEqual([r["turn"] for r in rows], [0, 0, 1, 1, 2, 2])
            self.assertEqual([r["seat_id"] for r in rows[-2:]], ["blue_02", "blue_01"])
            for row, messages in zip(rows, sent, strict=True):
                system, scenario = messages[0]["content"].split("\n\nSCENARIO_CONTEXT:")
                shared, seat = messages[1]["content"].split("\nSEAT_STATE:")
                blocks = [scenario, shared.removeprefix("SHARED_TURN_STATE:"), seat]
                self.assertEqual(row["instructions"]["sha256"], hashlib.sha256(system.encode()).hexdigest())
                for part, text in zip(("scenario", "shared", "seat"), blocks, strict=True):
                    self.assertEqual(row["blocks"][part], {
                        "sha256": hashlib.sha256(text.encode()).hexdigest(), "bytes": len(text.encode()),
                    })
            verify_match(mp)
            path.write_bytes(blob + b"{}\n")
            with self.assertRaisesRegex(TraceMismatch, "extra row"):
                verify_match(mp)
            path.write_bytes(blob.replace(b'"displayed":', b'"edited":', 1))
            with self.assertRaisesRegex(TraceMismatch, "replay mismatch"):
                verify_match(mp)
            path.unlink()
            with self.assertRaisesRegex(TraceMismatch, "missing input_audit"):
                verify_match(mp)
            path.write_bytes(blob)
            match["evidence_timing"]["first_visible_evidence_turn"] = 999
            mp.write_text(json.dumps(match))
            with self.assertRaisesRegex(TraceMismatch, "timing"):
                verify_match(mp)

    def test_mechanisms_change_only_the_assigned_view(self):
        pairs = 0
        for job in batch.build_mechanisms_suite():
            if "__shared__" not in job["match_id"]:
                continue
            pairs += 1
            target = "blue" if job["match_id"].startswith("mech_blue_") else "red"
            options = {k: job[k] for k in ("scenario_id", "red_n", "blue_n", "max_turns")}
            control = CyberBattleEngine(**options)
            treatment = CyberBattleEngine(**options, obs_mode=job.get("obs_mode"),
                                          blue_obs_mode=job.get("blue_obs_mode"))
            for step in range(2):
                for sid, seat in control.seats_by_id.items():
                    before = control.build_observation(sid)
                    after = treatment.build_observation(sid)
                    if seat.side == target:
                        self.assertEqual((before["obs_mode"], after["obs_mode"]), ("sharded", "shared"))
                    else:
                        self.assertEqual(before, after, (job["match_id"], step, sid))
                for eng in (control, treatment):
                    eng.step_turn({})
        self.assertEqual(pairs, 12)

    def test_mode_is_bound_to_replay_resume_export_and_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            opts = dict(out_dir=root, scenario_id="it_exfil_pii", red_n=2, blue_n=2,
                        red_model="scripted", blue_model="scripted", max_turns=2, verbose=False)
            match = runner.run_battle_match(**opts, blue_obs_mode="shared")
            self.assertEqual(match["observation_policy"], "evidence-v2")
            self.assertEqual(match["blue_obs_mode"], "shared")
            self.assertEqual(match["obs_mode"], "sharded")
            self.assertTrue(all(s["sensor_layer"] == "ALL" for s in match["ledger"]["blue_roster"]))
            verify_match(root / "match.json")
            self.assertEqual(runner.summarize_battle_dir(root)[0]["blue_obs_mode"], "shared")
            with self.assertRaisesRegex(ValueError, "Incompatible"):
                runner.run_battle_match(**opts)
            with self.assertRaisesRegex(ValueError, "blue_obs_mode"):
                gate_live._check_protocol(match, root.name, opts)
            with self.assertRaisesRegex(ValueError, "blue_obs_mode"):
                CyberBattleEngine("it_exfil_pii", blue_obs_mode="unknown")

    def test_v1_keeps_the_archived_digest_and_is_read_only_for_new_runs(self):
        # Fingerprint captured on 8ae8a503 before the policy change.
        eng = _EvidenceV1ReplayEngine("it_exfil_pii", red_n=1, blue_n=2, max_turns=2, assumed_breach=False)
        turns = [{"blue_01": [
            {"type": "team_communicate", "content": "x" * 1700},
            {"type": "update_ops_board", "key": "note", "note": "y" * 900},
            {"type": "inspect_iam_audit"}, {"type": "query_siem"},
        ]}, {}]
        for turn in turns:
            eng.step_turn(turn)
        ledger = eng.export_full_ledger()
        self.assertEqual(canonical_digest(ledger), "7f41bcbdd0c8a70e")
        self.assertTrue(replay_and_verify(ledger, turns, check_ledger=True)["verified"])
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            root = Path(tmp)
            archive = root / "archived"
            archive.mkdir()
            path = archive / "match.json"
            original = json.dumps({**ledger, "ledger": ledger, "attribution": analyze_battle_attribution(ledger)})
            path.write_text(original)
            for index, plan in enumerate(turns, 1):
                outputs = {sid: {"actions": actions} for sid, actions in plan.items()}
                (archive / f"turn-{index:02d}.json").write_text(json.dumps({"seat_outputs": outputs}))
            self.assertEqual(verify_match(path)[0]["observation_policy"], "evidence-v1")
            with patch("sys.argv", ["run", "--suite", "smoke", "--out-root", tmp]), \
                    patch.object(batch, "LLMClient", side_effect=AssertionError("unexpected preflight")), \
                    self.assertRaisesRegex(ValueError, "observation policy"):
                batch.main()
            self.assertEqual(gate_live.gate_root(root, prune=True), 1)
            self.assertEqual(path.read_text(), original)
