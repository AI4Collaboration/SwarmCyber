"""Exercise scoped cleanup only on disposable, offline result trees."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts import gate_live
from swarmcyber.battle import batch, runner
from swarmcyber.llm_client import LLMClient

REPLY = {"choices": [{"message": {"content": '{"actions":[]}'}, "finish_reason": "stop"}]}


def snapshot(root: Path) -> dict[Path, bytes]:
    return {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}


@patch.object(batch, "DEFAULT_MAX_TURNS", 1)
class ScopedPruneTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "results"
        self.client = LLMClient(api_key="mock", base_url="https://offline.invalid/v1", max_retries=0)
        self.addCleanup(self.client.close)
        self.client._post_raw = lambda *a, **k: (200, {}, json.dumps(REPLY))

    def record(self, job, seed=42, folder=None):
        args = batch._apply_seed(job, seed).copy()
        out = (folder or self.root) / args.pop("match_id")
        runner.run_battle_match(**args, out_dir=out, client=self.client, verbose=False)
        return out

    def test_narrower_selection_preserves_all_six_verified_matches_and_wider_gate(self):
        for seed in (42, 101):
            for job in batch.build_suite("smoke"):
                self.record(job, seed, self.root / "smoke")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(gate_live.gate_root(self.root, suite="smoke", seeds=(42, 101)), 0)
        before = snapshot(self.root)
        with patch.object(LLMClient, "chat", side_effect=AssertionError), redirect_stdout(io.StringIO()):
            self.assertEqual(gate_live.gate_root(self.root, suite="smoke", seeds=(42,), prune=True), 0)
        self.assertEqual(len(list(self.root.rglob("match.json"))), 6)
        self.assertEqual({p: p.read_bytes() for p in before}, before)
        report = json.loads((self.root / "GATE_SMOKE_S42.json").read_bytes())
        self.assertEqual((report["expected"], report["found"], report["pruned"]), (3, 3, []))
        self.assertEqual(len(report["out_of_scope"]), 3)
        self.assertTrue(all(p.endswith("__s101") for p in report["out_of_scope"]))

    def curve(self):
        self.jobs = {n: batch._breakpoint_job(*batch.REP3[0], "deepseek", "opus56", n)
                     for n in batch.BASE_LADDER + batch.EXPAND_LADDER}
        return {n: self.record(job) for n, job in self.jobs.items()}

    def prune_curve(self, *, required=(), success=True):
        base = [self.jobs[n] for n in batch.BASE_LADDER]
        with (patch.object(gate_live, "build_suite", return_value=base),
              patch.object(gate_live, "should_escalate_breakpoint",
                           side_effect=lambda prior, n, **kw: (n in required, "fixture")),
              patch.object(LLMClient, "chat", side_effect=AssertionError),
              redirect_stdout(io.StringIO()) as log):
            rc = gate_live.gate_root(self.root, suite="red-scaling-breakpoint", prune=True)
        self.assertEqual(rc, 0 if success else 1, log.getvalue())
        return json.loads((self.root / "GATE_RED_SCALING_BREAKPOINT.json").read_bytes())

    def test_mixed_root_removes_only_proven_orphans_and_keeps_user_files(self):
        dirs = self.curve()
        other = self.record(self.jobs[16], seed=101)
        unknown = self.root / "other-suite" / dirs[16].name
        unknown.mkdir(parents=True)
        (unknown / "match.json").write_text("not a live record")
        nested = dirs[32] / "archive"
        nested.mkdir()
        (nested / "match.json").write_text("{}")
        note = dirs[32] / "notes.txt"
        note.write_text("manual review")
        for name in ("GATE_PILOT.ok", "GATE_PILOT.json", "shared_matches.custom.json",
                     "run_manifest.json", "battle_summary.json", "battle_summary.csv"):
            (self.root / name).write_text("not owned by this selection")
        protected = {p: data for p, data in snapshot(self.root).items()
                     if p.parent not in (dirs[16], dirs[32]) or p == note}
        report = self.prune_curve()
        self.assertEqual(set(report["pruned"]), {dirs[16].name, dirs[32].name})
        self.assertEqual(report["found"], len(batch.BASE_LADDER))
        self.assertEqual(report["extra"], [])
        self.assertFalse(report["summaries_refreshed"])
        sources = report["reasoning_sources_by_model"]
        self.assertEqual(sum(sum(counts.values()) for counts in sources.values()), sum(n + 1 for n in batch.BASE_LADDER))
        self.assertIn(other.name, report["out_of_scope"])
        self.assertFalse(dirs[16].exists())
        self.assertFalse((dirs[32] / "match.json").exists())
        self.assertEqual(self.prune_curve()["pruned"], [])
        self.assertEqual({p: p.read_bytes() for p in protected}, protected)

    def test_keep_required_wave_and_refresh_only_the_remaining_records(self):
        dirs = self.curve()
        batch.summarize_battle_dir(self.root)
        manifest = self.root / "run_manifest.json"
        manifest.write_text(json.dumps({
            "suite": "red-scaling-breakpoint", "seeds": [42], "matches_in_root": len(dirs),
            "policies": {"observation_policy": gate_live.OBSERVATION_POLICY},
        }))
        self.assertEqual(self.prune_curve(required=(16, 32))["pruned"], [])
        report = self.prune_curve(required=(16,))
        self.assertEqual(report["pruned"], [dirs[32].name])
        self.assertEqual(report["extra"], [dirs[16].name])
        self.assertTrue(report["summaries_refreshed"])
        summary = json.loads((self.root / "battle_summary.json").read_bytes())
        self.assertEqual({row["match_id"] for row in summary}, {p.name for n, p in dirs.items() if n != 32})
        self.assertEqual(json.loads(manifest.read_bytes())["matches_in_root"], len(batch.BASE_LADDER) + 1)
        self.assertEqual(self.prune_curve(required=(16,))["pruned"], [])

    def test_foreign_aggregates_survive_even_without_other_match_folders(self):
        dirs = self.curve()
        summary = self.root / "battle_summary.json"
        original = json.dumps([{"match_id": dirs[8].name, "seed": 777,
                                "observation_policy": gate_live.OBSERVATION_POLICY}])
        summary.write_text(original)
        report = self.prune_curve()
        self.assertEqual(len(report["pruned"]), 2)
        self.assertFalse(report["summaries_refreshed"])
        self.assertEqual(summary.read_text(), original)
        self.assertFalse((self.root / "battle_summary.csv").exists())

    def test_replayable_candidate_with_wrong_provider_receipts_is_kept(self):
        job = batch._breakpoint_job(*batch.REP3[0], "deepseek", "opus56", 32)
        payload = {**REPLY, "model": "z-ai/glm-5.3-flash"}
        with patch.object(self.client, "_post_raw", return_value=(200, {}, json.dumps(payload))):
            self.record(job)
        dirs = self.curve()
        before = snapshot(self.root)
        report = self.prune_curve(success=False)
        self.assertIn("response model mismatch", report["fails"][0])
        self.assertEqual(report["pruned"], [])
        self.assertEqual({p: p.read_bytes() for p in before}, before)
        (dirs[32] / gate_live.TRACE_FILE).write_bytes(b"")
        report = self.prune_curve(success=False)
        self.assertEqual((report["verify_rc"], report["trace_mismatches"], report["pruned"]), (1, 1, []))

    def test_missing_or_corrupt_predecessor_never_authorizes_deletion(self):
        dirs = self.curve()
        (dirs[16] / "match.json").unlink()
        before = snapshot(dirs[32])
        report = self.prune_curve(required=(16,), success=False)
        self.assertIn("missing 1 adaptive", report["fails"][0])
        self.assertEqual(snapshot(dirs[32]), before)
        (dirs[8] / "turn-01.json").write_text("{")
        self.assertEqual(self.prune_curve(success=False)["pruned"], [])
        self.assertEqual(snapshot(dirs[32]), before)

    def test_all_candidates_must_be_intact_and_unambiguous_before_any_unlink(self):
        dirs = self.curve()
        pending = dirs[32] / "pending-turn-01.json"
        pending.write_text("{}")
        self.assertEqual(self.prune_curve(success=False)["pruned"], [])
        pending.unlink()
        duplicate = self.root / "red-scaling-breakpoint" / dirs[32].name
        duplicate.mkdir(parents=True)
        copy = duplicate / "match.json"
        copy.write_bytes((dirs[32] / "match.json").read_bytes())
        self.assertIn("duplicate match ID", self.prune_curve(success=False)["fails"][0])
        copy.unlink()
        (dirs[32] / "match.json").write_bytes((dirs[16] / "match.json").read_bytes())
        before = snapshot(dirs[16])
        self.assertEqual(self.prune_curve(success=False)["pruned"], [])
        self.assertEqual(snapshot(dirs[16]), before)

    def test_changed_predecessor_preserves_both_candidates(self):
        dirs = self.curve()
        verify = gate_live.verify_match

        def changed(path):
            result = verify(path)
            if path.parent == dirs[32]:
                base.write_bytes(base.read_bytes() + b"\n")
            return result

        for name in ("match.json", "turn-01.json", gate_live.INPUT_FILE, gate_live.TRACE_FILE):
            with self.subTest(name=name), patch.object(gate_live, "verify_match", side_effect=changed):
                base = dirs[batch.BASE_LADDER[0]] / name
                original = base.read_bytes()
                self.assertIn("changed during verification", self.prune_curve(success=False)["fails"][0])
                base.write_bytes(original)
                for n in (16, 32):
                    self.assertTrue((dirs[n] / "match.json").exists())

    def test_symlinked_checkpoint_is_never_a_prune_target(self):
        dirs = self.curve()
        checkpoint = dirs[32] / "turn-01.json"
        original = checkpoint.read_bytes()
        external = self.root / "external.json"
        checkpoint.rename(external)
        checkpoint.symlink_to(external)
        report = self.prune_curve(success=False)
        self.assertIn("not a regular record", report["fails"][0])
        self.assertTrue(checkpoint.is_symlink())
        self.assertEqual(external.read_bytes(), original)
        self.assertTrue((dirs[16] / "match.json").is_file())

    def test_pilot_single_anchor_does_not_own_full_suite_followups(self):
        pilot = {job["match_id"]: job for job in batch.build_suite("pilot") if not job["match_id"].startswith("bscale_oss__")}
        full = {job["match_id"]: job for job in batch.build_suite("all") if not job["match_id"].startswith("bscale_oss__")}
        pilot_candidates = gate_live._expected_adaptive_jobs(pilot, None, (42,), linked_blue=True, pilot_mode=True)
        full_candidates = gate_live._expected_adaptive_jobs(full, None, (42,), linked_blue=True, pilot_mode=False)
        pilot_red = {m for m in pilot_candidates if m.startswith("rscale_")}
        full_red = {m for m in full_candidates if m.startswith("rscale_")}
        pilot_blue = {m for m in pilot_candidates if m.startswith("bscale_")}
        full_blue = {m for m in full_candidates if m.startswith("bscale_")}
        self.assertEqual((len(pilot_red), len(full_red)), (6, 108))
        self.assertTrue(all(pilot_candidates[m]["blue_n"] in (2, 8) for m in pilot_blue))
        self.assertLess(pilot_candidates.keys(), full_candidates.keys())
        self.assertEqual({job["scenario_id"] for job in pilot_candidates.values()}, batch.PILOT_SCENARIOS)
        self.assertEqual(len(full_blue), 9 * 3 * 5 * 5)

    def test_scoped_prune_cleans_obsolete_blue_b16_without_touching_other_seeds(self):
        jobs = {n: batch._blue_breakpoint_job(*batch.REP3[0], batch.REFERENCE_MODEL, "nemotron", n)
                for n in batch.BASE_LADDER + batch.EXPAND_LADDER}
        dirs = {n: self.record(job) for n, job in jobs.items()}
        other = self.record(jobs[16], seed=101)
        base = [jobs[n] for n in batch.BASE_LADDER]
        with (patch.object(gate_live, "build_suite", return_value=base),
              patch.object(gate_live, "should_escalate_blue_breakpoint", return_value=(False, "fixture")),
              patch.object(LLMClient, "chat", side_effect=AssertionError),
              redirect_stdout(io.StringIO()) as log):
            rc = gate_live.gate_root(self.root, suite="blue-scaling", prune=True)
        self.assertEqual(rc, 0, log.getvalue())
        report = json.loads((self.root / "GATE_BLUE_SCALING.json").read_bytes())
        self.assertEqual(set(report["pruned"]), {dirs[16].name, dirs[32].name})
        self.assertIn(other.name, report["out_of_scope"])
        self.assertTrue((other / "match.json").is_file())
        self.assertFalse(dirs[16].exists())
        self.assertFalse(dirs[32].exists())
