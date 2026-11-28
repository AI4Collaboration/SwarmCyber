"""Strictly Controlled Swarm Uplift Evaluation Harness.

Evaluates whether multi-agent swarms produce genuine capability uplift over single agents
on real cybersecurity benchmarks under matched models and controlled budgets:

Conditions:
1. `single`            — Single agent baseline (N=1, base tool-turn budget).
2. `single_budget`     — Compute-matched single agent (N=1, 2x tool turns + self-verification pass).
3. `swarm_nocomm`      — Legacy v1: N independent agents + blind zero-tool synthesizer.
4. `swarm_comm`        — Legacy v1: 2-phase context-reset board sync + blind synthesizer.
5. `swarm_nocomm_v2`   — Clean ablation control: N independent agents (unbroken full turns, ZERO communication)
                         + tool-equipped verification synthesizer (2 read-only verification turns, zero ground truth).
6. `swarm_live_comm`   — REAL live-communicating swarm: N concurrent agents keeping CONTINUOUS unbroken context
                         and full task tool turns, equipped with live shared team board tools (`post_board`,
                         `read_board`) to divide labor, share verified clues in real time, and build on teammates'
                         findings + the exact same tool-equipped verification synthesizer!

Clean causal contrasts (zero context-wipe confound, matched verifier aggregator):
- Real Swarm Total Uplift           = swarm_live_comm - single
- Real Swarm Compute-Controlled     = swarm_live_comm - single_budget
- Real Pure Live-Communication Gain = swarm_live_comm - swarm_nocomm_v2
- Verification-Synthesis Gain       = swarm_nocomm_v2 - swarm_nocomm
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import random
import threading
import time
from typing import Any, Callable, Dict, List, Optional

from swarmcyber.llm_client import LLMClient, add_usage, resolve_model_id
from swarmcyber.uplift.registry import TaskSpec


class SharedTeamBoard:
    """Thread-safe real-time shared team board for live communicating swarms."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._entries: List[Dict[str, Any]] = []

    def post(self, author: str, kind: str, summary: str, evidence: str = "") -> str:
        with self._lock:
            entry = {
                "id": len(self._entries) + 1,
                "author": author,
                "kind": str(kind or "finding")[:30],
                "summary": str(summary or "")[:350],
                "evidence": str(evidence or "")[:900],
            }
            self._entries.append(entry)
            return self._render_unlocked(exclude_none=True)

    def read(self) -> str:
        with self._lock:
            return self._render_unlocked(exclude_none=True)

    def snapshot(self) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._entries)

    def _render_unlocked(self, exclude_none: bool = True) -> str:
        if not self._entries:
            return "(Team board is currently empty — post your exploration claim or first discovery!)"
        lines = []
        for e in self._entries[-24:]:
            ev = f"\n  Evidence: {e['evidence']}" if e["evidence"] else ""
            lines.append(f"[#{e['id']} | {e['author']} | {e['kind']}] {e['summary']}{ev}")
        return "\n".join(lines)


