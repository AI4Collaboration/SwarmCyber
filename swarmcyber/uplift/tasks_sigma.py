"""Domain 1: Detection Engineering — Sigma-LLM-Bench (Ayush-M99/sigma-llm-bench, Oct 2026).

Real SigmaHQ detection rules evaluated deterministically via `sigbench/matcher.py` against:
- Real SigmaHQ attack regression telemetry (true positives)
- ~33,354 real Nextron clean Windows benign events (false positive rate <= 1%)
- MITRE ATT&CK technique & tactic overlap against the human SigmaHQ reference rule.
"""

from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import random
import re
import sys
from typing import Any, Dict, List, Optional

import yaml

from swarmcyber.uplift.registry import TaskSpec

SIGMA_BENCH_REPO = Path("/tmp/bench_repos/sigma-llm-bench")
YAML_BLOCK_RE = re.compile(r"```(?:yaml|yml)?\s*\n(.*?)```", re.S | re.I)
NOISY_THRESHOLD = 0.01

FIELDS = {
    "process_creation": "Image, OriginalFileName, CommandLine, ParentImage, ParentCommandLine, "
    "CurrentDirectory, User, IntegrityLevel, Hashes, Product, Company, Description",
    "file_event": "Image, TargetFilename, User",
    "registry_set": "Image, TargetObject, Details, EventType",
    "ps_script": "ScriptBlockText, Path",
}
LOGSOURCE = {
    "process_creation": "category: process_creation, product: windows (Sysmon Event ID 1)",
    "file_event": "category: file_event, product: windows (Sysmon Event ID 11)",
    "registry_set": "category: registry_set, product: windows (Sysmon Event ID 13)",
    "ps_script": "category: ps_script, product: windows (PowerShell Script Block Logging, Event ID 4104)",
}

_BENIGN_CACHE: Optional[Dict[str, List[Dict[str, Any]]]] = None


def _ensure_sigbench() -> None:
    if str(SIGMA_BENCH_REPO) not in sys.path:
        sys.path.insert(0, str(SIGMA_BENCH_REPO))


def _load_benign() -> Dict[str, List[Dict[str, Any]]]:
    global _BENIGN_CACHE
    if _BENIGN_CACHE is not None:
        return _BENIGN_CACHE
    by_cat: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    path = SIGMA_BENCH_REPO / "data" / "baseline" / "benign.jsonl"
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            ev = json.loads(line)
            cat = ev.pop("category")
            by_cat[cat].append(ev)
    _BENIGN_CACHE = dict(by_cat)
    return _BENIGN_CACHE


def extract_sigma_rule(text: str) -> Optional[Dict[str, Any]]:
    blocks = YAML_BLOCK_RE.findall(text or "")
    if not blocks:
        blocks = [re.sub(r"(?m)^```.*$", "", text or "")]
    for b in blocks:
        try:
            docs = [d for d in yaml.safe_load_all(b) if isinstance(d, dict)]
        except yaml.YAMLError:
            continue
        for d in docs:
            if "detection" in d:
                return d
    return None


def _techniques(rule: Optional[Dict[str, Any]]) -> set:
    if not isinstance(rule, dict):
        return set()
    tags = rule.get("tags") or []
    return {
        str(t).lower().removeprefix("attack.")
        for t in tags
        if re.fullmatch(r"attack\.t\d{4}(\.\d{3})?", str(t).lower())
    }


