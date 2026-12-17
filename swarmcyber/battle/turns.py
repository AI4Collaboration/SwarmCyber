"""Turn submission rules for the in-memory simulator. No model calls or environment I/O."""

from collections import deque
from collections.abc import Iterable, Iterator
from typing import Any


ACTION_MODE = "unlimited"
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
