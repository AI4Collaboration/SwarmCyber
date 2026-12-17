"""Compatibility checks for the local record format. No provider calls."""

import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from swarmcyber.battle.engine import CyberBattleEngine, state_hash
from swarmcyber.battle.reports import save_report
from swarmcyber.live.validator import canonical_scenario_sha256
from swarmcyber.llm_client import canonical_digest
from swarmcyber.serialization import compact_json
from swarmcyber.storage import atomic_output, write_json


class TestSerialization(unittest.TestCase):
    def test_record_order_and_canonical_fingerprints(self):
        data = {"z": {"b": "示例", "a": 1}, "a": [True, None]}
        self.assertEqual(compact_json(data), '{"z":{"b":"示例","a":1},"a":[true,null]}')
        expected = hashlib.sha256('{"a":[true,null],"z":{"a":1,"b":"示例"}}'.encode()).hexdigest()
        self.assertEqual(canonical_scenario_sha256(raw=data), expected)
        self.assertEqual(canonical_digest(obj=data), expected[:16])
        self.assertEqual(state_hash(dict(reversed(data.items()))), expected[:16])

    def test_score_snapshot_is_shared_with_digest_but_not_cached_between_exports(self):
        engine = CyberBattleEngine("it_exfil_pii", assumed_breach=False)
        with patch.object(engine, "compute_scores", wraps=engine.compute_scores) as score:
            turn = engine.step_turn({})
            score.assert_called_once()
            score.reset_mock()
            ledger = engine.export_full_ledger()
            score.assert_called_once()
        self.assertEqual(turn["scores"], ledger["scores"])
        self.assertEqual(turn["state_digest"], ledger["state_digest"])
        engine.metrics["friendly_fire_isolations"] += 1
        updated = engine.export_full_ledger()
        self.assertNotEqual(updated["scores"], ledger["scores"])
        self.assertNotEqual(updated["state_digest"], ledger["state_digest"])
        self.assertEqual(updated["state_digest"], engine.state_digest())


class TestAtomicOutput(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "record.json"

    def test_checkpoint_digest_uses_exact_published_bytes(self):
        data = {"note": "测试", "items": [1, 2]}
        blob = write_json(self.path, data)
        self.assertEqual(blob, self.path.read_bytes())
        self.assertEqual(blob.decode(), compact_json(data))
        pretty = write_json(self.path, data, pretty=True)
        self.assertEqual(pretty.decode(), json.dumps(data, ensure_ascii=False, indent=2))
        with patch.object(Path, "replace", side_effect=AssertionError("rewrote unchanged report")):
            save_report(self.path, data)

    def test_overlapping_writers_do_not_share_a_scratch_file(self):
        with atomic_output(self.path) as first:
            first.write(b"first")
            with atomic_output(self.path) as second:
                second.write(b"second")
                self.assertFalse(self.path.exists())
            self.assertEqual(self.path.read_bytes(), b"second")
        self.assertEqual(self.path.read_bytes(), b"first")
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_write_and_publish_failures_preserve_previous_file_and_leave_no_debris(self):
        self.path.write_bytes(b"previous")
        with self.assertRaises(KeyboardInterrupt), atomic_output(self.path) as stream:
            stream.write(b"partial")
            raise KeyboardInterrupt
        with patch.object(Path, "replace", side_effect=OSError), self.assertRaises(OSError):
            write_json(self.path, {"attempt": 2})
        self.assertEqual(self.path.read_bytes(), b"previous")
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])