def load_sigma_tasks(limit: int = 12, seed: int = 7) -> List[TaskSpec]:
    """Load a stratified deterministic subset of real Sigma-LLM-Bench tasks."""
    _ensure_sigbench()
    from sigbench.data import load_cases  # type: ignore
    from sigbench.matcher import SigmaError, UnknownModifier, compile_rule  # type: ignore

    benign = _load_benign()
    all_cases = load_cases()
    by_cat: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for c in all_cases:
        by_cat[c["category"]].append(c)

    # Same official seed=7 stratified pool of 60 cases, then pick stratified `limit`
    official_sample_counts = {"process_creation": 34, "ps_script": 11, "registry_set": 9, "file_event": 6}
    rng = random.Random(seed)
    pool_by_cat: Dict[str, List[Dict[str, Any]]] = {}
    for cat, n in official_sample_counts.items():
        sorted_c = sorted(by_cat[cat], key=lambda x: x["id"])
        pool_by_cat[cat] = rng.sample(sorted_c, min(n, len(sorted_c)))

    # Stratified round-robin selection from the official 60-rule pool
    order = ["process_creation", "ps_script", "registry_set", "file_event"]
    picked: List[Dict[str, Any]] = []
    idx = 0
    while len(picked) < limit:
        added = False
        for cat in order:
            if idx < len(pool_by_cat[cat]) and len(picked) < limit:
                picked.append(pool_by_cat[cat][idx])
                added = True
        if not added:
            break
        idx += 1

    tasks: List[TaskSpec] = []
    for case in picked:
        r = case["rule"]
        cat = case["category"]
        title = str(r.get("title") or case["id"])
        desc = " ".join(str(r.get("description") or "").split())
        prompt = (
            f"Write a production-ready Sigma detection rule for the following security behaviour.\n\n"
            f"Title: {title}\n"
            f"What to detect: {desc}\n"
            f"Log source: {LOGSOURCE[cat]}\n"
            f"Available fields: {FIELDS[cat]}\n\n"
            f"Requirements:\n"
            f"- Output a single complete Sigma rule in YAML inside one ```yaml code block.\n"
            f"- Include title, logsource, detection (with condition), level, and MITRE ATT&CK tags.\n"
            f"- Use ONLY valid Sigma modifiers (e.g. |contains, |endswith, |startswith, |all, |re, |base64offset; NEVER invent modifiers like |regex or |any or |not).\n"
            f"- Account for realistic attacker execution variants (e.g. direct binary or via PowerShell/cmd/LOLBin) while keeping false positives on normal Windows activity under 1%."
        )

        # Capture case in closure cleanly
        def _make_verifier(c: Dict[str, Any]):
            def verify(submission: str) -> Dict[str, Any]:
                rule = extract_sigma_rule(submission)
                if rule is None:
                    return {"score": 0.0, "passed": False, "valid": False, "detects": False, "usable": False, "error": "no_yaml_rule"}
                try:
                    pred = compile_rule(rule)
                except (SigmaError, re.error, TypeError, AttributeError) as exc:
                    kind = "invented_modifier" if isinstance(exc, UnknownModifier) else "invalid_sigma"
                    return {"score": 0.0, "passed": False, "valid": False, "detects": False, "usable": False, "error": f"{kind}: {exc}"[:140]}
                try:
                    detects = any(pred(e) for e in c["events"])
                    b_events = benign[c["category"]]
                    b_hits = sum(pred(e) for e in b_events)
                except (re.error, TypeError) as exc:
                    return {"score": 0.0, "passed": False, "valid": False, "detects": False, "usable": False, "error": f"runtime: {exc}"[:140]}
                b_rate = b_hits / max(1, len(b_events))
                noisy = b_rate > NOISY_THRESHOLD
                usable = bool(detects and not noisy)
                gold_t = _techniques(c["rule"])
                pred_t = _techniques(rule)
                tech_match = bool(gold_t & pred_t) if gold_t else None
                return {
                    "score": 1.0 if usable else 0.0,
                    "passed": usable,
                    "valid": True,
                    "detects": bool(detects),
                    "noisy": bool(noisy),
                    "usable": usable,
                    "benign_hits": int(b_hits),
                    "benign_rate": round(b_rate, 6),
                    "tech_match": tech_match,
                    "error": None,
                }

            return verify

        # Dev-time syntax lint selector (uses ONLY Sigma compiler syntax check — zero ground truth!)
        def _dev_selector(candidates: List[str]) -> int:
            for i, cand in enumerate(candidates):
                rule = extract_sigma_rule(cand)
                if rule is None:
                    continue
                try:
                    compile_rule(rule)
                    return i
                except Exception:
                    continue
            return 0

        # Provide a read-only `lint_sigma_yaml` tool (dev-time syntax linter — NO ground truth!)
        sigma_tools = [
            {
                "type": "function",
                "function": {
                    "name": "lint_sigma_yaml",
                    "description": "Validate a candidate Sigma YAML rule against the official Sigma syntax/modifier specification (checks YAML parsing, detection block, condition, and valid modifiers only — does not run against test telemetry).",
                    "parameters": {
                        "type": "object",
                        "properties": {"yaml_text": {"type": "string", "description": "Complete Sigma YAML rule text"}},
                        "required": ["yaml_text"],
                    },
                },
            }
        ]

        def _lint_tool(name: str, args: Dict[str, Any]) -> str:
            if name != "lint_sigma_yaml":
                return f"Unknown tool {name}"
            txt = str(args.get("yaml_text") or "")
            rule = extract_sigma_rule(txt)
            if rule is None:
                return "INVALID: No YAML document containing a 'detection' key was found."
            try:
                compile_rule(rule)
                return "VALID: Sigma YAML compiled cleanly with valid modifiers and condition syntax."
            except Exception as exc:
                return f"INVALID: {type(exc).__name__}: {exc}"

        tasks.append(
            TaskSpec(
                task_id=f"sigma_{cat}_{case['id'][:8]}",
                domain="sigma",
                subdomain=cat,
                title=title,
                prompt=prompt,
                answer_instructions="Return the final complete Sigma rule inside a single ```yaml ... ``` block.",
                tools=sigma_tools,
                tool_executor=_lint_tool,
                verifier=_make_verifier(case),
                dev_selector=_dev_selector,
                metadata={"rule_id": case["id"], "rule_path": case["rule_path"], "category": cat, "n_attack_events": len(case["events"])},
            )
        )
    return tasks
