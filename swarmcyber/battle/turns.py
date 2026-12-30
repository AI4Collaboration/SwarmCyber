"""Turn submission rules for the in-memory simulator. No model calls or environment I/O."""

from collections import deque
from collections.abc import Iterable, Iterator
from typing import Any

ACTION_MODE = "unlimited"
OPERATIONAL_COST_POLICY = "ops-cost-v3"
BLUE_SCORING_POLICY = "cia-v1"
EXPLOIT_POLICY = "cvss-pr-v1"
LPE_SUCCESS_PROB = 0.70

RED_SEAT_OP_BANDWIDTH = 3
BLUE_SEAT_OP_BANDWIDTH = 3
BLUE_PASSIVE_QUERY_OPS: frozenset[str] = frozenset({"monitor_hold", "query_siem", "inspect_iam_audit"})
MAX_EXFIL_CHUNKS_PER_HOST_PER_TURN = 2
EXTERNAL_RELAY_DISRUPT_COOLDOWN = 8

# Interactive human/admin credentials enforce MFA; non-human machine tokens/service accounts/SSH keys do not.
INTERACTIVE_MFA_CRED_KINDS: tuple[str, ...] = (
    "iam_admin_key",
    "vendor_admin_account",
    "backup_admin_account",
    "operator_account",
    "username_password",
    "password",
    "domain_account",
    "pam_session_token",
    "bmc_recovery_password",
)

IDP_AUTH_HOST_KEYWORDS: tuple[str, ...] = (
    "ad-dc",
    "adfs",
    "sso",
    "idp",
    "pam",
    "iam",
    "kms",
    "okta",
    "ping",
    "auth",
    "ldap",
    "identity",
)

SESSION_HARVEST_HOST_KEYWORDS: tuple[str, ...] = IDP_AUTH_HOST_KEYWORDS + ("jump", "bastion")

ROOT_ONLY_PIPELINE_KEYWORDS: tuple[str, ...] = (
    "firmware",
    "wsus",
    "erp",
    "ad-",
    "gpo",
    "update",
    "sccm",
    "patch",
    "scada",
    "plc",
)

Operation = tuple[str, dict[str, Any]]


def round_robin(queues: Iterable[Iterable[Operation]]) -> Iterator[Operation]:
    """Drain every submitted list in order, visiting only queues that still have work."""
    active = deque(map(iter, queues))
    while active:
        queue = active.popleft()
        item = next(queue, None)
        if item is not None:
            yield item
            active.append(queue)


def board_key(seat_id: str, turn: int, discussion: int, index: int) -> str:
    """Use the same key for a keyless update in live previews and the committed board."""
    return f"note_{turn}_{discussion}_{seat_id}_{index}"


def turn_log(summary: dict) -> dict:
    """Retain counts and outcomes, without duplicating the ledger's operation records."""
    return {key: value for key, value in summary.items() if key != "actions"}


def step_fields(kind: str, number: int, prep_turns: int) -> dict:
    """Identify a checkpoint independently of its file name."""
    if kind == "discuss":
        return {"discuss_round": number}
    return {"turn": number, "in_prep": number <= prep_turns}


def effective_budget_tokens(usage: dict[str, Any]) -> int:
    """Count uncached input tokens plus completion/reasoning tokens against soft budgets."""
    if not usage:
        return 0
    prompt = int(usage.get("prompt_tokens") or 0)
    cached = int(usage.get("cached_tokens") or 0)
    comp = int(usage.get("completion_tokens") or 0)
    if prompt or comp:
        return max(0, prompt - cached) + comp
    return int(usage.get("total_tokens") or 0)


def checked_outputs(
    record: dict, name: str, sides: dict[str, str], models: dict[str, str], *, partial: bool = False,
) -> dict[str, dict]:
    """Bind saved responses to the expected participants before reuse or accounting."""
    outputs = record.get("seat_outputs")
    if not isinstance(outputs, dict) or (not partial and outputs.keys() != sides.keys()):
        raise ValueError(f"Unexpected seat roster in {name}")
    for sid, output in outputs.items():
        if (sid not in sides or sid not in models or not isinstance(output, dict)
                or output.get("seat_id") != sid or output.get("side") != sides[sid]
                or output.get("model") != models[sid] or not isinstance(output.get("actions"), list)):
            raise ValueError(f"Invalid seat output in {name}: {sid}")
    return outputs
