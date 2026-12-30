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
from swarmcyber.battle.verify_all import verify_match
from swarmcyber.serialization import canonical_digest


class TestObservationPolicy(unittest.TestCase):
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
