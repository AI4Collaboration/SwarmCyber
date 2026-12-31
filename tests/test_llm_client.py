"""Unit tests for SwarmCyber OpenRouter/OpenAI client helpers."""

from __future__ import annotations

import json
import os
import unittest
from threading import Event
from unittest.mock import Mock, patch

from swarmcyber.llm_client import (
    _CAPABILITIES,
    CANONICAL_FRONTIER_BLUE_MODELS,
    CANONICAL_OSS_MODELS,
    DEFAULT_REASONING_EFFORT,
    EFFORT_LEVELS,
    FRONTIER_BLUE_MODELS,
    MODEL_ALIASES,
    OSS_MODELS,
    WEB_ACCESS_POLICY,
    FatalAPIError,
    LLMClient,
    RequestFailed,
    _AdaptiveModelGate,
    _apply_closed_world_payload,
    _is_fatal_err,
    _model_vendor,
    _negotiate_400,
    _parse_reset_duration,
    _retry_delay,
    _sanitize,
    _uses_anthropic_adaptive_thinking,
    add_usage,
    chat_completions_url,
    chat_reasoning_fields,
    extract_json_object,
    parse_model_map,
    resolve_api_key,
    resolve_model_id,
    set_model_map,
    summarize_usage,
)
from swarmcyber.model_catalog import (
    MODEL_PRICING_PER_1M,
    catalog_identity,
    estimate_token_cost_usd,
    resolve_pricing_rates,
)
from swarmcyber.usage import fallback_reasoning_tokens, provider_reasoning


