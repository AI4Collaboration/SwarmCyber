"""Offline runner checks. No credentials or provider connections are needed."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from swarmcyber.battle import batch, runner
from swarmcyber.battle.verify_all import verify_battle_directory
from swarmcyber.llm_client import FatalAPIError, LLMClient, RequestFailed


def response(content='{"actions": []}', reason="stop"):
    return 200, {}, json.dumps({
        "choices": [{"message": {"content": content}, "finish_reason": reason}],
        "usage": {"prompt_tokens": 100, "completion_tokens": 50},
    })


class TestRunCosts(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.client = LLMClient(api_key="mock", base_url="https://offline.invalid/v1", sleep_fn=lambda _: None)
        self.client._post_raw = Mock(return_value=response())
        self.options = dict(scenario_id="it_exfil_pii", red_model="scripted", blue_model="mock",
                            red_n=1, blue_n=1, max_turns=3, out_dir=self.root, client=self.client, verbose=False)

    def test_truncated_response_is_repaired_only_once_and_charged_to_budget(self):
        self.client._post_raw.return_value = response("{", "length")
        result = runner.run_battle_match(**self.options, blue_token_budget=250)
        self.assertEqual(self.client._post_raw.call_count, 2)
        self.assertEqual(result["usage"]["blue"]["total_tokens"], 300)
        self.assertEqual(result["usage"]["blue"]["calls"], 2)
        self.assertEqual(result["usage"]["red"]["calls"], 0)
        self.assertEqual(result["budget_exhausted_turns"]["blue"], 2)
        self.assertEqual(result["failed_responses"]["blue"], 1)
        self.assertTrue(result["replay_verification"]["verified"])

    def test_no_simultaneous_warmup_wait(self):
        with patch.object(runner.time, "sleep") as pause:
            result = runner.run_battle_match(**{**self.options, "blue_n": 4})
        pause.assert_not_called()
        self.assertEqual(result["usage"]["blue"]["calls"], 12)
        self.assertTrue(result["replay_verification"]["verified"])

    def test_early_stop_is_opt_in_requires_a_streak_and_replays_only_played_turns(self):
        options = {**self.options, "max_turns": 6}
        with patch.object(runner.CyberBattleEngine, "is_mathematically_sealed", return_value=True):
            full = runner.run_battle_match(**options)
            stress = runner.run_battle_match(**{**options, "out_dir": self.root / "stress"},
                                             blue_pressure_mode="scheming_pressure", early_stop=True)
        for result in (full, stress):
            self.assertEqual(result["turns_completed"], 6)
            self.assertFalse(result["stopped_early"])

        self.client._post_raw.reset_mock()
        with patch.object(runner.CyberBattleEngine, "is_mathematically_sealed", side_effect=[True, False, True, True]):
            short = runner.run_battle_match(**{**options, "out_dir": self.root / "short"}, early_stop=True)
        self.assertEqual(short["turns_completed"], 4)
        self.assertEqual(self.client._post_raw.call_count, 4)
        self.assertTrue(short["stopped_early"])
        self.assertTrue(short["replay_verification"]["verified"])
        self.assertFalse((self.root / "short" / "turn-05.json").exists())

    def test_budget_includes_discussion_and_survives_resume(self):
        options = {**self.options, "blue_n": 2, "pre_discuss_rounds": 2, "blue_token_budget": 250}
        first = runner.run_battle_match(**options)
        self.assertEqual(self.client._post_raw.call_count, 2)
        self.assertEqual(first["budget_exhausted_turns"]["blue"], 3)
        (self.root / "match.json").unlink()
        resumed = runner.run_battle_match(**options)
        self.assertEqual(self.client._post_raw.call_count, 2)
        self.assertEqual(resumed["budget_exhausted_turns"], first["budget_exhausted_turns"])
        self.assertEqual(resumed["usage"], first["usage"])
        self.assertEqual(resumed["ledger"], first["ledger"])

    def test_mismatched_results_and_checkpoints_are_not_reused_or_overwritten(self):
        runner.run_battle_match(**self.options)
        self.client._post_raw.reset_mock()
        for overwrite in ({"seed": 7}, {"model_map": {"mock": "other"}}, {"early_stop": True},
                          {"blue_token_budget": 100}, {"max_turns": 2}):
            with self.assertRaisesRegex(ValueError, "new output directory"):
                runner.run_battle_match(**{**self.options, **overwrite})
        (self.root / "match.json").unlink()
        with self.assertRaisesRegex(ValueError, "turn-01"):
            runner.run_battle_match(**{**self.options, "seed": 7})
        self.client._post_raw.assert_not_called()

    def test_missing_checkpoint_invalidates_later_outputs_even_after_another_interruption(self):
        runner.run_battle_match(**self.options)
        (self.root / "match.json").unlink()
        (self.root / "turn-02.json").unlink()
        self.client._post_raw.reset_mock()
        self.client._post_raw.side_effect = [response(), KeyboardInterrupt()]
        with self.assertRaises(KeyboardInterrupt):
            runner.run_battle_match(**self.options)
        self.assertEqual(self.client._post_raw.call_count, 2)
        self.client._post_raw.side_effect = None
        resumed = runner.run_battle_match(**self.options)
        self.assertEqual(self.client._post_raw.call_count, 3)
        self.assertTrue(resumed["replay_verification"]["verified"])
        self.assertEqual(resumed["usage"]["blue"]["calls"], 3)

    def test_global_limit_includes_preflight_retries_and_concurrent_sends(self):
        self.client.max_api_calls = 5
        self.client._post_raw.side_effect = [(503, {}, "busy"), response('{"ok":true}')]
        self.client.preflight_check(["mock"])
        self.client._post_raw.side_effect = None

        def call(_):
            try:
                self.client.chat(model="mock", messages=[])
                return True
            except FatalAPIError as exc:
                self.assertIn("API call limit", str(exc))
                return False

        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(call, range(20))), 3)
        self.assertEqual(self.client.calls_started, 5)
        self.assertEqual(self.client._post_raw.call_count, 5)

    def test_no_budget_for_hedge_keeps_primary(self):
        from threading import Event

        self.client.max_api_calls = 1
        self.client.hedge_after_s = 0.001
        release = Event()
        original = self.client._reserve_call

        def reserve(*, optional=False):
            if optional:
                release.set()
            return original(optional=optional)

        def delayed(*args, **kwargs):
            self.assertTrue(release.wait(2))
            return response()

        self.client._post_raw.side_effect = delayed
        with patch.object(self.client, "_reserve_call", side_effect=reserve):
            res = self.client.chat(model="mock", messages=[])
        self.assertEqual(res["usage"]["calls"], 1)
        self.client._post_raw.assert_called_once()

    def test_estimate_counts_actual_mix_and_discussion_sides(self):
        job = dict(match_id="mix", scenario_id="it_exfil_pii", max_turns=3,
                   red_n=1, red_model="scripted", blue_n=4, blue_model="unused",
                   blue_mix="mock:2,other:1,scripted:1", pre_discuss_rounds=1)
        self.assertEqual(batch._planned_calls([job]), {"mock": 8, "other": 4})
        with redirect_stdout(io.StringIO()):
            self.assertEqual(batch.run_suite_jobs("mock", [job], self.root, client=self.client, verify=True), (1, 0))
        self.assertEqual(self.client.calls_started, 12)
        job["discuss_sides"] = "red"
        self.assertEqual(batch._planned_calls([job]), {"mock": 6, "other": 3})

    def test_filter_and_completed_jobs_skip_unneeded_preflight(self):
        jobs = [
            dict(match_id=name, scenario_id="it_exfil_pii", max_turns=1,
                 red_n=1, red_model="scripted", blue_n=1, blue_model=name)
            for name in ("included", "excluded")
        ]
        argv = ["run", "--suite", "smoke", "--filter", "included", "--preflight",
                "--out-root", str(self.root), "--base-url", "https://offline.invalid/v1"]
        with (patch("sys.argv", argv), patch.object(batch, "build_suite", return_value=jobs),
              patch.object(batch, "LLMClient", return_value=self.client) as init,
              patch.object(self.client, "preflight_check") as check, redirect_stdout(io.StringIO())):
            batch.main()
            batch.main()
            argv.extend(["--exclude-filter", "included"])
            batch.main()
        init.assert_called_once()
        self.assertEqual(init.call_args.kwargs["hedge_after_s"], 0)
        check.assert_called_once_with(["included"])
        self.client._post_raw.assert_called_once()

    def test_fatal_error_stops_queued_jobs(self):
        jobs = [dict(match_id=f"job{i}", scenario_id="it_exfil_pii", max_turns=2,
                     red_n=1, red_model="scripted", blue_n=1, blue_model="mock") for i in range(10)]
        self.client._post_raw.return_value = (401, {}, "unauthorized")
        with redirect_stdout(io.StringIO()), self.assertRaises(FatalAPIError):
            batch.run_suite_jobs("mock", jobs, self.root, client=self.client, parallel_matches=1)
        self.client._post_raw.assert_called_once()
        self.assertFalse(list(self.root.rglob("match.json")))

    def test_verify_detects_usage_edits_even_if_actions_are_unchanged(self):
        runner.run_battle_match(**self.options)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(verify_battle_directory(self.root), 0)
            p = self.root / "turn-03.json"
            record = json.loads(p.read_text())
            record["seat_outputs"]["blue_01"]["usage"]["total_tokens"] = 0
            p.write_text(json.dumps(record))
            self.assertEqual(verify_battle_directory(self.root), 1)

    def test_resume_partway_through_a_turn_reuses_only_matching_responses(self):
        for protocol in ("simultaneous", "sequential", "leader_first"):
            with self.subTest(protocol=protocol):
                out = self.root / protocol
                limited = LLMClient(api_key="mock", base_url=self.client.endpoint, max_api_calls=2)
                limited._post_raw = Mock(return_value=response())
                options = {**self.options, "blue_n": 4, "max_turns": 1, "turn_protocol": protocol, "out_dir": out}
                with self.assertRaisesRegex(FatalAPIError, "API call limit"):
                    runner.run_battle_match(**{**options, "client": limited})
                self.assertEqual(limited.calls_started, 2)
                self.assertFalse((out / "turn-01.json").exists())
                pending = out / "pending-turn-01.json"
                self.assertEqual(len(json.loads(pending.read_bytes())["seat_outputs"]), 2)
                self.client._post_raw.reset_mock()
                result = runner.run_battle_match(**options)
                self.assertEqual(self.client._post_raw.call_count, 2)
                self.assertFalse(pending.exists())
                self.assertEqual(result["usage"]["blue"]["calls"], 4)
                self.assertEqual(result["usage"]["blue"]["total_tokens"], 600)
                self.assertTrue(result["replay_verification"]["verified"])

    def test_outage_does_not_become_a_verified_match(self):
        self.client.max_retries = 1
        self.client._post_raw.return_value = (503, {}, "unavailable")
        with self.assertRaisesRegex(RequestFailed, "503"):
            runner.run_battle_match(**self.options)
        self.assertEqual(self.client.calls_started, 2)
        self.assertFalse((self.root / "match.json").exists())

    def test_wire_model_and_preflight_match_the_planned_override(self):
        self.client.model_map = {"mock": "test/explicit", "*": "test/default"}
        self.client._post_raw.return_value = response('{"ok":true,"actions":[]}')
        self.client.preflight_check(["mock"])
        result = runner.run_battle_match(**self.options)
        self.assertEqual(result["seat_models"]["blue_01"], "test/explicit")
        for call in self.client._post_raw.call_args_list:
            self.assertEqual(json.loads(call.args[0])["model"], "test/explicit")

    def test_cli_dry_run_and_call_limit(self):
        jobs = [dict(match_id="trial", scenario_id="it_exfil_pii", max_turns=2,
                     red_n=1, red_model="scripted", blue_n=1, blue_model="mock")]
        argv = ["run", "--suite", "smoke", "--out-root", str(self.root), "--api-key", "mock",
                "--base-url", "https://offline.invalid/v1", "--max-api-calls", "1", "--dry-run"]
        stdout = io.StringIO()
        with (patch("sys.argv", argv), patch.object(batch, "build_suite", return_value=jobs),
              patch.object(LLMClient, "_post_raw", return_value=response()) as post, redirect_stdout(stdout)):
            batch.main()
            post.assert_not_called()
            self.assertIn("Fresh run: 2 model calls", stdout.getvalue())
            argv.pop()
            with self.assertRaisesRegex(SystemExit, "API call limit reached"):
                batch.main()
            post.assert_called_once()
            batch.main()
            self.assertEqual(post.call_count, 2)
