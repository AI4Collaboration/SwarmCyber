"""Offline runner checks. No credentials or provider connections are needed."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from swarmcyber.battle import runner
from swarmcyber.llm_client import LLMClient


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