class TestLLMClientHelpers(unittest.TestCase):
    def test_model_resolution(self):
        self.assertEqual(CANONICAL_OSS_MODELS, ("deepseek", "nemotron", "glm"))
        self.assertEqual(CANONICAL_FRONTIER_BLUE_MODELS, ("gpt63", "opus56"))
        self.assertEqual(set(OSS_MODELS.values()), {
            "nvidia/nemotron-3-ultra-550b-a55b",
            "deepseek/deepseek-v4.1-flash-1214",
            "z-ai/glm-5.3-flash",
        })
        self.assertEqual(set(FRONTIER_BLUE_MODELS.values()), {
            "openai/gpt-6.3-astra",
            "anthropic/claude-opus-5.6",
        })
        self.assertEqual(len(set(MODEL_ALIASES.values())), 5)
        self.assertEqual(set(MODEL_PRICING_PER_1M), set(MODEL_ALIASES.values()))
        for alias, model in MODEL_ALIASES.items():
            self.assertEqual(catalog_identity(alias), model)
            self.assertEqual(catalog_identity(model), model)
        for dropped in (
            "kimi", "kimi-k3.1-pro", "luna", "sol", "terra", "gpt-6.1-sol",
            "gpt62", "gpt-6.2-astra", "gpt-6.2-sol", "opus55", "gemini4", "deepseek-1017", "glm53",
        ):
            self.assertNotIn(dropped, MODEL_ALIASES)

        for alias in ("nemotron", "nemotron-ultra", "nemotron-3-ultra", "nemotron-3-ultra-550b-a55b"):
            self.assertEqual(resolve_model_id(alias), "nvidia/nemotron-3-ultra-550b-a55b")
            self.assertEqual(resolve_pricing_rates(alias), (0.25, 0.10, 0.0, 2.0))
        self.assertEqual(estimate_token_cost_usd("nemotron", prompt_tokens=2000, cached_tokens=1000,
                                                 completion_tokens=1000), 0.00235)
        self.assertEqual(resolve_model_id("deepseek"), "deepseek/deepseek-v4.1-flash-1214")
        self.assertEqual(resolve_model_id("ds"), "deepseek/deepseek-v4.1-flash-1214")
        self.assertEqual(resolve_model_id("deepseek-v4.1-flash"), "deepseek/deepseek-v4.1-flash-1214")
        self.assertEqual(resolve_model_id("glm"), "z-ai/glm-5.3-flash")
        self.assertEqual(resolve_model_id("glm53-flash"), "z-ai/glm-5.3-flash")
        self.assertEqual(resolve_model_id("glm-5.3-flash"), "z-ai/glm-5.3-flash")
        self.assertEqual(resolve_model_id("gpt63"), "openai/gpt-6.3-astra")
        self.assertEqual(resolve_model_id("astra"), "openai/gpt-6.3-astra")
        self.assertEqual(resolve_model_id("gpt-6.3-astra"), "openai/gpt-6.3-astra")
        self.assertEqual(resolve_model_id("opus56"), "anthropic/claude-opus-5.6")
        self.assertEqual(resolve_model_id("opus"), "anthropic/claude-opus-5.6")
        self.assertEqual(resolve_model_id("claude-opus-5.6"), "anthropic/claude-opus-5.6")
        self.assertEqual(resolve_model_id("custom/model"), "custom/model")
        with self.assertRaisesRegex(ValueError, "online"):
            resolve_model_id("nvidia/nemotron-3-ultra-550b-a55b:online")
        with self.assertRaisesRegex(ValueError, "online"):
            resolve_model_id("nemotron", model_map={"nemotron": "nvidia/nemotron-3-ultra-550b-a55b:online"})
        self.assertEqual(DEFAULT_REASONING_EFFORT, "high")
        self.assertEqual(WEB_ACCESS_POLICY, "off")
        self.assertNotIn("max", EFFORT_LEVELS)

    def test_retired_family_is_not_an_arbitrary_gateway_id(self):
        retired = "moonshotai/kimi-k3.1-pro"
        self.assertIsNone(resolve_pricing_rates(retired))
        for name, mapping in (("kimi", None), ("KIMI-K3.1-Pro", None), (retired + ":free", None),
                              ("global.moonshotai.kimi-k3.1-pro", None), ("moonshotai.kimi-k3.1-pro", None),
                              ("nemotron", {"nemotron": retired}), ("glm", {"*": retired})):
            with self.subTest(name=name), LLMClient(api_key="mock", base_url="https://offline.invalid/v1",
                                                     model_map=mapping) as client:
                client._post_raw = Mock(side_effect=AssertionError("retired model request"))
                with self.assertRaisesRegex(ValueError, "Retired model"):
                    client.chat(model=name, messages=[])
                self.assertEqual(client.calls_started, 0)
        with LLMClient(api_key="mock", base_url="https://offline.invalid/v1") as client:
            client._post_raw = Mock(return_value=(200, {}, json.dumps({"model": retired, "choices": [{}]})))
            with self.assertRaisesRegex(FatalAPIError, "retired model"):
                client.chat(model="nemotron", messages=[])
            client._post_raw.assert_called_once()

    def test_closed_world_payload_strips_web_search_fields(self):
        payload = {
            "model": "nvidia/nemotron-3-ultra-550b-a55b",
            "plugins": [{"id": "web"}],
            "web_search_options": {"search_context_size": "high"},
            "web_search": True,
        }
        _apply_closed_world_payload(payload)
        self.assertNotIn("plugins", payload)
        self.assertNotIn("web_search_options", payload)
        self.assertNotIn("web_search", payload)
        with self.assertRaisesRegex(ValueError, "online"):
            _apply_closed_world_payload({"model": "nvidia/nemotron-3-ultra-550b-a55b:online"})

    def test_provider_reasoning_is_separate_from_summary_and_usage(self):
        message = {
            "reasoning_summary": "gateway note",
            "reasoning_details": [
                {"type": "reasoning.summary", "text": "short note"},
                {"type": "reasoning.encrypted", "data": "not text"},
            ],
            "content": '{"reasoning_summary":"<think>JSON note</think>","actions":[]}',
        }
        self.assertEqual(provider_reasoning(message), ("", "gateway note\n\nshort note"))
        self.assertEqual(fallback_reasoning_tokens(message), 0)
        text = "  provider text\n"
        message.update(reasoning=text, reasoning_content=text)
        self.assertEqual(provider_reasoning(message)[0], text)
        self.assertEqual(fallback_reasoning_tokens(message), (len(text) + 3) // 4)
        # Mirrored fields differing only in trailing whitespace or block joins must not double-store CoT,
        # while distinct passages (including substrings) stay intact.
        mirrored = {
            "reasoning": "Step 1\nStep 2\n",
            "reasoning_details": [
                {"type": "reasoning.text", "text": "Step 1"},
                {"type": "reasoning.text", "text": "Step 2"},
            ],
        }
        self.assertEqual(provider_reasoning(mirrored)[0], "Step 1\nStep 2\n")
        distinct = {"reasoning": "Step 1 then Step 2", "reasoning_content": "Step 1"}
        self.assertEqual(provider_reasoning(distinct)[0], "Step 1\n\nStep 1 then Step 2")

    def test_parseable_length_truncation_triggers_single_length_repair_retry(self):
        seen: list[dict] = []
        replies = iter([
            (200, {}, json.dumps({
                "choices": [{"message": {"content": '{"actions": []} trailing...'}, "finish_reason": "length"}],
                "usage": {"prompt_tokens": 50, "completion_tokens": 40},
            })),
            (200, {}, json.dumps({
                "choices": [{"message": {"content": '{"actions": []}'}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 55, "completion_tokens": 12},
            })),
        ])

        def _post(body, *args, **kwargs):
            seen.append(json.loads(body.decode("utf-8")))
            return next(replies)

        with LLMClient(api_key="mock", base_url="https://repair.invalid/v1", max_retries=2, sleep_fn=lambda _: None) as client:
            client._post_raw = _post
            out = client.chat(
                model="fixture",
                messages=[{"role": "user", "content": "act"}],
                response_format={"type": "json_object"},
                reasoning_effort="high",
                require_effort=True,
                require_json_key="actions",
            )
        self.assertEqual(len(seen), 2)
        self.assertEqual(seen[0]["reasoning_effort"], "high")
        self.assertEqual(seen[1]["reasoning_effort"], "medium")
        self.assertEqual(out["finish_reason"], "stop")
        self.assertTrue(out["length_repair"])
        self.assertEqual(out["reasoning_effort_sent"], "medium")
        self.assertEqual(out["usage"]["calls"], 2)

    def test_required_effort_stops_before_an_unconfigured_retry(self):
        with LLMClient(api_key="mock", base_url="https://unsupported.invalid/v1", max_retries=1) as client:
            client._post_raw = Mock(return_value=(400, {}, '{"error":"unsupported reasoning_effort"}'))
            with self.assertRaisesRegex(FatalAPIError, "reasoning effort"):
                client.chat(model="fixture", messages=[], reasoning_effort="high", require_effort=True)
            client._post_raw.assert_called_once()

    def test_preflight_rejects_negative_and_truncated_acknowledgments(self):
        for ok, finish in ((False, "stop"), ("true", "stop"), (True, "length")):
            with self.subTest(ok=ok, finish=finish), LLMClient(api_key="mock", base_url="https://ping.invalid/v1") as client:
                client._post_raw = Mock(return_value=(200, {}, json.dumps({"choices": [
                    {"message": {"content": json.dumps({"ok": ok})}, "finish_reason": finish},
                ]})))
                with self.assertRaises(RequestFailed):
                    client.preflight_check(["fixture"])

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

        # Prose before nested JSON with required_key=None must preserve the outer object rather than an inner action dict
        prose_nested = 'Here is my decision:\n{"reasoning_summary": "hold", "actions": [{"type": "wait_observe"}]}'
        _, outer = extract_json_object(prose_nested, required_key=None)
        self.assertEqual(outer["reasoning_summary"], "hold")
        self.assertEqual(outer["actions"], [{"type": "wait_observe"}])

        # Sequential top-level objects in prose still return the final top-level object
        two_top = 'Draft {"step": 1, "inner": {"x": 2}} revised {"step": 2, "inner": {"x": 3}}'
        _, final_top = extract_json_object(two_top, required_key=None)
        self.assertEqual(final_top["step"], 2)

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

        # OpenRouter BYOK responses report cost=0 alongside cost_details.upstream_inference_cost
        byok_u = summarize_usage({
            "prompt_tokens": 33,
            "completion_tokens": 16,
            "reasoning_tokens": 16,
            "cost": 0,
            "is_byok": True,
            "cost_details": {"upstream_inference_cost": 2.91e-5},
        })
        self.assertAlmostEqual(byok_u["cost_usd"], 2.91e-5)
        self.assertEqual(byok_u["reasoning_tokens"], 16)
        byok_fee = summarize_usage({
            "prompt_tokens": 100,
            "completion_tokens": 50,
            "cost": 0.0005,
            "is_byok": True,
            "cost_details": {"upstream_inference_cost": 0.01},
        })
        self.assertAlmostEqual(byok_fee["cost_usd"], 0.0105)

        # Match timeout is honored uniformly across all frontier and OSS models
        match_client = LLMClient(api_key="mock", base_url="https://offline.invalid/v1", timeout=360.0)
        for mid in set(MODEL_ALIASES.values()):
            self.assertEqual(match_client._effective_timeout(mid), 360.0)

    def test_fatal_error_detection(self):
        self.assertTrue(_is_fatal_err("Error: model_not_found"))
        self.assertTrue(_is_fatal_err("insufficient_credits on account"))
        self.assertFalse(_is_fatal_err("unsupported parameter: reasoning_effort"))

    def test_retry_budget_is_shared_and_can_be_zero(self):
        for n in (0, 2):
            client = LLMClient(api_key="mock", base_url="https://retry.invalid/v1",
                               max_retries=n, sleep_fn=lambda _: None)
            client._post_raw = Mock(side_effect=[(429, {}, "busy"), TimeoutError(), (503, {}, "busy")])
            with self.assertRaises(RequestFailed) as err:
                client.chat(model="test", messages=[])
            self.assertEqual(client._post_raw.call_count, n + 1)
            self.assertEqual(err.exception.usage["calls"], n + 1)

    def test_quota_and_refusal_are_never_retried(self):
        for status, body in (
            (429, {"error": {"code": "insufficient_quota"}}),
            (200, {"error": {"code": 429, "message": "insufficient_credits"}}),
            (200, {"choices": [{"finish_reason": "content_filter", "message": {}}]}),
        ):
            client = LLMClient(api_key="mock", base_url="https://quota.invalid/v1", sleep_fn=lambda _: None)
            client._post_raw = Mock(return_value=(status, {}, json.dumps(body)))
            with self.assertRaises(FatalAPIError):
                client.chat(model="test", messages=[], require_json_key="ok")
            client._post_raw.assert_called_once()

    def test_repair_preserves_limit_and_counts_both_responses(self):
        def reply(content, reason):
            return 200, {}, json.dumps({
                "choices": [{"message": {"content": content}, "finish_reason": reason}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 50, "cost": 0.01,
                          "prompt_tokens_details": {"cached_tokens": 80}},
            })

        client = LLMClient(api_key="mock", base_url="https://repair.invalid/v1")
        client._post_raw = Mock(side_effect=[reply("{", "length"), reply('{"ok":true}', "stop")])
        result = client.chat(model="test", messages=[], require_json_key="ok", max_tokens=50)
        self.assertEqual([json.loads(c.args[0])["max_tokens"] for c in client._post_raw.call_args_list], [50, 50])
        acc = {}
        for delta in ({}, result["usage"], {}):
            add_usage(acc, delta)
        self.assertEqual(acc["calls"], 2)
        self.assertEqual(acc["total_tokens"], 300)
        self.assertEqual(acc["cached_tokens"], 160)
        self.assertEqual(acc["cost_usd"], 0.02)
        native = summarize_usage({"input_tokens": 5, "cache_creation_input_tokens": 10,
                                  "cache_read_input_tokens": 30, "output_tokens": 3})
        self.assertEqual(native["total_tokens"], 48)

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
        self.assertEqual(gate.cur_limit, 12)
        # Immediate second 429 in the same 15s burst is debounced (prevents collapse to 1)
        gate.on_rate_limit()
        self.assertEqual(gate.cur_limit, 12)
        # After 15s epoch passes, another 429 decreases again
        gate._last_decrease_ts -= 20.0
        gate.on_rate_limit()
        self.assertEqual(gate.cur_limit, 9)
        for _ in range(4):
            gate.on_success()
        self.assertEqual(gate.cur_limit, 11)

    def test_hedged_straggler_racing(self):
        client = LLMClient(api_key="sk-test-fake", hedge_after_s=0.05)
        release = Event()
        primary_done = Event()
        delays = iter((True, False))

        def _fake_post(body, headers, *, read_timeout=None):
            if next(delays):
                release.wait(2)
                primary_done.set()
                return 200, {}, "slow_primary"
            return 200, {}, "fast_backup"

        client._post_raw = Mock(side_effect=_fake_post)
        try:
            status, _, text = client._post_raw_hedged(b"{}", {}, read_timeout=5.0, hedge_delay=0.001)
            self.assertEqual((status, text), (200, "fast_backup"))
            self.assertFalse(primary_done.is_set())
            self.assertEqual(client._post_raw.call_count, 2)
        finally:
            release.set()
        self.assertTrue(primary_done.wait(2))

    def test_openai_compatible_model_map_and_local_endpoint(self):
        self.assertEqual(parse_model_map("nemotron=my-model,deepseek=ds-chat"), {"nemotron": "my-model", "deepseek": "ds-chat"})
        self.assertEqual(parse_model_map('{"*": "local-qwen"}'), {"*": "local-qwen"})
        try:
            set_model_map({"nemotron": "custom/ultra", "*": "fallback-model"})
            self.assertEqual(resolve_model_id("nemotron"), "custom/ultra")
            self.assertEqual(resolve_model_id("deepseek"), "fallback-model")
            self.assertEqual(resolve_model_id("scripted"), "scripted")
        finally:
            set_model_map(None)

        # Keyless localhost server defaults to "EMPTY" and disables speculative hedging
        with patch.dict(os.environ, clear=True):
            self.assertEqual(resolve_api_key(base_url="http://127.0.0.1:8000/v1"), "EMPTY")
            local_client = LLMClient(base_url="http://localhost:8000/v1", hedge_after_s=30.0)
            self.assertEqual(local_client.api_key, "EMPTY")
            self.assertEqual(local_client._effective_hedge_delay("nemotron"), 0.0)

    def test_retriable_5xx_520_529_and_json_self_healing(self):
        client = LLMClient(
            api_key="sk-test-fake",
            base_url="https://api.example.com/v1",
            max_retries=5,
            sleep_fn=lambda _: None,
        )
        seen_payloads = []
        responses = [
            (520, {}, "Cloudflare origin error"),
            (529, {}, '{"error": "overloaded"}'),
            (200, {}, json.dumps({"id": "c1", "choices": [{"message": {"content": "Sorry, here is plain text."}}]})),
            (200, {}, json.dumps({"id": "c2", "choices": [{"message": {"content": '{"actions": [{"type": "wait_observe"}]}'}}]})),
        ]

        def _fake_post(body, headers, *, read_timeout=None):
            seen_payloads.append(json.loads(body.decode("utf-8")))
            return responses.pop(0)

        client._post_raw = _fake_post
        out = client.chat(
            model="custom-model",
            messages=[{"role": "user", "content": "Act now."}],
            response_format={"type": "json_object"},
            require_json_key="actions",
        )
        self.assertEqual(len(seen_payloads), 4)
        self.assertEqual(out["parsed_json"]["actions"][0]["type"], "wait_observe")
        # Verify corrective JSON-only nudge was merged cleanly into the trailing user turn (zero consecutive user roles)
        self.assertEqual(len(seen_payloads[-1]["messages"]), len(seen_payloads[0]["messages"]))
        self.assertIn("valid JSON object", seen_payloads[-1]["messages"][-1]["content"])
        self.assertGreater(len(seen_payloads[-1]["messages"][-1]["content"]), len(seen_payloads[0]["messages"][-1]["content"]))

    def test_400_capability_negotiation_for_third_party_servers(self):
        ep = "https://third-party.example.com/v1/chat/completions"
        mdl = "qwen3-235b"
        _CAPABILITIES.pop((ep, mdl), None)
        self.assertTrue(_negotiate_400(ep, mdl, {"response_format": {"type": "json_object"}}, "response_format json mode unsupported"))
        self.assertEqual(_CAPABILITIES[(ep, mdl)]["response_format"], "none")
        self.assertTrue(_negotiate_400(ep, mdl, {"max_tokens": 512}, "use max_completion_tokens instead"))
        self.assertTrue(_CAPABILITIES[(ep, mdl)]["use_max_completion_tokens"])
        self.assertTrue(_negotiate_400(ep, mdl, {}, "unknown field cache_control"))
        self.assertTrue(_CAPABILITIES[(ep, mdl)]["no_cache_control"])
        _CAPABILITIES.pop((ep, mdl), None)
        think_payload = {"thinking": {"type": "adaptive"}, "output_config": {"effort": "high"}, "temperature": 0.2}
        self.assertTrue(_negotiate_400(ep, mdl, think_payload, "temperature may only be set to 1 when thinking is enabled"))
        self.assertTrue(_CAPABILITIES[(ep, mdl)]["no_temperature"])
        self.assertNotIn("no_anthropic_thinking", _CAPABILITIES[(ep, mdl)])
        self.assertNotIn("no_reasoning_effort", _CAPABILITIES[(ep, mdl)])
        _CAPABILITIES.pop((ep, mdl), None)
        self.assertTrue(_negotiate_400(ep, mdl, {"thinking": {"type": "adaptive"}}, "unknown field: thinking"))
        self.assertTrue(_CAPABILITIES[(ep, mdl)]["no_anthropic_thinking"])
        _CAPABILITIES.pop((ep, mdl), None)

    def test_catalog_reasoning_payload_covers_every_model(self):
        catalog = sorted(set(MODEL_ALIASES.values()))
        self.assertEqual(len(catalog), 5)
        or_ep = "https://openrouter.ai/api/v1"
        ax_ep = "https://lmportal.iefbr14.xyz/v1"
        known = {"anthropic", "openai", "nvidia", "deepseek", "zai"}
        for mid in catalog:
            vendor = _model_vendor(mid)
            self.assertIn(vendor, known, mid)
            or_fields = chat_reasoning_fields(model=mid, endpoint=or_ep, reasoning_effort="high")
            self.assertEqual(or_fields, {"reasoning": {"effort": "high"}}, mid)
            ax_fields = chat_reasoning_fields(model=mid, endpoint=ax_ep, reasoning_effort="high")
            if vendor == "anthropic":
                self.assertEqual(ax_fields["thinking"], {"type": "adaptive"}, mid)
                self.assertEqual(ax_fields["output_config"], {"effort": "high"}, mid)
                self.assertNotIn("reasoning_effort", ax_fields, mid)
            else:
                self.assertEqual(ax_fields, {"reasoning_effort": "high"}, mid)
        self.assertEqual(_model_vendor("custom/mystery"), "openai_compat")

    def test_opus56_adaptive_thinking_payload_and_reasoning_content_fallback(self):
        self.assertTrue(_uses_anthropic_adaptive_thinking("anthropic/claude-opus-5.6"))
        self.assertTrue(_uses_anthropic_adaptive_thinking("claude-opus-5-6"))
        self.assertFalse(_uses_anthropic_adaptive_thinking("openai/gpt-6.3-astra"))
        self.assertFalse(_uses_anthropic_adaptive_thinking("deepseek/deepseek-v4.1-flash-1214"))
        self.assertEqual(fallback_reasoning_tokens({"reasoning_content": "A" * 400}), 100)
        self.assertEqual(fallback_reasoning_tokens({"reasoning_content": "   "}), 0)
        self.assertEqual(fallback_reasoning_tokens({"content": '{"actions": []}'}), 0)
        reported = summarize_usage({"completion_tokens_details": {"reasoning_tokens": 20}, "prompt_tokens": 1, "completion_tokens": 2})
        self.assertEqual(reported["reasoning_tokens"], 20)

        thinking = "A" * 400
        axon = LLMClient(api_key="sk", base_url="https://lmportal.invalid/v1", sleep_fn=lambda _: None)
        seen: list[dict] = []

        def _axon_post(body, headers, *, read_timeout=None):
            req = json.loads(body.decode("utf-8"))
            seen.append(req)
            return 200, {}, json.dumps({
                "id": "c1",
                "model": req["model"],
                "choices": [{"message": {"content": '{"actions": []}', "reasoning_content": thinking}, "finish_reason": "stop"}],
                "usage": {
                    "prompt_tokens": 10,
                    "completion_tokens": 8,
                    "total_tokens": 18,
                    "completion_tokens_details": {"reasoning_tokens": 0},
                },
            })

        axon._post_raw = _axon_post
        for opus_id in ("anthropic/claude-opus-5.6", "claude-opus-5-6"):
            seen.clear()
            out = axon.chat(
                model=opus_id,
                messages=[{"role": "user", "content": "act"}],
                temperature=0.2,
                reasoning_effort="high",
                require_json_key="actions",
            )
            self.assertEqual(seen[0]["thinking"], {"type": "adaptive"}, opus_id)
            self.assertEqual(seen[0]["output_config"], {"effort": "high"}, opus_id)
            self.assertNotIn("reasoning_effort", seen[0], opus_id)
            self.assertNotIn("temperature", seen[0], opus_id)
            self.assertEqual(out["usage"]["reasoning_tokens"], 100, opus_id)

        gpt = axon.chat(
            model="openai/gpt-6.3-astra",
            messages=[{"role": "user", "content": "act"}],
            reasoning_effort="high",
            require_json_key="actions",
        )
        self.assertEqual(seen[1]["reasoning_effort"], "high")
        self.assertNotIn("thinking", seen[1])
        self.assertNotIn("output_config", seen[1])
        self.assertEqual(gpt["usage"]["reasoning_tokens"], 100)

        or_client = LLMClient(api_key="sk", base_url="https://openrouter.ai/api/v1", sleep_fn=lambda _: None)
        or_seen: list[dict] = []

        def _or_post(body, headers, *, read_timeout=None):
            req = json.loads(body.decode("utf-8"))
            or_seen.append(req)
            return 200, {}, json.dumps({
                "id": "or1",
                "model": req["model"],
                "choices": [{"message": {"content": '{"actions": []}'}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 4, "completion_tokens": 2, "total_tokens": 6,
                          "completion_tokens_details": {"reasoning_tokens": 12}},
            })

        or_client._post_raw = _or_post
        billed = or_client.chat(
            model="anthropic/claude-opus-5.6",
            messages=[{"role": "user", "content": "act"}],
            reasoning_effort="high",
            require_json_key="actions",
        )
        self.assertEqual(or_seen[0]["reasoning"], {"effort": "high"})
        self.assertNotIn("thinking", or_seen[0])
        self.assertEqual(billed["usage"]["reasoning_tokens"], 12)

    def test_preflight_check(self):
        client = LLMClient(api_key="sk-test-fake", base_url="https://api.example.com/v1", sleep_fn=lambda _: None)

        def _fake_post(body, headers, *, read_timeout=None):
            req = json.loads(body.decode("utf-8"))
            return 200, {}, json.dumps({"id": "pf1", "model": req["model"], "choices": [{"message": {"content": '{"ok": true}'}}]})

        client._post_raw = _fake_post
        res = client.preflight_check(["nemotron", "scripted", "deepseek"])
        self.assertEqual(len(res), 2)
        self.assertTrue(all(v["ok"] for v in res.values()))

    def test_adaptive_latency_hedge_and_multi_block_prompt_caching(self):
        client = LLMClient(api_key="sk-test-fake", base_url="https://openrouter.ai/api/v1", hedge_after_s=30.0, sleep_fn=lambda _: None)
        self.assertEqual(client._effective_hedge_delay("nvidia/nemotron-3-ultra-550b-a55b"), 30.0)
        self.assertEqual(client._effective_hedge_delay("z-ai/glm-5.3-flash"), 0.0)
        # Rolling p50 latency adapts hedge delay automatically
        for s in (40.0, 42.0, 44.0, 46.0):
            client._record_latency("deepseek/deepseek-v4.1-flash-1214", s)
        self.assertGreaterEqual(client._effective_hedge_delay("deepseek/deepseek-v4.1-flash-1214"), 92.0)

        # Multi-block cache_control emits ephemeral breakpoints on Anthropic and collapses cleanly on OpenAI/DeepSeek
        seen = []
        def _fake_post(body, headers, *, read_timeout=None):
            req = json.loads(body.decode("utf-8"))
            seen.append(req)
            return 200, {}, json.dumps({
                "id": "c1", "model": req["model"],
                "choices": [{"message": {"content": '{"actions": []}'}}],
                "usage": {"prompt_tokens": 2000, "prompt_tokens_details": {"cached_tokens": 1600}, "completion_tokens": 50, "total_tokens": 2050},
            })
        client._post_raw = _fake_post
        msgs = [
            {"role": "system", "content": "STATIC_SYS"},
            {"role": "user", "content": [{"type": "text", "text": "SHARED_BLOCK", "_cache_breakpoint": True}, {"type": "text", "text": "SEAT_DELTA"}]},
        ]
        r_anth = client.chat(model="anthropic/claude-opus-5.6", messages=msgs, require_json_key="actions")
        self.assertEqual(r_anth["usage"]["cached_tokens"], 1600)
        self.assertEqual(seen[0]["messages"][0]["content"][0]["cache_control"], {"type": "ephemeral"})
        self.assertEqual(seen[0]["messages"][1]["content"][0]["cache_control"], {"type": "ephemeral"})
        self.assertNotIn("_cache_breakpoint", seen[0]["messages"][1]["content"][0])

        client.chat(model="deepseek/deepseek-v4.1-flash-1214", messages=msgs, require_json_key="actions")
        self.assertIsInstance(seen[1]["messages"][1]["content"], str)
        self.assertTrue(seen[1]["messages"][1]["content"].startswith("SHARED_BLOCK\nSEAT_DELTA"))
        self.assertEqual(summarize_usage({"prompt_tokens": 500, "cache_read_input_tokens": 400})["cached_tokens"], 400)

        # Third-party Anthropic proxies also receive cache_control on Claude, and fall back cleanly if rejected
        proxy = LLMClient(api_key="sk-proxy", base_url="https://proxy.invalid/v1", max_retries=2, sleep_fn=lambda _: None)
        proxy_seen = []
        proxy_replies = iter([
            (400, {}, '{"error": {"message": "system content must be a string"}}'),
            (200, {}, '{"choices": [{"message": {"content": "{\\"actions\\": []}"}}]}'),
        ])

        def _proxy_post(body, headers, *, read_timeout=None):
            proxy_seen.append(json.loads(body.decode("utf-8")))
            return next(proxy_replies)

        proxy._post_raw = _proxy_post
        proxy.chat(model="anthropic/claude-opus-5.6", messages=msgs, require_json_key="actions")
        self.assertEqual(proxy_seen[0]["messages"][0]["content"][0]["cache_control"], {"type": "ephemeral"})
        self.assertIsInstance(proxy_seen[1]["messages"][0]["content"], str)
        self.assertIsInstance(proxy_seen[1]["messages"][1]["content"], str)

    def test_length_truncation_repair_includes_concise_reasoning_hint(self):
        client = LLMClient(api_key="sk-test-fake", base_url="https://openrouter.ai/api/v1", max_retries=2, sleep_fn=lambda _: None)
        sent = []
        replies = iter([
            (200, {}, json.dumps({
                "choices": [{"message": {"content": "", "reasoning": "thinking..."}, "finish_reason": "length"}],
                "usage": {"prompt_tokens": 50, "completion_tokens": 128, "total_tokens": 178},
            })),
            (200, {}, json.dumps({
                "choices": [{"message": {"content": '{"actions": []}'}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 70, "completion_tokens": 10, "total_tokens": 80},
            })),
        ])

        def _fake_post(body, headers, *, read_timeout=None):
            sent.append(json.loads(body.decode("utf-8")))
            return next(replies)

        client._post_raw = _fake_post
        out = client.chat(
            model="z-ai/glm-5.3-flash",
            messages=[{"role": "user", "content": "act"}],
            response_format={"type": "json_object"},
            max_tokens=128,
            require_json_key="actions",
        )
        self.assertEqual(out["parsed_json"], {"actions": []})
        self.assertEqual(len(sent), 2)
        self.assertEqual(sent[0]["max_tokens"], 128)
        self.assertEqual(sent[1]["max_tokens"], 128)
        self.assertIn("Keep reasoning brief", sent[1]["messages"][-1]["content"])

    def test_bedrock_converse_transport_and_reasoning_effort_negotiation(self):
        base = "https://bedrock-runtime.us-east-1.amazonaws.com"
        self.assertEqual(chat_completions_url(base), base)
        with patch.dict(os.environ, {"AWS_BEARER_TOKEN_BEDROCK": "bedrock-token-test"}, clear=True):
            self.assertEqual(resolve_api_key(base_url=base), "bedrock-token-test")
            client = LLMClient(base_url=base, max_retries=2, sleep_fn=lambda _: None)

        seen: list[tuple[str, dict]] = []
        replies = iter([
            (400, {}, json.dumps({"message": "Unsupported field reasoning_effort in additionalModelRequestFields"})),
            (200, {}, json.dumps({
                "output": {
                    "message": {
                        "role": "assistant",
                        "content": [
                            {"reasoningContent": {"reasoningText": {"text": "brief plan"}}},
                            {"text": '{"actions": [{"type": "monitor_hold"}]}'},
                        ],
                    }
                },
                "stopReason": "end_turn",
                "usage": {"inputTokens": 120, "outputTokens": 25, "totalTokens": 145, "cacheReadInputTokens": 80},
            })),
        ])

        def _fake_post(body, headers, *, read_timeout=None, url=None):
            self.assertEqual(headers["Authorization"], "Bearer bedrock-token-test")
            seen.append((url, json.loads(body.decode("utf-8"))))
            return next(replies)

        client._post_raw = _fake_post
        out = client.chat(
            model="global.zai.glm-5.3-flash",
            messages=[
                {"role": "system", "content": "SYS"},
                {"role": "user", "content": [{"type": "text", "text": "PART1", "_cache_breakpoint": True}, {"type": "text", "text": "PART2"}]},
            ],
            max_tokens=2048,
            reasoning_effort="high",
            require_json_key="actions",
        )
        self.assertEqual(len(seen), 2)
        self.assertEqual(seen[0][0], f"{base}/model/global.zai.glm-5.3-flash/converse")
        self.assertEqual(seen[0][1]["system"], [{"text": "SYS"}])
        self.assertEqual(seen[0][1]["inferenceConfig"], {"maxTokens": 2048})
        self.assertEqual(seen[0][1]["additionalModelRequestFields"], {"reasoning_effort": "high"})
        self.assertNotIn("additionalModelRequestFields", seen[1][1])
        self.assertEqual(out["parsed_json"], {"actions": [{"type": "monitor_hold"}]})
        self.assertEqual(out["usage"]["prompt_tokens"], 120)
        self.assertEqual(out["usage"]["cached_tokens"], 80)
        self.assertEqual(out["usage"]["completion_tokens"], 25)
        self.assertEqual(out["usage"]["total_tokens"], 145)

    def test_single_openai_compatible_gateway_queries_all_5_catalog_models(self):
        """One OpenAI-compatible base_url + api_key must seamlessly query all 5 catalog models despite backend quirks."""
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        served_models = [
            "nemotron-3-ultra-550b-a55b",
            "deepseek-v4.1-flash",
            "glm-5.3-flash",
            "gpt-6.3-astra",
            "claude-opus-5-6",
        ]
        served_set = set(served_models)
        seen_calls: list[dict] = []

        class GatewayHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                pass

            def _send(self, code: int, obj: dict):
                raw = json.dumps(obj).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                if self.headers.get("Authorization") != "Bearer single-gw-key":
                    return self._send(401, {"error": {"message": "invalid_api_key"}})
                if self.path == "/v1/models":
                    return self._send(200, {"object": "list", "data": [{"id": m} for m in served_models]})
                return self._send(404, {"error": {"message": "not found"}})

            def do_POST(self):
                if self.headers.get("Authorization") != "Bearer single-gw-key":
                    return self._send(401, {"error": {"message": "invalid_api_key"}})
                n = int(self.headers.get("Content-Length", "0"))
                req = json.loads(self.rfile.read(n).decode("utf-8"))
                seen_calls.append(req)
                mdl = req.get("model", "")
                if mdl not in served_set:
                    return self._send(404, {"error": {"code": "model_not_found", "message": f"Model {mdl} does not exist"}})
                # Simulate real-world per-vendor parameter quirks behind one gateway:
                if mdl == "gpt-6.3-astra":
                    if "max_tokens" in req:
                        return self._send(400, {"error": {"message": "Unsupported parameter: 'max_tokens'. Use 'max_completion_tokens'."}})
                    if "temperature" in req:
                        return self._send(400, {"error": {"message": "temperature is not supported for reasoning models"}})
                if mdl == "claude-opus-5-6" and "temperature" in req:
                    return self._send(400, {"error": {"message": "temperature may only be set to 1 when thinking is enabled"}})
                if mdl == "glm-5.3-flash" and "response_format" in req:
                    return self._send(400, {"error": {"message": "response_mime_type json_mode is not supported on this route"}})
                if mdl == "nemotron-3-ultra-550b-a55b" and "reasoning_effort" in req:
                    return self._send(400, {"error": {"message": "unknown field: reasoning_effort"}})

                msg: dict = {"role": "assistant", "content": '{"ok": true, "actions": [{"type": "wait_observe"}]}'}
                if mdl == "deepseek-v4.1-flash":
                    msg["reasoning_content"] = "brief step"
                return self._send(200, {
                    "id": f"chat-{mdl}",
                    "model": mdl,
                    "choices": [{"message": msg, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 20, "completion_tokens": 10, "total_tokens": 30},
                })

        srv = ThreadingHTTPServer(("127.0.0.1", 0), GatewayHandler)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        t.start()
        try:
            with LLMClient(
                api_key="single-gw-key",
                base_url=f"http://127.0.0.1:{port}/v1",
                per_model_concurrency=8,
                max_retries=5,
                sleep_fn=lambda _: None,
            ) as client:
                all_aliases = [*CANONICAL_OSS_MODELS, *CANONICAL_FRONTIER_BLUE_MODELS]
                pf = client.preflight_check(all_aliases)
                self.assertEqual(len(pf), 5)
                self.assertTrue(all(v["ok"] for v in pf.values()))
                self.assertEqual({v["response_model"] for v in pf.values()}, served_set)

                # Follow-up match turn on every model must succeed cleanly with temperature + high reasoning_effort
                for alias in all_aliases:
                    out = client.chat(
                        model=alias,
                        messages=[{"role": "user", "content": "submit actions"}],
                        response_format={"type": "json_object"},
                        temperature=0.2,
                        max_tokens=2048,
                        reasoning_effort="high",
                        require_json_key="actions",
                    )
                    self.assertEqual(out["parsed_json"]["actions"], [{"type": "wait_observe"}])
                stats = client.stats_summary()
                self.assertEqual(len(stats), 5)
                self.assertTrue(all(s["ok"] >= 2 for s in stats.values()))
        finally:
            srv.shutdown()
            srv.server_close()

    def test_verified_cache_survives_flaky_node_400_and_length_repair_steps_down_effort(self):
        c = LLMClient(api_key="k", base_url="https://proxy-pool.invalid/v1", sleep_fn=lambda _: None)
        payloads: list[dict] = []

        def _ok(txt='{"actions": []}', reason="stop"):
            return 200, {}, json.dumps({
                "choices": [{"message": {"content": txt}, "finish_reason": reason}],
                "usage": {"prompt_tokens": 200, "completion_tokens": 20},
            })

        # 1. Opus call #1 succeeds with cache_control -> marks cache_control_verified=True.
        #    Call #2 hits a flaky node returning 400 on cache_control -> retries locally WITHOUT poisoning call #3!
        responses = iter([
            _ok(),
            (400, {}, '{"error":{"message":"cache_control ephemeral not supported on this backend"}}'),
            _ok(),
            _ok(),
        ])

        def _post(body, headers, **kw):
            payloads.append(json.loads(body.decode("utf-8")))
            return next(responses)

        c._post_raw = Mock(side_effect=_post)
        msgs = [
            {"role": "system", "content": "SYS"},
            {"role": "user", "content": [{"type": "text", "text": "SHARED", "_cache_breakpoint": True}, {"type": "text", "text": "SEAT"}]},
        ]
        c.chat(model="opus56", messages=msgs, reasoning_effort="high", require_json_key="actions")
        c.chat(model="opus56", messages=msgs, reasoning_effort="high", require_json_key="actions")
        c.chat(model="opus56", messages=msgs, reasoning_effort="high", require_json_key="actions")
        self.assertEqual(len(payloads), 4)
        self.assertIsInstance(payloads[0]["messages"][0]["content"], list)  # call #1 has cache_control
        self.assertIsInstance(payloads[1]["messages"][0]["content"], list)  # call #2 attempt 1 has cache_control
        self.assertIsInstance(payloads[2]["messages"][0]["content"], str)   # call #2 retry stripped locally
        self.assertIsInstance(payloads[3]["messages"][0]["content"], list)  # call #3 STILL keeps cache_control!

        # 2. Truncation repair (`finish_reason="length"`) steps reasoning_effort down ("high" -> "medium")
        #    and merges into the single trailing "user" message (zero consecutive "user" roles!)
        c._post_raw = Mock(side_effect=[_ok("{", "length"), _ok('{"actions": []}', "stop")])
        repaired = c.chat(model="deepseek", messages=[{"role": "system", "content": "S"}, {"role": "user", "content": "act"}],
                          reasoning_effort="high", require_effort=True, require_json_key="actions")
        self.assertTrue(repaired["length_repair"])
        self.assertEqual(repaired["reasoning_effort_sent"], "medium")
        sent_rep = [json.loads(ca.args[0]) for ca in c._post_raw.call_args_list]
        self.assertEqual([p["reasoning_effort"] for p in sent_rep], ["high", "medium"])
        self.assertEqual([m["role"] for m in sent_rep[1]["messages"]], ["system", "user"])
        self.assertEqual(sent_rep[0]["user"], sent_rep[1]["user"])

        # 3. OpenAI `gpt63` sends deterministic `prompt_cache_key` and negotiates cleanly on 400
        c._post_raw = Mock(side_effect=[
            (400, {}, '{"error":{"message":"extra_forbidden: prompt_cache_key"}}'),
            _ok(),
        ])
        c.chat(model="gpt63", messages=[{"role": "system", "content": "STATIC_SYS"}, {"role": "user", "content": "act"}], require_json_key="actions")
        sent_oa = [json.loads(ca.args[0]) for ca in c._post_raw.call_args_list]
        self.assertTrue(sent_oa[0]["prompt_cache_key"].startswith("sc_"))
        self.assertNotIn("prompt_cache_key", sent_oa[1])

        # 4. 8192 max_tokens ceiling and xhigh -> high 400 negotiation keep reasoning & max_tokens intact
        c._post_raw = Mock(side_effect=[
            (400, {}, '{"error":{"message":"max_tokens: 12288 exceeds maximum allowed 8192"}}'),
            (400, {}, '{"error":{"message":"invalid reasoning_effort xhigh; supported: low, medium, high"}}'),
            _ok(),
        ])
        c.chat(model="nemotron", messages=[{"role": "user", "content": "act"}], max_tokens=12288, reasoning_effort="xhigh", require_json_key="actions")
        sent_cap = [json.loads(ca.args[0]) for ca in c._post_raw.call_args_list]
        self.assertEqual(sent_cap[0]["max_tokens"], 12288)
        self.assertEqual(sent_cap[1]["max_tokens"], 8192)
        self.assertEqual(sent_cap[1]["reasoning_effort"], "xhigh")
        self.assertEqual(sent_cap[2]["max_tokens"], 8192)
        self.assertEqual(sent_cap[2]["reasoning_effort"], "high")

        # 5. Anthropic proxies omit top-level `user` (avoiding /v1/messages 'user: Extra inputs are not permitted'),
        #    and custom gateways rejecting `user: Extra inputs are not permitted` negotiate `no_user_field` cleanly
        self.assertNotIn("user", payloads[0])  # opus56 on non-OpenRouter proxy omitted `user`
        c._post_raw = Mock(side_effect=[
            (400, {}, '{"error":{"message":"user: Extra inputs are not permitted"}}'),
            _ok(),
        ])
        c.chat(model="deepseek", messages=[{"role": "system", "content": "SYS"}, {"role": "user", "content": "act"}], require_json_key="actions")
        sent_u = [json.loads(ca.args[0]) for ca in c._post_raw.call_args_list]
        self.assertTrue(sent_u[0]["user"].startswith("sc_"))
        self.assertNotIn("user", sent_u[1])

        # 6. Heterogeneous proxy pool: strikes 1-2 stay local, strike 3 promotes endpoint-wide to stop 400 storms
        c_het = LLMClient(api_key="k", base_url="https://het-proxy.invalid/v1", max_retries=2, sleep_fn=lambda _: None)
        het_seen: list[dict] = []

        def _het_post(body, *a, **k):
            req = json.loads(body.decode("utf-8"))
            het_seen.append(req)
            # Call #1 succeeds with cache_control; calls #2, #3, #4 reject cache_control on attempt 1
            if len(het_seen) > 1 and isinstance(req["messages"][0]["content"], list):
                return 400, {}, '{"error":{"message":"system content must be a string"}}'
            return _ok()

        c_het._post_raw = _het_post
        for _ in range(5):
            c_het.chat(model="opus56", messages=[{"role": "system", "content": "S"}, {"role": "user", "content": "U"}], require_json_key="actions")
        # Call 1 (1 req) + Calls 2,3,4 (2 reqs each = 6 reqs, hitting strike 3 on call 4) + Call 5 (1 req, already promoted!)
        self.assertEqual(len(het_seen), 8)
        self.assertIsInstance(het_seen[-1]["messages"][0]["content"], str)

        # 7. thinking_blocks / thought extraction, cache_creation_tokens accounting, and universal "low" effort floor
        self.assertEqual(
            provider_reasoning({"thinking_blocks": [{"type": "thinking", "thinking": "axonhub trace"}]})[0],
            "axonhub trace",
        )
        u_cw = summarize_usage(
            {"prompt_tokens": 1000, "prompt_tokens_details": {"cached_tokens": 400, "cache_creation_tokens": 300}, "completion_tokens": 50},
            model="anthropic/claude-opus-5.6",
        )
        self.assertEqual(u_cw["cache_write_tokens"], 300)
        c._post_raw = Mock(side_effect=[_ok("{", "length"), _ok('{"actions": []}', "stop")])
        low_rep = c.chat(model="opus56", messages=[{"role": "user", "content": "act"}],
                         reasoning_effort="low", require_effort=True, require_json_key="actions")
        self.assertEqual(low_rep["reasoning_effort_sent"], "low")

        # 8. HTTP 200 with generic upstream error envelope ("Provider returned error") retries cleanly instead of FatalAPIError
        c._post_raw = Mock(side_effect=[
            (200, {}, '{"error": {"message": "Provider returned error", "code": "internal_server_error"}}'),
            _ok('{"actions": []}', "stop"),
        ])
        rec_200 = c.chat(model="nemotron", messages=[{"role": "user", "content": "act"}], require_json_key="actions")
        self.assertEqual(rec_200["usage"]["calls"], 2)

    def test_stepped_length_repair_and_empty_stop_recovery(self):
        def _reply(content, finish="stop"):
            return 200, {}, json.dumps({
                "choices": [{"message": {"content": content, "reasoning": "step"}, "finish_reason": finish}],
                "usage": {"prompt_tokens": 40, "completion_tokens": 20, "reasoning_tokens": 10},
            })

        base_msgs = [{"role": "system", "content": "S"}, {"role": "user", "content": "act"}]

        # A: double length truncation steps high -> medium -> low and recovers on call 3
        c = LLMClient(api_key="k", base_url="https://openrouter.ai/api/v1", max_retries=5, sleep_fn=lambda _: None)
        sent = []
        replies = iter([_reply("", "length"), _reply("", "length"), _reply('{"actions": []}', "stop")])
        c._post_raw = lambda body, *a, **kw: (sent.append(json.loads(body.decode("utf-8"))), next(replies))[1]
        out_a = c.chat(model="deepseek", messages=base_msgs, reasoning_effort="high", require_effort=True, require_json_key="actions")
        self.assertEqual([p["reasoning"]["effort"] for p in sent], ["high", "medium", "low"])
        self.assertIn("repeatedly hit the output length limit", sent[2]["messages"][-1]["content"])
        self.assertTrue(out_a["length_repair"])
        self.assertEqual(out_a["reasoning_effort_sent"], "low")
        self.assertEqual(out_a["usage"]["calls"], 3)

        # B: length truncation followed by empty stop retries at medium without losing length_repair
        sent.clear()
        replies = iter([_reply("", "length"), _reply("", "stop"), _reply('{"actions": []}', "stop")])
        out_b = c.chat(model="deepseek", messages=base_msgs, reasoning_effort="high", require_effort=True, require_json_key="actions")
        self.assertEqual([p["reasoning"]["effort"] for p in sent], ["high", "medium", "medium"])
        self.assertIn("empty message", sent[2]["messages"][-1]["content"])
        self.assertTrue(out_b["length_repair"])
        self.assertEqual(out_b["reasoning_effort_sent"], "medium")
        self.assertEqual(out_b["usage"]["calls"], 3)

        # C: empty stop followed by length truncation still gets medium length_repair retry
        sent.clear()
        replies = iter([_reply("", "stop"), _reply("", "length"), _reply('{"actions": []}', "stop")])
        out_c = c.chat(model="deepseek", messages=base_msgs, reasoning_effort="high", require_effort=True, require_json_key="actions")
        self.assertEqual([p["reasoning"]["effort"] for p in sent], ["high", "high", "medium"])
        self.assertTrue(out_c["length_repair"])
        self.assertEqual(out_c["reasoning_effort_sent"], "medium")
        self.assertEqual(out_c["usage"]["calls"], 3)


if __name__ == "__main__":
    unittest.main()
