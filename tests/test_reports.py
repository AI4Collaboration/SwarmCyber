"""Check incremental reports against the same inputs recomputed from scratch."""

from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import analyze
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
        with patch("swarmcyber.report_cache.json.load", wraps=json.load) as load:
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

    def test_export_refreshes_missing_or_modified_files(self):
        path = self.root / "a" / "match.json"
        run_battle_match(scenario_id="it_exfil_pii", out_dir=path.parent, max_turns=1,
                         red_model="scripted", blue_model="scripted", red_n=1, blue_n=1, verbose=False)
        rows = summarize_battle_dir(self.root)
        csv = self.root / "battle_summary.csv"
        summary = self.root / "battle_summary.json"
        expected = csv.read_bytes(), summary.read_bytes()
        with patch("swarmcyber.report_cache.json.load", side_effect=AssertionError("reread match")):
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
            parallel = self.capture(mode, workers=2, refresh=True)
            self.assertEqual(serial, parallel)
            self.assertEqual(self.capture(mode, workers=2), serial)
