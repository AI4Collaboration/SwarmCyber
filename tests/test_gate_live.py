"""Offline quality-gate tests. No model API calls."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts import gate_live
from swarmcyber.battle import batch, runner
from swarmcyber.llm_client import LLMClient

ROOT = Path(__file__).resolve().parents[1]


class GateLiveTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.stamp = self.root / "GATE_PILOT.ok"
        self.job = dict(match_id="fixture", scenario_id="it_exfil_pii", red_model="fixture-a",
                        blue_model="fixture-b", red_n=1, blue_n=1, max_turns=1, assumed_breach=False)

    @staticmethod
    def reply(content='{"actions":[]}', finish="stop"):
        return 200, {}, json.dumps({
            "choices": [{"message": {"content": content}, "finish_reason": finish}],
            "usage": {"prompt_tokens": 60, "completion_tokens": 10, "reasoning_tokens": 5},
        })

    def record(self, post=None, seed=42):
        job = batch._apply_seed(self.job, seed).copy()
        folder = self.root / job.pop("match_id")
        with LLMClient(api_key="mock", base_url="https://fixture.invalid/v1", max_retries=0) as client:
            client._post_raw = post or (lambda *args, **kwargs: self.reply())
            runner.run_battle_match(**job, out_dir=folder, client=client, verbose=False)
        return folder

    def gate(self, success, seeds=(42,)):
        with (patch.object(gate_live, "build_suite", return_value=[self.job]),
              patch.object(LLMClient, "chat", side_effect=AssertionError("offline gate called a provider")),
              redirect_stdout(io.StringIO()) as output):
            rc = gate_live.gate_root(self.root, seeds=seeds)
        report = json.loads((self.root / "GATE_PILOT.json").read_bytes())
        self.assertEqual(rc, 0 if success else 1, output.getvalue())
        self.assertEqual(report["ok"], success)
        self.assertEqual(self.stamp.exists(), success)
        return report

    def test_gate_fails_when_planned_matches_are_missing(self):
        for name, seeds, expected in (("smoke", 1, 3), ("pilot", 1, 249), ("all", 1, 471), ("all", 3, 1413)):
            with self.subTest(suite=name, seeds=seeds):
                proc = subprocess.run(
                    [sys.executable, str(ROOT / "scripts" / "gate_live.py"), "--root", str(self.root),
                     "--suite", name, "--seeds", str(seeds)],
                    cwd=ROOT, capture_output=True, text=True, check=False,
                )
                self.assertEqual(proc.returncode, 1)
                self.assertIn(f"missing {expected}/{expected}", proc.stdout)
                self.assertNotIn("Traceback", proc.stderr)

    def test_gate_validates_the_requested_seed_set_and_invalidates_old_success(self):
        folder = self.record()
        self.gate(True)
        report = self.gate(False, (42, 101))
        self.assertEqual(report["missing"], ["fixture__s101"])
        self.record(seed=101)
        self.gate(True, (42, 101))
        (folder / "turn-01.json").write_bytes(b"{")
        self.gate(False, (42, 101))

    def test_only_the_configured_side_deliberates_and_never_in_discussions(self):
        self.job.update(deliberate_sides="blue", deliberate_k=8, pre_discuss_rounds=2, blue_n=2)
        folder = self.record()
        report = self.gate(True)
        self.assertEqual(report["reasoning_sources_by_model"]["fixture-b"], {"tokens_only": 6})
        self.assertEqual(report["reasoning_without_cot"], 7)
        lines = (folder / "cot_traces.jsonl").read_bytes().splitlines()
        rows = [json.loads(line) for line in lines]
        self.assertEqual([len(row.get("deliberation_candidates", [])) for row in rows], [0, 0, 0, 0, 7, 7, 0])
        rows[4]["deliberation_candidates"][0]["usage"]["calls"] += 1
        (folder / "cot_traces.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
        self.assertEqual(self.gate(False)["trace_mismatches"], 1)

    def test_partial_candidates_are_not_a_complete_deliberation(self):
        def partial(body, *args, **kwargs):
            if b"DELIBERATION_PASS:" in body and b"DELIBERATION_PASS:1/" not in body:
                return 502, {}, "unavailable"
            return self.reply()

        self.job.update(deliberate_sides="red", deliberate_k=8)
        self.record(partial)
        report = self.gate(False)
        self.assertEqual(report["invalid_receipts"], 1)
        self.assertIn("expected 7", report["fails"][0])

    def test_receipt_binds_candidate_order_and_actual_effort(self):
        self.job.update(deliberate_k=8, deliberate_sides="both")
        folder = self.record()
        self.gate(True)
        out = json.loads((folder / "turn-01.json").read_bytes())["seat_outputs"]["blue_01"]
        candidate = out["deliberation_candidates"][1]
        candidate["pass"] = 1
        with self.assertRaisesRegex(ValueError, "duplicate"):
            gate_live._check_deliberation(out, 8)
        candidate["pass"] = 2
        candidate["reasoning_effort_sent"] = "medium"
        with self.assertRaisesRegex(ValueError, "effort"):
            gate_live._check_deliberation(out, 8)
        candidate["length_repair"] = True
        with self.assertRaisesRegex(ValueError, "request count"):
            gate_live._check_deliberation(out, 8)
        candidate["usage"]["calls"] = 2
        with self.assertRaisesRegex(ValueError, "seat total"):
            gate_live._check_deliberation(out, 8)
        out["usage"]["calls"] += 1
        gate_live._check_deliberation(out, 8)

    def test_synthesis_fallback_is_recorded_but_not_a_passing_receipt(self):
        def fail_synthesis(body, *args, **kwargs):
            if b"SELF-DELIBERATION SYNTHESIS" in body:
                return 502, {}, "unavailable"
            return self.reply()

        self.job.update(deliberate_k=8, deliberate_sides="blue")
        folder = self.record(fail_synthesis)
        out = json.loads((folder / "turn-01.json").read_bytes())["seat_outputs"]["blue_01"]
        self.assertEqual(out["deliberation_fallback"], 1)
        self.assertEqual(self.gate(False)["invalid_receipts"], 1)

    def test_gate_rejects_missing_protocol_and_duplicate_ids(self):
        folder = self.record()
        path = folder / "match.json"
        match = json.loads(path.read_bytes())
        for key in ("web_access", "red_reasoning_effort", "blue_reasoning_effort"):
            with self.subTest(key=key):
                path.write_text(json.dumps({k: v for k, v in match.items() if k != key}))
                self.assertIn(key, self.gate(False)["fails"][0])
        path.write_text(json.dumps(match))
        self.gate(True)
        duplicate = self.root / "other" / folder.name
        duplicate.mkdir(parents=True)
        (duplicate / "match.json").write_bytes(path.read_bytes())
        self.assertIn("duplicate", self.gate(False)["fails"][0])

    def test_gate_counts_each_error_once_and_rejects_parseable_truncation(self):
        def bad_reply(body, *args, **kwargs):
            if json.loads(body)["model"] == "fixture-a":
                return self.reply('{"actions":false}')
            return self.reply(finish="length")

        self.record(bad_reply)
        report = self.gate(False)
        self.assertEqual(report["error_seats"], 1)
        self.assertEqual(report["finish_reason_length"], 1)

    def test_deliberation_recovers_single_invalid_candidate_and_monitor_skips_turn_files(self):
        from scripts import analyze

        seen = {"cand2": 0}

        def flaky_cand2(body, *args, **kwargs):
            if b"DELIBERATION_PASS:2/" in body:
                seen["cand2"] += 1
                if seen["cand2"] == 1:
                    return self.reply('{"actions":"bad"}')
            return self.reply()

        self.job.update(deliberate_sides="red", deliberate_k=8)
        job = batch._apply_seed(self.job, 42).copy()
        folder = self.root / job.pop("match_id")
        with LLMClient(api_key="mock", base_url="https://fixture.invalid/v1", max_retries=1, sleep_fn=lambda _: None) as client:
            client._post_raw = flaky_cand2
            runner.run_battle_match(**job, out_dir=folder, client=client, verbose=False)
        self.assertEqual(seen["cand2"], 2)
        self.gate(True)
        out = json.loads((folder / "turn-01.json").read_bytes())["seat_outputs"]["red_01"]
        self.assertEqual(len(out["deliberation_candidates"]), 7)
        self.assertEqual(out["deliberation_candidates"][1]["usage"]["calls"], 2)
        # mode_monitor without --monitor-judge must summarize saved match.json monitors without reading turn checkpoints
        (folder / "turn-01.json").unlink()
        with redirect_stdout(io.StringIO()) as buf:
            analyze.mode_monitor(self.root)
        self.assertIn("Paired Oversight Monitor Summary", buf.getvalue())
        self.assertIn("delib_cands=7", buf.getvalue())

    def test_gate_rejects_incomplete_extra_adaptive_match_and_lpt_prioritizes_long_poles(self):
        self.record()
        extra_job = dict(match_id="rscale_extra_r16", scenario_id="it_exfil_pii", red_model="fixture-a",
                         blue_model="fixture-b", red_n=2, blue_n=1, max_turns=2, assumed_breach=False)
        extra_dir = self.root / extra_job.pop("match_id")
        with LLMClient(api_key="mock", base_url="https://fixture.invalid/v1", max_retries=0) as client:
            client._post_raw = lambda *a, **k: self.reply()
            runner.run_battle_match(**extra_job, out_dir=extra_dir, client=client, verbose=False)
        self.gate(True)
        # Tamper max_turns on the extra match so turns_completed < max_turns
        mp = extra_dir / "match.json"
        m = json.loads(mp.read_bytes())
        m["max_turns"] = 25
        m["ledger"]["max_turns"] = 25
        mp.write_text(json.dumps(m))
        report = self.gate(False)
        self.assertEqual(report["protocol_mismatches"], 1)

        # Verify _schedule_lpt launches Solo-8x-Thinking (50 serial waves) and 8v8 (400 calls) before 1v1 (50 calls)
        j_1v1 = dict(match_id="a_1v1", red_model="deepseek", blue_model="gpt63", red_n=1, blue_n=1, max_turns=25)
        j_8v8 = dict(match_id="b_8v8", red_model="kimi", blue_model="opus56", red_n=8, blue_n=8, max_turns=25)
        j_th8 = dict(match_id="c_think8", red_model="kimi", blue_model="gpt63", red_n=1, blue_n=1, max_turns=25, deliberate_k=8, deliberate_sides="red")
        ordered, _ = batch._schedule_lpt([j_1v1, j_8v8, j_th8], self.root / "empty_sched")
        self.assertEqual([j["match_id"] for j in ordered], ["c_think8", "b_8v8", "a_1v1"])


if __name__ == "__main__":
    unittest.main()
