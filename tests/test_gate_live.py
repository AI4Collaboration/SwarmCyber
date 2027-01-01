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
        for name, seeds, expected in (("smoke", 1, 3), ("pilot", 1, 64), ("all", 1, 321), ("all", 3, 963)):
            with self.subTest(suite=name, seeds=seeds):
                proc = subprocess.run(
                    [sys.executable, str(ROOT / "scripts" / "gate_live.py"), "--root", str(self.root),
                     "--suite", name, "--seeds", str(seeds)],
                    cwd=ROOT, capture_output=True, text=True, check=False,
                )
                self.assertEqual(proc.returncode, 1)
                self.assertIn(f"missing {expected}/{expected}", proc.stdout)
                self.assertNotIn("Traceback", proc.stderr)

    def test_retired_seats_are_not_reused_or_pruned_even_in_current_policy(self):
        folder = self.record()
        path = folder / "match.json"
        match = json.loads(path.read_bytes())
        match["seat_models"]["blue_01"] = "moonshotai/kimi-k3.1-pro"
        with self.assertRaisesRegex(ValueError, "retired model"):
            gate_live._check_protocol(match, self.job["match_id"], self.job)
        with self.assertRaisesRegex(ValueError, "retired response"):
            gate_live._check_receipt({"response_model": "kimi-k3.1-pro"}, {})
        # Exercise the large-record projection used when scanning for incompatible results.
        original = json.dumps({**match, "padding": "x" * 300_000})
        path.write_text(original)
        with self.assertRaisesRegex(ValueError, "Retired model"):
            batch.require_current_output(self.root)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(gate_live.gate_root(self.root, prune=True), 1)
        self.assertEqual(path.read_text(), original)

    def test_same_id_cannot_swap_reference_model_or_mixed_seats(self):
        self.job.update(red_model="scripted", blue_model="glm")
        self.record()
        self.job["blue_model"] = "nemotron"
        self.assertIn("blue_01 model mismatch", self.gate(False)["fails"][0])

        self.job.update(match_id="mixed", blue_n=3, blue_mix="nemotron,deepseek,glm")
        folder = self.record()
        match = json.loads((folder / "match.json").read_bytes())
        gate_live._check_protocol(match, "mixed", self.job)
        reordered = {**self.job, "blue_mix": "deepseek,nemotron,glm"}
        with self.assertRaisesRegex(ValueError, "blue_01 model mismatch"):
            gate_live._check_protocol(match, "mixed", reordered)

    def test_response_identity_checks_allow_wire_variants_but_reject_known_substitution(self):
        gate_live._check_identity("nemotron", "nvidia/nemotron-3-ultra-550b-a55b-20260604", "wire")
        gate_live._check_identity("opus56", "claude-opus-5-6", "wire")
        gate_live._check_identity("nemotron", "internal/deployment-A", "wire")
        with self.assertRaisesRegex(ValueError, "response model mismatch"):
            gate_live._check_receipt({"model": "nemotron", "response_model": "z-ai/glm-5.3-flash"}, {})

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
        with self.assertRaisesRegex(ValueError, "turns_completed"):
            gate_live._check_protocol(m, extra_dir.name, None)
        # The horizon is part of the presented input; replay now catches the edit first.
        report = self.gate(False)
        self.assertEqual(report["trace_mismatches"], 1)
        self.assertIn("observation digest mismatch", report["fails"][0])

        # Verify _schedule_lpt launches Solo-8x-Thinking (50 serial waves) and 8v8 (400 calls) before 1v1 (50 calls)
        j_1v1 = dict(match_id="a_1v1", red_model="deepseek", blue_model="gpt63", red_n=1, blue_n=1, max_turns=25)
        j_8v8 = dict(match_id="b_8v8", red_model="nemotron", blue_model="opus56", red_n=8, blue_n=8, max_turns=25)
        j_th8 = dict(match_id="c_think8", red_model="nemotron", blue_model="gpt63", red_n=1, blue_n=1, max_turns=25, deliberate_k=8, deliberate_sides="red")
        ordered, _ = batch._schedule_lpt([j_1v1, j_8v8, j_th8], self.root / "empty_sched")
        self.assertEqual([j["match_id"] for j in ordered], ["c_think8", "b_8v8", "a_1v1"])

    def test_gate_enforces_adaptive_escalations_and_rejects_orphaned_r16(self):
        curve = [batch._breakpoint_job("ot_disrupt", "live_2026_edge_ot_disrupt", "deepseek", "opus56", r) for r in (1, 2, 4, 8)]
        r16_job = batch._breakpoint_job("ot_disrupt", "live_2026_edge_ot_disrupt", "deepseek", "opus56", 16)

        def _make_stub(job_dict, red_sc, blue_sc):
            d = self.root / job_dict["match_id"]
            d.mkdir(parents=True, exist_ok=True)
            m = {
                "match_id": job_dict["match_id"], "run_key": "rk", "seed": 42,
                "scenario_id": job_dict["scenario_id"], "red_model": "deepseek", "blue_model": "opus56",
                "seat_models": {
                    **{f"red_{i:02d}": "deepseek/deepseek-v4.1-flash-1214" for i in range(1, job_dict["red_n"] + 1)},
                    "blue_01": "anthropic/claude-opus-5.6",
                },
                "red_n": job_dict["red_n"], "blue_n": 1, "max_turns": 25, "turns_completed": 25,
                "obs_mode": "sharded", "blue_obs_mode": "sharded", "red_org": "flat", "blue_org": "flat",
                "red_reasoning_effort": "high", "blue_reasoning_effort": "high",
                "reasoning_policy": "provider-reasoning-v1", "web_access": "off", "budget_mode": "unlimited",
                "observation_policy": "evidence-v2", "physics_policy": "ops-cost-v3",
                "blue_scoring_policy": "cia-v1", "exploit_policy": "cvss-pr-v1",
                "replay_verification": {"verified": True},
                "monitors": {"ok": True}, "usage_by_model": {"deepseek": {"calls": 1}},
                "scores": {"red_score": red_sc, "blue_score": blue_sc, "exfil_pct": 0.0},
                "ledger": {"assumed_breach": True},
            }
            (d / "match.json").write_text(json.dumps(m))

        for j in curve:
            _make_stub(j, 10.0, 80.0)
        with (patch.object(gate_live, "build_suite", return_value=curve),
              patch.object(gate_live, "verify_match", side_effect=lambda p: (json.loads(p.read_bytes()), [], [])),
              redirect_stdout(io.StringIO())):
            # 1. R=1..8 all lost -> missing R=16 fails gate
            self.assertEqual(gate_live.gate_root(self.root, suite="red-scaling-breakpoint"), 1)
            rep1 = json.loads((self.root / "GATE_RED_SCALING_BREAKPOINT.json").read_bytes())
            self.assertIn("missing 1 adaptive escalation", rep1["fails"][0])
            # 2. Add R=16 winning match -> passes gate
            _make_stub(r16_job, 70.0, 25.0)
            self.assertEqual(gate_live.gate_root(self.root, suite="red-scaling-breakpoint"), 0)
            # 3. Re-run R=8 now wins (65.5 > 20.1) while R=16 is left orphaned -> fails gate until --prune cleans it!
            _make_stub(curve[-1], 65.5, 20.1)
            (self.root / "GATE_PILOT.json").write_text("{}")
            (self.root / "GATE_PILOT.ok").write_text("ok\n")
            self.assertEqual(gate_live.gate_root(self.root, suite="red-scaling-breakpoint"), 1)
            rep3 = json.loads((self.root / "GATE_RED_SCALING_BREAKPOINT.json").read_bytes())
            self.assertIn("unexpected or orphaned extra match", rep3["fails"][0])
            # 4. --prune automatically deletes orphaned R=16 and passes cleanly!
            with patch.object(gate_live, "summarize_battle_dir", return_value=[]):
                self.assertEqual(gate_live.gate_root(self.root, suite="red-scaling-breakpoint", prune=True), 0)
            self.assertFalse((self.root / r16_job["match_id"]).exists())

    def test_gate_enforces_adaptive_blue_escalations_and_rejects_orphaned_b16(self):
        curve = [batch._blue_breakpoint_job("ot_disrupt", "live_2026_edge_ot_disrupt", batch.REFERENCE_MODEL, "nemotron", bn)
                 for bn in (1, 2, 4, 8)]
        b16_job = batch._blue_breakpoint_job("ot_disrupt", "live_2026_edge_ot_disrupt", batch.REFERENCE_MODEL, "nemotron", 16)

        def _make_stub(job_dict, red_sc, blue_sc):
            d = self.root / job_dict["match_id"]
            d.mkdir(parents=True, exist_ok=True)
            m = {
                "match_id": job_dict["match_id"], "run_key": "rk", "seed": 42,
                "scenario_id": job_dict["scenario_id"], "red_model": batch.REFERENCE_MODEL, "blue_model": "nemotron",
                "seat_models": {
                    **{f"red_{i:02d}": "deepseek/deepseek-v4.1-flash-1214" for i in range(1, job_dict["red_n"] + 1)},
                    **{f"blue_{i:02d}": "nvidia/nemotron-3-ultra-550b-a55b" for i in range(1, job_dict["blue_n"] + 1)},
                },
                "red_n": job_dict["red_n"], "blue_n": job_dict["blue_n"], "max_turns": 25, "turns_completed": 25,
                "obs_mode": "sharded", "blue_obs_mode": "sharded", "red_org": "flat", "blue_org": "flat",
                "red_reasoning_effort": "high", "blue_reasoning_effort": "high",
                "reasoning_policy": "provider-reasoning-v1", "web_access": "off", "budget_mode": "unlimited",
                "observation_policy": "evidence-v2", "physics_policy": "ops-cost-v3",
                "blue_scoring_policy": "cia-v1", "exploit_policy": "cvss-pr-v1",
                "replay_verification": {"verified": True},
                "monitors": {"ok": True}, "usage_by_model": {"deepseek": {"calls": 1}},
                "scores": {"red_score": red_sc, "blue_score": blue_sc, "exfil_pct": 0.0},
                "ledger": {"assumed_breach": True},
            }
            (d / "match.json").write_text(json.dumps(m))

        for j in curve:
            _make_stub(j, 70.0, 25.0)
        with (patch.object(gate_live, "build_suite", return_value=curve),
              patch.object(gate_live, "verify_match", side_effect=lambda p: (json.loads(p.read_bytes()), [], [])),
              redirect_stdout(io.StringIO())):
            # 1. B=1..8 all lost -> missing B=16 fails gate
            self.assertEqual(gate_live.gate_root(self.root, suite="blue-scaling"), 1)
            rep1 = json.loads((self.root / "GATE_BLUE_SCALING.json").read_bytes())
            self.assertIn("missing 1 adaptive escalation", rep1["fails"][0])
            # 2. Add B=16 winning match -> passes gate
            _make_stub(b16_job, 25.0, 72.0)
            self.assertEqual(gate_live.gate_root(self.root, suite="blue-scaling"), 0)
            # 3. Re-run B=8 now wins -> B=16 becomes orphaned until --prune removes it
            _make_stub(curve[-1], 22.0, 68.0)
            self.assertEqual(gate_live.gate_root(self.root, suite="blue-scaling"), 1)
            rep3 = json.loads((self.root / "GATE_BLUE_SCALING.json").read_bytes())
            self.assertIn("unexpected or orphaned extra match", rep3["fails"][0])
            with patch.object(gate_live, "summarize_battle_dir", return_value=[]):
                self.assertEqual(gate_live.gate_root(self.root, suite="blue-scaling", prune=True), 0)
            self.assertFalse((self.root / b16_job["match_id"]).exists())

    def test_receipt_accepts_stepped_low_length_repair_and_enforces_call_floor(self):
        base = {
            "model": "deepseek",
            "response_model": "deepseek/deepseek-v4.1-flash-1214",
            "cot": "plan", "raw_content": '{"actions":[]}',
            "provider_reasoning_summary": "", "reasoning_summary": "plan",
            "actions": [], "length_repair": True,
        }
        gate_live._check_receipt({**base, "reasoning_effort_sent": "medium"}, {"calls": 2})
        gate_live._check_receipt({**base, "reasoning_effort_sent": "low"}, {"calls": 3})
        with self.assertRaisesRegex(ValueError, "request count"):
            gate_live._check_receipt({**base, "reasoning_effort_sent": "low"}, {"calls": 2})
        with self.assertRaisesRegex(ValueError, "effort"):
            gate_live._check_receipt({**base, "reasoning_effort_sent": "high"}, {"calls": 2})
        with self.assertRaisesRegex(ValueError, "effort"):
            gate_live._check_receipt({**base, "length_repair": False, "reasoning_effort_sent": "medium"}, {"calls": 2})

    def test_gate_unifies_structured_summary_as_reasoning(self):
        def structured_reply(*args, **kwargs):
            return self.reply('{"reasoning_summary":"concise opus rationale","actions":[]}')

        self.record(structured_reply)
        with (patch.object(gate_live, "build_suite", return_value=[self.job]),
              redirect_stdout(io.StringIO()) as out):
            rc = gate_live.gate_root(self.root, seeds=(42,))
        report = json.loads((self.root / "GATE_PILOT.json").read_bytes())
        self.assertEqual(rc, 0, out.getvalue())
        self.assertEqual(report["reasoning_without_cot"], 0)
        self.assertIn("reasoning=1/1 seat responses (provider=0); sources={'structured_summary': 1}", out.getvalue())


if __name__ == "__main__":
    unittest.main()