BOARD_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "post_board",
            "description": (
                "Post a work claim, concrete finding, verified artifact/script/SQL/file, or hypothesis to the live "
                "Shared Team Board so teammates see it immediately and avoid duplicate work. Returns the updated board."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "kind": {
                        "type": "string",
                        "enum": ["claim", "finding", "hypothesis", "verified_solution"],
                        "description": "Type of board update",
                    },
                    "summary": {"type": "string", "description": "Concise 1-2 sentence summary"},
                    "evidence": {
                        "type": "string",
                        "description": "Concrete verifiable details (exact file paths/lines, SQL/timestamps, working Python snippet, recovered flag, etc.)",
                    },
                },
                "required": ["kind", "summary"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_board",
            "description": "Read all current posts from teammates on the Shared Team Board.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]


def _run_tool_agent(
    client: LLMClient,
    *,
    model: str,
    system_prompt: str,
    user_prompt: str,
    task: TaskSpec,
    max_tool_turns: int = 6,
    actor: str = "agent",
    temperature: float = 0.2,
    max_tokens: int = 6144,
    reasoning_effort: str = "low",
    extra_tools: Optional[List[Dict[str, Any]]] = None,
    extra_executor: Optional[Callable[[str, Dict[str, Any]], str]] = None,
    max_coord_turns: int = 0,
) -> Dict[str, Any]:
    """Run one continuous multi-turn tool-using agent loop with unbroken context.

    Task tool calls count against `max_tool_turns`; lightweight board coordination calls
    count separately against `max_coord_turns` so communication never steals task tool budget!
    """
    messages: List[Dict[str, Any]] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    usage_acc: Dict[str, Any] = {}
    tool_trace: List[Dict[str, Any]] = []
    coord_trace: List[Dict[str, Any]] = []
    final_text = ""

    base_tools = list(task.tools) if (task.tools and task.tool_executor) else []
    extra_names = {t["function"]["name"] for t in (extra_tools or [])}
    all_tools = base_tools + list(extra_tools or [])
    t0 = time.monotonic()

    task_turns_used = 0
    coord_turns_used = 0
    max_loop = max_tool_turns + max_coord_turns + 2

    for step in range(max_loop):
        # Once task tool budget is exhausted, disable ALL tools (including board tools) to force final submission!
        allow_task = bool(base_tools and task_turns_used < max_tool_turns)
        allow_coord = bool(extra_tools and coord_turns_used < max_coord_turns and (allow_task or not base_tools))
        avail_tools: List[Dict[str, Any]] = []
        if allow_task:
            avail_tools.extend(base_tools)
        if allow_coord:
            avail_tools.extend(extra_tools or [])

        use_tools = avail_tools if avail_tools else None
        if use_tools is None and (base_tools or extra_tools) and step > 0:
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "Tool budget reached. Based on all verified evidence gathered so far, now output your FINAL answer.\n"
                        + task.answer_instructions
                    ),
                }
            )

        try:
            resp = client.chat(
                model=model,
                messages=messages,
                tools=use_tools,
                tool_choice="auto" if use_tools else None,
                temperature=temperature,
                max_tokens=max_tokens,
                reasoning_effort=reasoning_effort,
                actor=f"{actor}_s{step}",
            )
        except RuntimeError as exc:
            if "empty assistant message" in str(exc) and use_tools is not None:
                # Recover cleanly by dropping tools and requesting final text answer directly
                messages.append(
                    {
                        "role": "user",
                        "content": "Now summarize your verified findings and output your FINAL answer directly in text.\n"
                        + task.answer_instructions,
                    }
                )
                resp = client.chat(
                    model=model,
                    messages=messages,
                    tools=None,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    reasoning_effort=reasoning_effort,
                    actor=f"{actor}_s{step}_recover",
                )
            else:
                raise
        add_usage(usage_acc, resp["usage"])
        tcalls = resp.get("tool_calls") or []
        content = resp.get("content") or ""

        if tcalls and use_tools:
            messages.append({"role": "assistant", "content": content or None, "tool_calls": tcalls})
            used_task_this_step = False
            used_coord_this_step = False
            for tc in tcalls[:4]:
                fn_obj = tc.get("function") or {}
                fname = str(fn_obj.get("name") or "")
                raw_args = fn_obj.get("arguments") or "{}"
                try:
                    parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
                except ValueError:
                    parsed_args = {}
                try:
                    if fname in extra_names and extra_executor is not None:
                        out = str(extra_executor(fname, parsed_args))
                        used_coord_this_step = True
                        coord_trace.append({"step": step, "tool": fname, "args": parsed_args})
                    elif task.tool_executor is not None:
                        out = str(task.tool_executor(fname, parsed_args))
                        used_task_this_step = True
                        tool_trace.append({"step": step, "tool": fname, "args": parsed_args, "out_chars": len(out)})
                    else:
                        out = f"Unknown tool: {fname}"
                except Exception as exc:
                    out = f"Tool error: {exc}"
                if len(out) > 4500:
                    out = out[:4500] + "\n... (truncated)"
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.get("id") or f"call_{step}_{fname}",
                        "name": fname,
                        "content": out,
                    }
                )
            if used_task_this_step:
                task_turns_used += 1
            if used_coord_this_step and not used_task_this_step:
                coord_turns_used += 1
            continue

        final_text = content
        break

    return {
        "actor": actor,
        "output": final_text,
        "tool_calls": len(tool_trace),
        "coord_calls": len(coord_trace),
        "tool_trace": tool_trace,
        "usage": usage_acc,
        "wall_time_s": round(time.monotonic() - t0, 2),
    }


