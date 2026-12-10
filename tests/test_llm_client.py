"""Unit tests for SwarmCyber OpenRouter/OpenAI client helpers."""

from __future__ import annotations

import unittest

from swarmcyber.llm_client import (
    _AdaptiveModelGate,
    _is_fatal_err,
    _parse_reset_duration,
    _retry_delay,
    _sanitize,
    add_usage,
    chat_completions_url,
    extract_json_object,
    resolve_model_id,
    summarize_usage,
)


class TestLLMClientHelpers(unittest.TestCase):
    def test_model_resolution(self):
        self.assertEqual(resolve_model_id("glm"), "z-ai/glm-5.3-flash")
        self.assertEqual(resolve_model_id("glm-5.3-flash"), "z-ai/glm-5.3-flash")
        self.assertEqual(resolve_model_id("kimi"), "moonshotai/kimi-k3.1-pro")
        self.assertEqual(resolve_model_id("deepseek"), "deepseek/deepseek-v4.1-flash-1017")
        self.assertEqual(resolve_model_id("nemotron"), "nvidia/nemotron-3-ultra-550b-a55b")
        self.assertEqual(resolve_model_id("gpt-6.2-sol"), "openai/gpt-6.2-sol")
        self.assertEqual(resolve_model_id("custom/model"), "custom/model")

    def test_url_normalization(self):
        self.assertEqual(chat_completions_url("https://openrouter.ai/api/v1"), "https://openrouter.ai/api/v1/chat/completions")
        self.assertEqual(
            chat_completions_url("https://openrouter.ai/api/v1/chat/completions"),
            "https://openrouter.ai/api/v1/chat/completions",
        )
        with self.assertRaises(ValueError):
            chat_completions_url("not-a-url")

    def test_extract_json_with_think_and_fence(self):
        raw = '<think>let me consider {"actions": []}</think>\n```json\n{"reasoning_summary": "ok", "actions": [{"type": "wait_observe"}]}\n```'
        _, obj = extract_json_object(raw, required_key="actions")
        self.assertEqual(obj["actions"][0]["type"], "wait_observe")

    def test_secret_redaction_and_usage(self):
        self.assertNotIn("sk-secret-123", _sanitize("err with sk-secret-123 inside", "sk-secret-123"))
        u = summarize_usage(
            {
                "prompt_tokens": 100,
                "completion_tokens": 50,
                "total_tokens": 150,
                "completion_tokens_details": {"reasoning_tokens": 20},
                "cost_details": {"upstream_inference_cost": 0.0012},
            }
        )
        self.assertEqual(u["reasoning_tokens"], 20)
        self.assertAlmostEqual(u["cost_usd"], 0.0012)
        acc = {}
        add_usage(acc, u)
        add_usage(acc, u)
        self.assertEqual(acc["calls"], 2)
        self.assertEqual(acc["total_tokens"], 300)

    def test_fatal_error_detection(self):
        self.assertTrue(_is_fatal_err("Error: model_not_found"))
        self.assertTrue(_is_fatal_err("insufficient_credits on account"))
        self.assertFalse(_is_fatal_err("unsupported parameter: reasoning_effort"))

    def test_ratelimit_reset_parsing(self):
        self.assertAlmostEqual(_parse_reset_duration("1m1s"), 61.0)
        self.assertAlmostEqual(_parse_reset_duration("500ms"), 0.5)
        self.assertIsNone(_parse_reset_duration("invalid"))
        delay = _retry_delay(0, retry_after="1", timeout=420.0, reset_header="1m1s")
        self.assertGreaterEqual(delay, 2.0)
        self.assertLessEqual(delay, 15.0)

    def test_adaptive_model_gate_aimd(self):
        gate = _AdaptiveModelGate(16, min_limit=3)
        self.assertEqual(gate.cur_limit, 16)
        gate.on_rate_limit()
        self.assertEqual(gate.cur_limit, 11)
        # Immediate second 429 in the same 15s burst is debounced (prevents collapse to 1)
        gate.on_rate_limit()
        self.assertEqual(gate.cur_limit, 11)
        # After 15s epoch passes, another 429 decreases again
        gate._last_decrease_ts -= 20.0
        gate.on_rate_limit()
        self.assertEqual(gate.cur_limit, 7)
        for _ in range(6):
            gate.on_success()
        self.assertEqual(gate.cur_limit, 9)

    def test_hedged_straggler_racing(self):
        import time
        from swarmcyber.llm_client import LLMClient

        client = LLMClient(api_key="sk-test-fake", hedge_after_s=0.05)
        call_n = {"n": 0}

        def _fake_post(body, headers, *, read_timeout=None):
            call_n["n"] += 1
            idx = call_n["n"]
            if idx == 1:
                time.sleep(0.4)  # Simulated tail straggler
                return 200, {}, "slow_primary"
            time.sleep(0.01)  # Fast hedged backup wins!
            return 200, {}, "fast_backup"

        client._post_raw = _fake_post
        t0 = time.monotonic()
        status, _, text = client._post_raw_hedged(b"{}", {}, read_timeout=5.0, hedge_delay=0.05)
        dt = time.monotonic() - t0
        self.assertEqual(status, 200)
        self.assertEqual(text, "fast_backup")
        self.assertLess(dt, 0.25)
        self.assertEqual(call_n["n"], 2)


if __name__ == "__main__":
    unittest.main()
