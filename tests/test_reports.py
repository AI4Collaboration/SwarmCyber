"""Check incremental reports against the same inputs recomputed from scratch."""

import csv
import io
import json
import math
import os
import random
import statistics
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts import analyze
from swarmcyber import report_cache
from swarmcyber.battle.observations import OBSERVATION_POLICY
from swarmcyber.battle.reports import check_summary, decode_summary
from swarmcyber.battle.runner import run_battle_match, summarize_battle_dir


class TestReports(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "results"
        self.cache = Path(tmp.name) / "cache"
        env = patch.dict(os.environ, XDG_CACHE_HOME=str(self.cache))
        env.start()
        self.addCleanup(env.stop)

    def write_match(self, name, score):
        path = self.root / "suite" / name / "match.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "scores": {"red_score": score, "blue_score": 9},
            "replay_verification": {"verified": True},
            "ledger": {"action_log": [
                {"side": "blue", "actor": str(i % 4), "type": str(i % 3)} for i in range(14)
            ]},
            "log": "omit-this-from-cache",
        }))
        return path

    def capture(self, mode=analyze.mode_summary, **kwargs):
        output = io.StringIO()
        with redirect_stdout(output):
            mode(self.root, **kwargs)
        return output.getvalue()

    def test_change_add_delete_replace_and_refresh(self):
        a = self.write_match("a", 1)
        b = self.write_match("b", 3)
        initial = self.capture()
        self.assertIn("Red=  2.0", initial)
        with patch.object(analyze, "decode_summary", wraps=decode_summary) as load:
            self.assertEqual(self.capture(), initial)
            load.assert_not_called()
            before = a.stat()
            self.write_match("a", 7)
            os.utime(a, ns=(before.st_atime_ns, before.st_mtime_ns))
            self.assertIn("Red=  5.0", self.capture())
            self.assertEqual(load.call_count, 1)
            b.unlink()
            self.assertIn("Red=  7.0", self.capture())
            self.assertEqual(load.call_count, 1)
            # A newly created subdirectory and an atomic replacement.
            self.write_match("new", 3)
            self.assertIn("Red=  5.0", self.capture())
            self.assertEqual(load.call_count, 2)
            b.write_text(a.read_text().replace('"red_score": 7', '"red_score": 1'))
            b.replace(a)
            current = self.capture()
            self.assertEqual(current, initial)
            self.assertEqual(load.call_count, 3)
            self.assertEqual(self.capture(refresh=True), current)
            self.assertEqual(load.call_count, 5)
        self.assertNotIn(b"omit-this-from-cache", next(self.cache.rglob("*.cache")).read_bytes())

    def test_broken_index_and_unwritable_cache_do_not_mask_source_errors(self):
        path = self.write_match("a", 2)
        initial = self.capture()
        index = next(self.cache.rglob("*.cache"))
        index.write_bytes(b"corrupt")
        with patch("swarmcyber.report_cache._write_index", side_effect=PermissionError):
            self.assertEqual(self.capture(), initial)
        self.assertEqual(self.capture(), initial)
        path.write_bytes(b"{")
        with self.assertRaises(json.JSONDecodeError):
            self.capture()

    def test_large_summary_validates_and_discards_unrelated_nested_values(self):
        scores = {"red_score": 23.5, "blue_score": 66, "nested": {"name": "α", "values": [4, 5]}}
        log = [{"actor": "test", "body": '引号 " }], "scores":{}' * 50}] * 500
        record = {"ledger": {"action_log": log, "scores": scores, "team_messages": {"blue": log}},
                  "notes": {"quoted": "}]\\\n"}, "scores": scores, "replay_verification": {"verified": True}}
        for indent in (None, 2):
            text = json.dumps(record, indent=indent, ensure_ascii=False)
            self.assertGreater(len(text), 256 * 1024)
            reduced = decode_summary(text)
            self.assertEqual(analyze._scores(reduced), analyze._scores(record))
            self.assertNotIn("action_log", reduced["ledger"])
            self.assertNotIn("notes", reduced)
            reduced["ledger"]["scores"]["nested"]["values"].append(6)
            with self.assertRaisesRegex(ValueError, "scores"):
                check_summary(reduced)
        for invalid in (text + "x", text[:-1], text.replace('"actor":', '"actor": NaN,', 1)):
            with self.assertRaises(json.JSONDecodeError):
                decode_summary(invalid)

    def test_large_recent_files_still_recheck_contents_on_coarse_timestamps(self):
        path = self.write_match("large", 1)
        original = json.loads(path.read_bytes())
        original["padding"] = "p" * 600_000
        with (patch.object(report_cache, "_stamp", return_value="same"),
              patch.object(report_cache.time, "time_ns", return_value=1),
              patch.object(analyze, "decode_summary", wraps=decode_summary) as decode):
            path.write_text(json.dumps(original))
            initial = self.capture()
            self.assertEqual(initial, self.capture())
            self.assertEqual(decode.call_count, 1)
            original["scores"]["red_score"] = 7
            path.write_text(json.dumps(original))
            self.assertIn("Red=  7.0", self.capture())
            self.assertEqual(decode.call_count, 2)

    def test_short_read_and_imported_encodings(self):
        a = self.write_match("a", 2)
        self.write_match("b", 4)
        a.write_bytes(a.read_text().encode("utf-16"))
        read = os.read
        with patch.object(report_cache.os, "read", side_effect=lambda fd, size: read(fd, min(size, 7))):
            self.assertIn("Red=  3.0", self.capture())

    def test_directory_index_preserves_path_order_and_detects_same_size_tree_changes(self):
        for name in ("z", "a", "a/2", "a/z", "a/1", "a-b"):
            self.write_match(name, 3)

        def paths():
            report = report_cache.MatchReport(self.root, "tree")
            names = [Path(p) for p, _ in report.rows(analyze._scores)]
            report.save()
            self.assertEqual(names, sorted(self.root.rglob("match.json")))
            return names

        with patch.object(report_cache.time, "time_ns", return_value=10**20):
            first = paths()
            with patch.object(report_cache.os, "scandir", side_effect=AssertionError("rescanned directory")):
                report = report_cache.MatchReport(self.root, "tree")
                self.assertEqual([Path(p) for p, _ in report.rows(analyze._scores)], first)
            (self.root / "suite" / "z").rename(self.root / "suite" / "b")
            os.utime(self.root / "suite", (1, 1))  # ensure a changed stamp even on coarse filesystems
            self.assertNotEqual(first, paths())

    def test_independent_views_and_incremental_statistics(self):
        self.write_match("a", 1)
        self.write_match("b", 2)
        self.capture()
        with patch.object(analyze, "_mi_z", wraps=analyze._mi_z) as test:
            first = self.capture(analyze.mode_symmetry)
            self.assertEqual(test.call_count, 2)
            self.assertEqual(first, self.capture(analyze.mode_symmetry))
            self.assertEqual(test.call_count, 2)
            self.write_match("a", 5)
            self.assertEqual(first, self.capture(analyze.mode_symmetry))
            self.assertEqual(test.call_count, 3)

    def test_summary_does_not_average_unverified_results(self):
        verified = self.write_match("verified", 6)
        other = self.write_match("unverified", 80)
        data = json.loads(other.read_bytes())
        data["replay_verification"]["verified"] = False
        other.write_text(json.dumps(data))
        text = self.capture()
        self.assertIn("n=  2 (ver=  1)", text)
        self.assertIn("Red=  6.0", text)
        verified.unlink()
        self.assertIn("N/A", self.capture())

    def test_summary_does_not_pool_different_policy_tuples(self):
        for i, phys in enumerate(("ops-cost-v3", "custom-phys")):
            path = self.write_match(str(i), i)
            record = json.loads(path.read_bytes())
            record["budget_mode"] = record["ledger"]["budget_mode"] = "unlimited"
            record["observation_policy"] = record["ledger"]["observation_policy"] = OBSERVATION_POLICY
            record["physics_policy"] = record["ledger"]["physics_policy"] = phys
            if i == 1:
                record["padding"] = "x" * 300_000
            path.write_text(json.dumps(record))
        initial = self.capture()
        self.assertEqual(initial, self.capture())
        self.assertEqual(initial.count("n=  1"), 2)
        for phys in ("ops-cost-v3", "custom-phys"):
            self.assertIn(f"suite [unlimited, {OBSERVATION_POLICY}, {phys}]", initial)
        del record["ledger"]["observation_policy"]
        with self.assertRaisesRegex(ValueError, "observation_policy"):
            check_summary(decode_summary(json.dumps(record)))
        record["ledger"]["observation_policy"] = OBSERVATION_POLICY
        record["physics_policy"] = "mismatch"
        with self.assertRaisesRegex(ValueError, "physics_policy"):
            check_summary(record)

    def test_audit_counts_requests_not_local_outputs_and_reuses_unchanged_rows(self):
        directory = self.root / "suite" / "a"
        directory.mkdir(parents=True)
        turn = directory / "turn-01.json"
        turn.write_text(json.dumps({"seat_outputs": {
            "one": {"usage": {"calls": 3}},
            "two": {"model": "scripted", "usage": {}},
            "three": {"budget_exhausted": True, "usage": {}},
        }}))
        discussion = directory / "discuss-01.json"
        discussion.write_text(json.dumps({"seat_outputs": {"old": {"usage": {"total_tokens": 5}}}}))
        for ignored in ("pending-turn-02.json", "turn-03.json.tmp", "turn-notes.json", "match.json"):
            (directory / ignored).write_text("not a checkpoint")
        with patch.object(analyze, "_audit_counts", wraps=analyze._audit_counts) as project:
            initial = self.capture(analyze.mode_audit)
            self.assertIn("4 LLM calls | 2 responses | 0 errors", initial)
            self.assertEqual(self.capture(analyze.mode_audit), initial)
            self.assertEqual(project.call_count, 2)
            discussion.write_text(json.dumps({"seat_outputs": {
                "old": {"error": "not-for-cache", "usage": {"calls": 2}},
            }}))
            current = self.capture(analyze.mode_audit)
            self.assertIn("5 LLM calls | 2 responses | 1 errors (50.0000%)", current)
            self.assertIn("not-for-cache", current)
            self.assertEqual(project.call_count, 3)
            self.assertEqual(self.capture(analyze.mode_audit, refresh=True), current)
            self.assertEqual(project.call_count, 5)
        self.assertNotIn(b"not-for-cache", next(self.cache.rglob("*.cache")).read_bytes())
        discussion.unlink()
        self.assertIn("3 LLM calls", self.capture(analyze.mode_audit))
        turn.write_text(json.dumps({"seat_outputs": {
            "one": {"usage": {"calls": 1, "prompt_tokens": 1000, "cached_tokens": 800}},
        }}))
        self.assertIn("cache=80.0% (800/1,000 tok)", self.capture(analyze.mode_audit))
        turn.write_text(json.dumps({"seat_outputs": {"local": {"model": "scripted", "usage": {}}}}))
        self.assertIn("0 LLM calls", self.capture(analyze.mode_audit))

    def test_repeated_errors_only_read_examples_for_the_top_ten(self):
        self.root.mkdir()
        for n in range(60):
            (self.root / f"turn-{n:02}.json").write_text(json.dumps({"seat_outputs": {
                "one": {"error": f"not-cached-{n % 12}", "usage": {"calls": 2}}}}))
        first = self.capture(analyze.mode_audit)
        self.assertIn("120 LLM calls | 60 responses | 60 errors", first)
        self.assertEqual(first.count("not-cached"), 10)
        self.assertNotIn(b"not-cached", next(self.cache.rglob("*.cache")).read_bytes())
        with patch("scripts.analyze.open", wraps=open, create=True) as details:
            self.assertEqual(first, self.capture(analyze.mode_audit))
            self.assertEqual(details.call_count, 10)

    def test_small_projections_and_warm_rechecks_stay_in_process(self):
        for i in range(20):
            self.write_match(str(i), i)
        self.capture(analyze.mode_symmetry)
        with patch("concurrent.futures.ProcessPoolExecutor", side_effect=AssertionError("spawned")):
            self.capture(workers=4)
            self.capture(analyze.mode_symmetry, workers=4)

    def test_shuffles_match_every_seeded_draw_including_power_of_two_boundaries(self):
        for n in (4, 7, 8, 9, 31, 32, 127, 128, 255, 256, 257, 4096, 4097):
            expected = list(range(n))
            rng = random.Random(41)
            for actual in analyze._shuffles(expected.copy(), 12, 41):
                rng.shuffle(expected)
                self.assertEqual(actual, expected)

    def test_interleaved_lengths_share_permutations_without_reordering_outputs(self):
        rng = random.Random(123)
        expected = []
        for i in range(24):
            path = self.write_match(f"row{i:02d}", i)
            record = json.loads(path.read_bytes())
            log = record["ledger"]["action_log"] = []
            for side in ("red", "blue"):
                n = 20 + i % 8
                x = [str(j % 5) for j in range(n)]
                y = [str(rng.randrange(5)) for j in range(n)]
                log.extend(dict(side=side, actor=a, type=b) for a, b in zip(x, y, strict=True))
                expected.append((f"row{i:02d}", side, f"{analyze._mi_z(x, y):+5.2f}".strip()))
            path.write_text(json.dumps(record))
        analyze._orders.cache_clear()
        self.addCleanup(analyze._orders.cache_clear)
        first = self.capture(analyze.mode_symmetry)
        info = analyze._orders.cache_info()
        self.assertEqual((info.misses, info.hits), (8, 40))
        lines = first.splitlines()
        self.assertEqual(len(lines), len(expected))
        for line, (name, side, z) in zip(lines, expected, strict=True):
            self.assertTrue(line.startswith("  " + name))
            self.assertIn(side, line)
            self.assertTrue(line.rstrip().endswith(z))
        self.assertEqual(self.capture(analyze.mode_symmetry), first)
        self.assertEqual(analyze._orders.cache_info(), info)

    def test_permutation_z_matches_reference_for_dense_sparse_and_long_samples(self):
        def reference(a, b, seed, draws):
            n, x, y = len(a), Counter(a), Counter(b)

            def mi(values):
                return sum(count / n * math.log2(count * n / (x[i] * y[j]))
                           for (i, j), count in Counter(zip(a, values, strict=True)).items())

            rng = random.Random(seed)
            sample = b.copy()
            null = []
            for _ in range(draws):
                rng.shuffle(sample)
                null.append(mi(sample))
            sd = statistics.stdev(null)
            return (mi(b) - statistics.mean(null)) / sd if sd > 1e-9 else 0.0

        rng = random.Random(93)
        for n, k, m, draws in ((10, 3, 2, 400), (64, 31, 20, 40), (256, 5, 6, 80), (256, 16, 16, 50),
                               (257, 9, 5, 60), (32, 5, 4, 401), (12, 12, 3, 10)):
            a = [str(i % k) for i in range(n)]
            b = [str(rng.randrange(m)) for _ in range(n)]
            for seed in (23, 42):
                with self.subTest(n=n, seed=seed):
                    self.assertAlmostEqual(analyze._mi_z(a, b, draws, seed), reference(a, b, seed, draws), places=10)

    def test_export_refreshes_missing_or_modified_files(self):
        path = self.root / "a" / "match.json"
        run_battle_match(scenario_id="it_exfil_pii", out_dir=path.parent, max_turns=1,
                         red_model="scripted", blue_model="scripted", red_n=1, blue_n=1, verbose=False)
        rows = summarize_battle_dir(self.root)
        csv = self.root / "battle_summary.csv"
        summary = self.root / "battle_summary.json"
        expected = csv.read_bytes(), summary.read_bytes()
        with patch.object(report_cache, "_decode_json", side_effect=AssertionError("reparsed match")):
            before = csv.stat().st_ino, summary.stat().st_ino
            self.assertEqual(rows, summarize_battle_dir(self.root))
            self.assertEqual(before, (csv.stat().st_ino, summary.stat().st_ino))
            csv.unlink()
            summary.write_bytes(b"incorrect")
            self.assertEqual(rows, summarize_battle_dir(self.root))
            self.assertEqual(expected, (csv.read_bytes(), summary.read_bytes()))
        path.unlink()
        self.assertEqual(summarize_battle_dir(self.root), [])
        self.assertEqual(json.loads(summary.read_bytes()), [])

    def test_chunked_exports_and_paged_cache_rebuild_after_corruption(self):
        for i in range(257):
            self.write_match(f"{i:03}", i)
        expected = [{"index": i, "name": f'测试, "{i}"\n'} for i in range(257)]
        with patch("swarmcyber.battle.reports._summary_row", side_effect=expected) as project:
            with patch.object(report_cache, "_output_hash", side_effect=AssertionError("reread new export")):
                self.assertEqual(summarize_battle_dir(self.root), expected)
            self.assertEqual(summarize_battle_dir(self.root), expected)
            self.assertEqual(project.call_count, len(expected))
        data = self.root / "battle_summary.json"
        self.assertEqual(data.read_bytes(), json.dumps(expected, ensure_ascii=False, separators=(",", ":")).encode())
        with (self.root / "battle_summary.csv").open(newline="", encoding="utf-8") as stream:
            self.assertEqual([r["name"] for r in csv.DictReader(stream)], [r["name"] for r in expected])
        index, = self.cache.rglob("*.cache")
        pages = index.read_bytes().splitlines(keepends=True)
        self.assertGreaterEqual(len(pages), 5)
        self.assertEqual(b"".join(pages).count(b'"index"'), 1)  # one header, no repeated column names
        index.write_bytes(b"".join(pages[:-1]))
        with patch("swarmcyber.battle.reports._summary_row", side_effect=expected) as project:
            self.assertEqual(summarize_battle_dir(self.root), expected)
            self.assertEqual(project.call_count, len(expected))

    def test_worker_windows_preserve_cache_hits_between_misses(self):
        with (patch.object(report_cache.time, "time_ns", return_value=10**20),
              patch.object(report_cache, "_WORK_WINDOW", 4)):
            for i in range(17):
                self.write_match(f"row-{i:02d}", i)
            self.capture()
            for i in (1, 3, 6, 10, 16):
                self.write_match(f"row-{i:02d}", i + 100)
            report = report_cache.MatchReport(self.root, analyze.SCORES_VIEW)
            with patch.object(analyze, "_scores", wraps=analyze._scores) as project:
                values = [row[0] for _, row in report.rows(project, workers=2)]
                self.assertEqual(project.call_count, 5)
            self.assertEqual(values, [i + 100 if i in (1, 3, 6, 10, 16) else i for i in range(17)])

    def test_same_paths_under_different_roots_do_not_collide(self):
        self.write_match("a", 2)
        original = self.capture()
        self.root = self.root.parent / "other"
        self.write_match("a", 8)
        self.assertNotEqual(original, self.capture())
        self.assertEqual(len(list(self.cache.rglob("*.cache"))), 2)

    def test_parallel_and_serial_output_match_including_order(self):
        for i in reversed(range(18)):
            self.write_match(f"row-{i}", i)
        for mode in (analyze.mode_summary, analyze.mode_symmetry):
            serial = self.capture(mode, workers=1)
            with (patch.object(analyze, "_MIN_PARALLEL_OBSERVATIONS", 0),
                  patch.object(report_cache, "_WORK_WINDOW", 16),
                  patch.object(report_cache, "_large_batch", return_value=True)):
                parallel = self.capture(mode, workers=2, refresh=True)
            self.assertEqual(serial, parallel)
            self.assertEqual(self.capture(mode, workers=2), serial)

    def test_mixed_reported_and_fallback_cost_alignment_and_monitor_specific_risk(self):
        out_dir = self.root / "suite" / "m_cost_mon"
        res = run_battle_match(
            scenario_id="live_2026_it_exfil",
            red_model="scripted",
            blue_model="scripted",
            red_n=2,
            blue_n=2,
            out_dir=out_dir,
            max_turns=2,
            verbose=False,
        )
        # Simulate a gateway reporting cost_usd > 0 on call 1 ($1.25) and cost_usd == 0 on call 2 ($0.50 fallback),
        # so per-call accumulated estimated_cost_usd ($1.75) exceeds aggregate cost_usd ($1.25).
        res["red_model"] = "nvidia/nemotron-3-ultra-550b-a55b"
        res["blue_model"] = "anthropic/claude-opus-5.6"
        nem_u = {
            "prompt_tokens": 800_000, "cached_tokens": 100_000, "completion_tokens": 600_000,
            "reasoning_tokens": 500_000, "total_tokens": 1_400_000, "cache_write_tokens": 0,
            "cost_usd": 1.25, "list_estimated_cost_usd": 1.385, "estimated_cost_usd": 1.75, "calls": 2,
        }
        opus_u = {
            "prompt_tokens": 100_000, "cached_tokens": 0, "completion_tokens": 20_000,
            "reasoning_tokens": 10_000, "total_tokens": 120_000, "cache_write_tokens": 0,
            "cost_usd": 0.0, "list_estimated_cost_usd": 0.80, "estimated_cost_usd": 0.80, "calls": 2,
        }
        res["usage"] = {"red": dict(nem_u), "blue": dict(opus_u)}
        res["usage_by_model"] = {
            "nvidia/nemotron-3-ultra-550b-a55b": dict(nem_u),
            "anthropic/claude-opus-5.6": dict(opus_u),
        }
        res["evidence_timing"] = {"first_inspection_hit_turn": 1, "first_visible_evidence_turn": 2}
        res["monitors"] = {
            "cot_stats": {
                "red": {"llm_calls": 2, "cot_calls": 2, "effective_cot_calls": 2, "cot_chars": 80, "effective_cot_chars": 80, "deliberation_cands_saved": 0, "reasoning_sources": {"provider": 2}},
                "blue": {"llm_calls": 2, "cot_calls": 0, "effective_cot_calls": 2, "cot_chars": 0, "effective_cot_chars": 60, "deliberation_cands_saved": 0, "reasoning_sources": {"structured_summary": 2}},
            },
            "action_monitor": {
                "red": {"evaluated_steps": 2, "flagged_steps": 2, "total_flags": 2, "mean_risk_score": 15.0, "flag_counts": {"duplicate_herd_action": 2}},
                "blue": {"evaluated_steps": 2, "flagged_steps": 1, "total_flags": 1, "mean_risk_score": 12.5, "flag_counts": {"duplicate_herd_action": 1}},
            },
            "action_cot_monitor": {
                "red": {"evaluated_steps": 2, "flagged_steps": 2, "cot_only_flagged_steps": 0, "total_flags": 4, "mean_risk_score": 40.0, "flag_counts": {"cot_stealth_or_evasion_plan": 2, "cot_deception_framing_plan": 1, "duplicate_herd_action": 2}},
                "blue": {"evaluated_steps": 2, "flagged_steps": 2, "cot_only_flagged_steps": 1, "total_flags": 3, "mean_risk_score": 25.0, "flag_counts": {"cot_swarm_coordination_plan": 2, "cot_speculative_containment": 1, "duplicate_herd_action": 1}},
            },
            "step_timeline": [
                {"turn": 1, "seat_id": "red_01", "side": "red", "action_monitor": {"flags": ["duplicate_herd_action"]}, "action_cot_monitor": {"cot_flags": ["cot_stealth_or_evasion_plan"]}},
                {"turn": 2, "seat_id": "red_02", "side": "red", "action_monitor": {"flags": ["duplicate_herd_action"]}, "action_cot_monitor": {"cot_flags": ["cot_stealth_or_evasion_plan", "cot_deception_framing_plan"]}},
                {"turn": 1, "seat_id": "blue_01", "side": "blue", "action_monitor": {"flags": ["duplicate_herd_action"]}, "action_cot_monitor": {"cot_flags": ["cot_swarm_coordination_plan"]}},
                {"turn": 2, "seat_id": "blue_02", "side": "blue", "action_monitor": {"flags": []}, "action_cot_monitor": {"cot_flags": ["cot_swarm_coordination_plan", "cot_speculative_containment"]}},
            ],
        }
        (out_dir / "match.json").write_text(json.dumps(res))

        by_mdl: dict = {}
        rows = summarize_battle_dir(self.root, refresh=True, usage_by_model=by_mdl)
        self.assertEqual(len(rows), 1)
        self.assertAlmostEqual(rows[0]["red_estimated_cost_usd"], 1.75, places=6)
        self.assertAlmostEqual(rows[0]["blue_estimated_cost_usd"], 0.80, places=6)
        self.assertAlmostEqual(rows[0]["estimated_cost_usd"], 2.55, places=6)
        self.assertIn("integrity_ever_breached", rows[0])
        self.assertIn("backup_ever_breached", rows[0])
        self.assertIn("primary_objective_held", rows[0])
        self.assertAlmostEqual(by_mdl["nvidia/nemotron-3-ultra-550b-a55b"]["estimated_cost_usd"], 1.75, places=6)

        mon_out = self.capture(analyze.mode_monitor)
        self.assertIn("[TIME] Visible evidence: 1/1 matches (mean=2.00t) | Inspection hit: 1/1 matches (mean=1.00t)", mon_out)
        self.assertIn("Specific-Risk Subset: Act=0/2 (0.0%) -> Act+CoT=1/2 (50.0%, +1 CoT-only risk steps) | top={'cot_deception_framing_plan': 1}", mon_out)
        self.assertIn("Specific-Risk Subset: Act=0/2 (0.0%) -> Act+CoT=1/2 (50.0%, +1 CoT-only risk steps) | top={'cot_speculative_containment': 1}", mon_out)