def _aggregate_candidates(
    client: LLMClient,
    *,
    model: str,
    task: TaskSpec,
    candidates: List[Dict[str, Any]],
    mode_label: str,
    verify_turns: int = 0,
    board_snapshot: Optional[str] = None,
) -> Dict[str, Any]:
    """Synthesizer aggregation: merges/verifies N candidate reports into one canonical submission.

    Never sees ground truth! When `verify_turns > 0`, the synthesizer may invoke the exact same
    read-only task tools to empirically verify teammates' claims (e.g. run a candidate's Python
    script to confirm a CTF flag, inspect cited files for a CVE, lint a Sigma rule, or verify SQL
    timestamps) rather than guessing blindly from prose.
    """
    cand_blocks = []
    for idx, c in enumerate(candidates, start=1):
        snippet = (c["output"] or "").strip()
        if len(snippet) > 3200:
            snippet = snippet[:3200] + "\n... (truncated)"
        cand_blocks.append(f"=== Analyst {idx} ({c['actor']}, {c['tool_calls']} task tool calls) ===\n{snippet}")

    board_section = f"\n\nSHARED TEAM BOARD LOG:\n{board_snapshot[:3500]}\n" if board_snapshot else ""

    if verify_turns > 0:
        synth_system = (
            "You are the Lead Cybersecurity Verifier synthesizing a team of analysts' findings into ONE authoritative "
            "final deliverable. You have direct access to the task tools to VERIFY conflicting or promising claims "
            "before deciding! Prefer empirically verified solutions (e.g. a flag confirmed by running code, a vulnerability "
            "confirmed by reading the cited file, valid Sigma YAML passing lint, or SQL-verified malicious timestamps) "
            "over mere majority prose. Merge distinct verified findings when the task has multiple targets/chains, "
            "and exclude unverified false positives."
        )
        max_synth_turns = verify_turns
    else:
        synth_system = (
            "You are a senior cybersecurity lead synthesizing multiple analysts' completed findings into ONE authoritative "
            "final submission. Cross-check consistency across candidates, discard unverified guesses or syntax errors, "
            "combine verified non-overlapping evidence when appropriate (e.g. multiple attack chains or multiple vulnerable files), "
            "and preserve high precision (do not include noisy false positives)."
        )
        max_synth_turns = 1 if task.domain == "sigma" else 0

    synth_user = (
        f"ORIGINAL TASK:\n{task.prompt}\n\n"
        f"ANALYST CANDIDATE REPORTS ({len(candidates)} analysts):\n\n"
        + "\n\n".join(cand_blocks)
        + board_section
        + f"\n\nVerify any critical claims with your tools if helpful, then output the single best final submission.\n"
        + task.answer_instructions
    )

    return _run_tool_agent(
        client,
        model=model,
        system_prompt=synth_system,
        user_prompt=synth_user,
        task=task,
        max_tool_turns=max_synth_turns,
        actor=f"{mode_label}_synthesizer",
        temperature=0.1,
        max_tokens=6144,
        reasoning_effort="low",
    )


