"""Unified task specification and deterministic verifier interface for Swarm Uplift evaluation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class TaskSpec:
    """One self-contained, deterministically verifiable cybersecurity task."""

    task_id: str
    domain: str  # sigma | vuln_loc | socbench | simbian | ctftiny
    subdomain: str
    title: str
    prompt: str
    answer_instructions: str
    tools: List[Dict[str, Any]] = field(default_factory=list)
    tool_executor: Optional[Callable[[str, Dict[str, Any]], str]] = None
    verifier: Optional[Callable[[str], Dict[str, Any]]] = None
    # Optional cheap programmatic candidate-quality heuristic (strictly WITHOUT ground truth!)
    # Used ONLY for `best_of_n` selection where valid dev-time checks exist (e.g., Sigma syntax lint!)
    dev_selector: Optional[Callable[[List[str]], int]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def evaluate(self, submission: str) -> Dict[str, Any]:
        if self.verifier is None:
            raise RuntimeError(f"Task {self.task_id} has no verifier")
        out = self.verifier(submission)
        # Guarantee canonical fields
        out.setdefault("score", 0.0)
        out.setdefault("passed", bool(out["score"] >= 0.999))
        return out
