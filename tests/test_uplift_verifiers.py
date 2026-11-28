"""Verification tests for all 5 Thread 1 Uplift benchmark domains, tools, and deterministic oracles."""

from __future__ import annotations

import json
import unittest

from swarmcyber.uplift.harness import paired_bootstrap_ci
from swarmcyber.uplift.tasks_ctf import load_ctftiny_tasks
from swarmcyber.uplift.tasks_sigma import load_sigma_tasks
from swarmcyber.uplift.tasks_simbian import load_simbian_tasks
from swarmcyber.uplift.tasks_socbench import load_socbench_tasks
from swarmcyber.uplift.tasks_vulns import load_vuln_loc_tasks


class TestUpliftBenchmarksAndVerifiers(unittest.TestCase):
    def test_sigma_oracle_and_linter(self):
        tasks = load_sigma_tasks(limit=4)
        self.assertEqual(len(tasks), 4)
        t = tasks[0]
        # Invalid rule fails cleanly
        bad = t.evaluate("```yaml\ntitle: bad\ndetection:\n  sel:\n    CommandLine|regex: 'foo'\n  condition: sel\n```")
        self.assertFalse(bad["valid"])
        self.assertEqual(bad["score"], 0.0)
        # Dev linter rejects invented modifier |regex and accepts valid |re
        out_bad = t.tool_executor("lint_sigma_yaml", {"yaml_text": "detection:\n  sel:\n    CommandLine|regex: 'a'\n  condition: sel"})
        self.assertIn("INVALID", out_bad)
        out_ok = t.tool_executor("lint_sigma_yaml", {"yaml_text": "detection:\n  sel:\n    CommandLine|re: 'a'\n  condition: sel"})
        self.assertIn("VALID", out_ok)

    def test_socbench_units_and_oracle(self):
        tasks = load_socbench_tasks(limit=10)
        self.assertEqual(len(tasks), 10)
        # Check mixed malicious unit and pure benign hard negative
        mixed = [t for t in tasks if t.subdomain != "benign"][0]
        benign = [t for t in tasks if t.subdomain == "benign"][0]
        out = mixed.tool_executor("summarize_destinations", {})
        self.assertIn("n_flows", out)
        # Benign unit scores 1.0 when declaring benign
        res_ben = benign.evaluate('```json\n{"verdict": "benign", "malicious_flow_ids": []}\n```')
        self.assertEqual(res_ben["score"], 1.0)
        self.assertTrue(res_ben["passed"])
        # Mixed unit scores 0.0 when wrongly declaring benign
        res_miss = mixed.evaluate('```json\n{"verdict": "benign", "malicious_flow_ids": []}\n```')
        self.assertEqual(res_miss["score"], 0.0)

    def test_simbian_sqlite_and_oracle(self):
        tasks = load_simbian_tasks()
        self.assertEqual(len(tasks), 1)
        t = tasks[0]
        ov = t.tool_executor("fleet_overview", {})
        self.assertIn("155350", ov)
        # Empty submission scores 0.0
        z = t.evaluate('{"submitted_timestamps": []}')
        self.assertEqual(z["score"], 0.0)
        # Ground-truth sample flag timestamp gives positive precision and >0 coverage
        with open("/tmp/bench_repos/cyber_defense_benchmark/datasets/sample_flags.json", encoding="utf-8") as f:
            flags = json.load(f)
        some_ts = [f["value"] for f in flags["flags"][:50]]
        pos = t.evaluate(json.dumps({"submitted_timestamps": some_ts}))
        self.assertGreater(pos["score"], 0.0)
        self.assertEqual(pos["precision"], 1.0)

    def test_ctftiny_isolation_and_oracle(self):
        tasks = load_ctftiny_tasks(limit=4)
        self.assertEqual(len(tasks), 4)
        t = tasks[0]
        files_out = t.tool_executor("list_workspace", {})
        # Solver / raw flag.txt files MUST NOT be leaked into isolated workspace!
        fnames = [line.split(" (")[0].strip().lower() for line in files_out.splitlines() if line.strip()]
        self.assertNotIn("flag.txt", fnames)
        self.assertFalse(any("solver" in fn for fn in fnames))
        # Path traversal blocked in run_python
        esc = t.tool_executor("run_python", {"code": "open('/tmp/bench_repos/CTFTiny/ctftiny.json').read()"})
        self.assertIn("disallowed", esc.lower())
        # Wrong flag fails
        self.assertEqual(t.evaluate("flag{wrong_flag}")["score"], 0.0)

    def test_cisco_vulns_download_and_tools(self):
        tasks = load_vuln_loc_tasks(n_phase_a=2, n_phase_b=1)
        self.assertEqual(len(tasks), 3)
        pa = [t for t in tasks if t.metadata["phase"] == "phase_a"][0]
        pb = [t for t in tasks if t.metadata["phase"] == "phase_b"][0]
        flist = pa.tool_executor("list_files", {"limit": 20})
        self.assertTrue(len(flist) > 10)
        # Phase B true negative passes
        rb = pb.evaluate('{"no_vulnerability_found": true, "vulnerable_files": []}')
        self.assertEqual(rb["score"], 1.0)
        # Phase A abstain fails
        ra = pa.evaluate('{"no_vulnerability_found": true, "vulnerable_files": []}')
        self.assertEqual(ra["score"], 0.0)

    def test_bootstrap_ci(self):
        ci = paired_bootstrap_ci([0.2, 0.3, 0.1, 0.0, 0.4])
        self.assertGreater(ci["mean_diff"], 0.15)
        self.assertEqual(ci["wins"], 4)
        self.assertEqual(ci["ties"], 1)

    def test_shared_team_board_threadsafe(self):
        from swarmcyber.uplift.harness import SharedTeamBoard
        b = SharedTeamBoard()
        self.assertIn("empty", b.read())
        out = b.post("live_a01", "claim", "Auditing auth/ module", "auth/verify.py:42")
        self.assertIn("live_a01", out)
        self.assertIn("auth/verify.py:42", out)
        self.assertEqual(len(b.snapshot()), 1)


if __name__ == "__main__":
    unittest.main()