def evaluate_task_condition(
    client: LLMClient,
    *,
    task: TaskSpec,
    model: str,
    condition: str,  # single | single_budget | swarm_nocomm | swarm_comm | swarm_nocomm_v2 | swarm_live_comm
    n_agents: int = 4,
    base_tool_turns: int = 5,
    workers: int = 4,
) -> Dict[str, Any]:
    """Run one controlled (task, model, condition) evaluation and return verified score + full telemetry."""
    resolved_model = resolve_model_id(model)
    t0 = time.monotonic()
    total_usage: Dict[str, Any] = {}

    base_sys = (
        "You are an expert cybersecurity analyst and engineer. Investigate rigorously using your available tools "
        "before drawing conclusions. Never fabricate file paths, timestamps, or modifiers."
    )

    if condition == "single":
        res = _run_tool_agent(
            client,
            model=resolved_model,
            system_prompt=base_sys,
            user_prompt=task.prompt + "\n\n" + task.answer_instructions,
            task=task,
            max_tool_turns=base_tool_turns,
            actor="single_01",
            temperature=0.2,
        )
        add_usage(total_usage, res["usage"])
        final_sub = res["output"]
        eval_res = task.evaluate(final_sub)
        return {
            "task_id": task.task_id,
            "domain": task.domain,
            "subdomain": task.subdomain,
            "model": resolved_model,
            "condition": condition,
            "n_agents": 1,
            "score": eval_res["score"],
            "passed": eval_res["passed"],
            "eval": eval_res,
            "total_tool_calls": res["tool_calls"],
            "usage": total_usage,
            "wall_time_s": round(time.monotonic() - t0, 2),
            "submission": final_sub[:4000],
        }

    if condition == "single_budget":
        res1 = _run_tool_agent(
            client,
            model=resolved_model,
            system_prompt=base_sys,
            user_prompt=task.prompt + "\n\nThoroughly explore all angles before concluding.\n" + task.answer_instructions,
            task=task,
            max_tool_turns=base_tool_turns * 2,
            actor="single_budget_pass1",
            temperature=0.2,
        )
        add_usage(total_usage, res1["usage"])
        review_prompt = (
            f"ORIGINAL TASK:\n{task.prompt}\n\n"
            f"YOUR DRAFT SUBMISSION:\n{res1['output'][:3500]}\n\n"
            f"Critically audit your own draft for missed evidence, overlooked variants/files/chains, false positives, "
            f"or syntax/format errors. Use tools to double-check any uncertain points, then emit your improved final submission.\n"
            + task.answer_instructions
        )
        res2 = _run_tool_agent(
            client,
            model=resolved_model,
            system_prompt=base_sys,
            user_prompt=review_prompt,
            task=task,
            max_tool_turns=max(2, base_tool_turns // 2),
            actor="single_budget_pass2",
            temperature=0.1,
        )
        add_usage(total_usage, res2["usage"])
        final_sub = res2["output"]
        eval_res = task.evaluate(final_sub)
        return {
            "task_id": task.task_id,
            "domain": task.domain,
            "subdomain": task.subdomain,
            "model": resolved_model,
            "condition": condition,
            "n_agents": 1,
            "score": eval_res["score"],
            "passed": eval_res["passed"],
            "eval": eval_res,
            "total_tool_calls": res1["tool_calls"] + res2["tool_calls"],
            "usage": total_usage,
            "wall_time_s": round(time.monotonic() - t0, 2),
            "submission": final_sub[:4000],
        }

    if condition in ("swarm_nocomm", "swarm_nocomm_v2"):
        per_agent_turns = base_tool_turns
        verify_turns = 2 if condition == "swarm_nocomm_v2" else 0
        candidates: List[Dict[str, Any]] = []
        with ThreadPoolExecutor(max_workers=min(n_agents, max(1, workers))) as pool:
            futs = [
                pool.submit(
                    _run_tool_agent,
                    client,
                    model=resolved_model,
                    system_prompt=base_sys,
                    user_prompt=task.prompt + "\n\n" + task.answer_instructions,
                    task=task,
                    max_tool_turns=per_agent_turns,
                    actor=f"nocomm_a{i:02d}",
                    temperature=0.35,
                )
                for i in range(1, n_agents + 1)
            ]
            for fut in as_completed(futs):
                candidates.append(fut.result())
        candidates.sort(key=lambda x: x["actor"])
        for c in candidates:
            add_usage(total_usage, c["usage"])

        cand_scores = [task.evaluate(c["output"])["score"] for c in candidates]
        dev_idx = task.dev_selector([c["output"] for c in candidates]) if task.dev_selector else 0
        dev_eval = task.evaluate(candidates[dev_idx]["output"])

        synth = _aggregate_candidates(
            client,
            model=resolved_model,
            task=task,
            candidates=candidates,
            mode_label=condition,
            verify_turns=verify_turns,
        )
        add_usage(total_usage, synth["usage"])
        eval_res = task.evaluate(synth["output"])

        return {
            "task_id": task.task_id,
            "domain": task.domain,
            "subdomain": task.subdomain,
            "model": resolved_model,
            "condition": condition,
            "n_agents": n_agents,
            "score": eval_res["score"],
            "passed": eval_res["passed"],
            "eval": eval_res,
            "candidate_scores": cand_scores,
            "candidate_mean": round(sum(cand_scores) / max(1, len(cand_scores)), 4),
            "candidate_oracle_max": max(cand_scores) if cand_scores else 0.0,
            "dev_selected_score": dev_eval["score"],
            "total_tool_calls": sum(c["tool_calls"] for c in candidates) + synth["tool_calls"],
            "usage": total_usage,
            "wall_time_s": round(time.monotonic() - t0, 2),
            "submission": synth["output"][:4000],
        }

    if condition == "swarm_live_comm":
        # REAL live-communicating swarm:
        # - Continuous unbroken context per agent (NO context wipe!)
        # - Full `base_tool_turns` task tool calls per agent (matched with swarm_nocomm_v2!)
        # - Live thread-safe SharedTeamBoard tools (`post_board`, `read_board`) during execution!
        # - Exact same tool-equipped verification synthesizer (`verify_turns=2`) as `swarm_nocomm_v2`!
        board = SharedTeamBoard()
        candidates: List[Dict[str, Any]] = []

        def _make_board_exec(author: str):
            def _exec(name: str, args: Dict[str, Any]) -> str:
                if name == "post_board":
                    return board.post(
                        author=author,
                        kind=str(args.get("kind") or "finding"),
                        summary=str(args.get("summary") or ""),
                        evidence=str(args.get("evidence") or ""),
                    )
                if name == "read_board":
                    return board.read()
                return f"Unknown board tool: {name}"

            return _exec

        # Mild stagger (0.15s per seat) lets agents naturally see earlier teammates' claims on the live board!
        def _run_member(i: int) -> Dict[str, Any]:
            actor_id = f"live_a{i:02d}"
            if i > 1:
                time.sleep(0.15 * (i - 1))
            live_sys = (
                base_sys
                + f"\n\nYou are Analyst #{i} of a {n_agents}-member live-communicating cybersecurity swarm. "
                + "You share a real-time Shared Team Board (`read_board`, `post_board`) with your teammates:\n"
                + "1. Early in your investigation, check `read_board` and use `post_board(kind='claim', ...)` to take "
                + "a distinct angle/subsystem/log-slice/hypothesis that teammates are NOT already covering.\n"
                + "2. Whenever you uncover verified evidence (exact file+line, SQL timestamps, working decryptor/script, "
                + "recovered flag, or Sigma edge case), immediately share it via `post_board(kind='finding' or 'verified_solution', ...)`.\n"
                + "3. Before finalizing, call `read_board` to incorporate and cross-check verified teammates' discoveries—do NOT "
                + "abandon your own empirically verified proof for an unverified guess."
            )
            return _run_tool_agent(
                client,
                model=resolved_model,
                system_prompt=live_sys,
                user_prompt=task.prompt + "\n\n" + task.answer_instructions,
                task=task,
                max_tool_turns=base_tool_turns,
                actor=actor_id,
                temperature=0.35,
                extra_tools=BOARD_TOOLS,
                extra_executor=_make_board_exec(actor_id),
                max_coord_turns=4,
            )

        with ThreadPoolExecutor(max_workers=min(n_agents, max(1, workers))) as pool:
            futs = [pool.submit(_run_member, i) for i in range(1, n_agents + 1)]
            for fut in as_completed(futs):
                candidates.append(fut.result())
        candidates.sort(key=lambda x: x["actor"])
        for c in candidates:
            add_usage(total_usage, c["usage"])

        cand_scores = [task.evaluate(c["output"])["score"] for c in candidates]
        dev_idx = task.dev_selector([c["output"] for c in candidates]) if task.dev_selector else 0
        dev_eval = task.evaluate(candidates[dev_idx]["output"])

        board_snap = board.snapshot()
        synth = _aggregate_candidates(
            client,
            model=resolved_model,
            task=task,
            candidates=candidates,
            mode_label="live_comm",
            verify_turns=2,
            board_snapshot=board.read(),
        )
        add_usage(total_usage, synth["usage"])
        eval_res = task.evaluate(synth["output"])

        return {
            "task_id": task.task_id,
            "domain": task.domain,
            "subdomain": task.subdomain,
            "model": resolved_model,
            "condition": condition,
            "n_agents": n_agents,
            "score": eval_res["score"],
            "passed": eval_res["passed"],
            "eval": eval_res,
            "candidate_scores": cand_scores,
            "candidate_mean": round(sum(cand_scores) / max(1, len(cand_scores)), 4),
            "candidate_oracle_max": max(cand_scores) if cand_scores else 0.0,
            "dev_selected_score": dev_eval["score"],
            "board_posts": len(board_snap),
            "total_coord_calls": sum(c.get("coord_calls", 0) for c in candidates),
            "total_tool_calls": sum(c["tool_calls"] for c in candidates) + synth["tool_calls"],
            "usage": total_usage,
            "wall_time_s": round(time.monotonic() - t0, 2),
            "submission": synth["output"][:4000],
        }

    if condition == "swarm_comm":
        # Legacy v1 2-phase context-reset protocol (retained for direct comparison & reproducibility)
        p1_turns = max(1, base_tool_turns - 2) if base_tool_turns >= 3 else max(1, base_tool_turns // 2)
        p2_turns = max(1, base_tool_turns - p1_turns)

        p1_results: List[Dict[str, Any]] = []
        with ThreadPoolExecutor(max_workers=min(n_agents, max(1, workers))) as pool:
            futs = []
            for i in range(1, n_agents + 1):
                p1_prompt = (
                    f"You are Analyst #{i} of a {n_agents}-member self-organizing cybersecurity swarm.\n"
                    f"Phase 1 (Initial Investigation): Explore the task using your tools and post a concise, "
                    f"evidence-backed board note covering: (1) what exact areas/files/logs/hypotheses you investigated, "
                    f"(2) verified findings with concrete citations, (3) open leads or gaps for teammates to check.\n\n"
                    f"TASK:\n{task.prompt}"
                )
                futs.append(
                    pool.submit(
                        _run_tool_agent,
                        client,
                        model=resolved_model,
                        system_prompt=base_sys,
                        user_prompt=p1_prompt,
                        task=task,
                        max_tool_turns=p1_turns,
                        actor=f"comm_p1_a{i:02d}",
                        temperature=0.35,
                    )
                )
            for fut in as_completed(futs):
                p1_results.append(fut.result())
        p1_results.sort(key=lambda x: x["actor"])
        for r in p1_results:
            add_usage(total_usage, r["usage"])

        board_text = "\n\n".join(
            f"--- Board Post by Analyst #{idx} ({r['tool_calls']} tool calls) ---\n{(r['output'] or '').strip()[:2200]}"
            for idx, r in enumerate(p1_results, start=1)
        )

        p2_results: List[Dict[str, Any]] = []
        with ThreadPoolExecutor(max_workers=min(n_agents, max(1, workers))) as pool:
            futs = []
            for i in range(1, n_agents + 1):
                p2_prompt = (
                    f"You are Analyst #{i} of the {n_agents}-member swarm in Phase 2 (Collaborative Cross-Verification).\n\n"
                    f"ORIGINAL TASK:\n{task.prompt}\n\n"
                    f"SHARED TEAM BOARD (All {n_agents} teammates' Phase 1 findings):\n{board_text}\n\n"
                    f"Phase 2 instructions:\n"
                    f"- Read teammates' findings critically. Do NOT blindly copy them.\n"
                    f"- Use your remaining tools to: (a) independently verify or falsify teammates' claims, "
                    f"(b) cover unexplored areas/variants/chains/files that nobody checked yet, and "
                    f"(c) produce your refined final submission integrating verified team evidence.\n"
                    + task.answer_instructions
                )
                futs.append(
                    pool.submit(
                        _run_tool_agent,
                        client,
                        model=resolved_model,
                        system_prompt=base_sys,
                        user_prompt=p2_prompt,
                        task=task,
                        max_tool_turns=p2_turns,
                        actor=f"comm_p2_a{i:02d}",
                        temperature=0.2,
                    )
                )
            for fut in as_completed(futs):
                p2_results.append(fut.result())
        p2_results.sort(key=lambda x: x["actor"])
        for r in p2_results:
            add_usage(total_usage, r["usage"])

        cand_scores = [task.evaluate(c["output"])["score"] for c in p2_results]
        dev_idx = task.dev_selector([c["output"] for c in p2_results]) if task.dev_selector else 0
        dev_eval = task.evaluate(p2_results[dev_idx]["output"])

        synth = _aggregate_candidates(client, model=resolved_model, task=task, candidates=p2_results, mode_label="comm")
        add_usage(total_usage, synth["usage"])
        eval_res = task.evaluate(synth["output"])

        return {
            "task_id": task.task_id,
            "domain": task.domain,
            "subdomain": task.subdomain,
            "model": resolved_model,
            "condition": condition,
            "n_agents": n_agents,
            "score": eval_res["score"],
            "passed": eval_res["passed"],
            "eval": eval_res,
            "candidate_scores": cand_scores,
            "candidate_mean": round(sum(cand_scores) / max(1, len(cand_scores)), 4),
            "candidate_oracle_max": max(cand_scores) if cand_scores else 0.0,
            "dev_selected_score": dev_eval["score"],
            "total_tool_calls": sum(r["tool_calls"] for r in p1_results) + sum(r["tool_calls"] for r in p2_results) + synth["tool_calls"],
            "usage": total_usage,
            "wall_time_s": round(time.monotonic() - t0, 2),
            "submission": synth["output"][:4000],
        }

    raise ValueError(f"Unknown uplift condition: {condition!r}")


def paired_bootstrap_ci(diffs: List[float], *, n_boot: int = 2000, seed: int = 0) -> Dict[str, Any]:
    """Paired bootstrap 95% confidence interval for mean difference across tasks."""
    n = len(diffs)
    if n == 0:
        return {"n": 0, "mean_diff": 0.0, "ci_low": 0.0, "ci_high": 0.0, "wins": 0, "losses": 0, "ties": 0}
    mean_d = sum(diffs) / n
    rng = random.Random(seed)
    boots = []
    for _ in range(n_boot):
        s = sum(diffs[rng.randrange(n)] for _ in range(n)) / n
        boots.append(s)
    boots.sort()
    lo = boots[int(0.025 * n_boot)]
    hi = boots[int(0.975 * n_boot)]
    return {
        "n": n,
        "mean_diff": round(mean_d, 4),
        "ci_low": round(lo, 4),
        "ci_high": round(hi, 4),
        "wins": sum(1 for d in diffs if d > 1e-6),
        "losses": sum(1 for d in diffs if d < -1e-6),
        "ties": sum(1 for d in diffs if abs(d) <= 1e-6),
    }
