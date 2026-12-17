"""Compatibility checks for the local record format. No provider calls."""

import hashlib
import unittest

from swarmcyber.battle.engine import state_hash
from swarmcyber.live.validator import canonical_scenario_sha256
from swarmcyber.llm_client import canonical_digest
from swarmcyber.serialization import compact_json


class TestSerialization(unittest.TestCase):
    def test_record_order_and_canonical_fingerprints(self):
        data = {"z": {"b": "示例", "a": 1}, "a": [True, None]}
        self.assertEqual(compact_json(data), '{"z":{"b":"示例","a":1},"a":[true,null]}')
        expected = hashlib.sha256('{"a":[true,null],"z":{"a":1,"b":"示例"}}'.encode()).hexdigest()
        self.assertEqual(canonical_scenario_sha256(raw=data), expected)
        self.assertEqual(canonical_digest(obj=data), expected[:16])
        self.assertEqual(state_hash(dict(reversed(data.items()))), expected[:16])
