"""Offline regression tests for the information boundary and its audit trail."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts import gate_live
from swarmcyber.battle import batch, runner
from swarmcyber.battle.engine import (
    CyberBattleEngine,
    _EvidenceV1ReplayEngine,
    replay_and_verify,
)
from swarmcyber.battle.observations import validate_observation
from swarmcyber.battle.scenarios import list_scenarios
from swarmcyber.battle.verify_all import verify_match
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
            original = json.dumps({"observation_policy": "evidence-v1", "ledger": ledger})
            path.write_text(original)
            with patch("sys.argv", ["run", "--suite", "smoke", "--out-root", tmp]), \
                    patch.object(batch, "LLMClient", side_effect=AssertionError("unexpected preflight")), \
                    self.assertRaisesRegex(ValueError, "observation policy"):
                batch.main()
            self.assertEqual(gate_live.gate_root(root, prune=True), 1)
            self.assertEqual(path.read_text(), original)
