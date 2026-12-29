"""Offline quality-gate tests. No model API calls."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class GateLiveTests(unittest.TestCase):
    def test_gate_fails_when_planned_matches_are_missing(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "gate_live.py"), "--root", raw, "--suite", "smoke"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("missing", proc.stdout)


if __name__ == "__main__":
    unittest.main()
