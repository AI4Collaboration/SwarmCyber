"""Atomic publication of local records, reports and cache files."""

from collections.abc import Iterator
from contextlib import contextmanager
import json
from pathlib import Path
from typing import BinaryIO

from swarmcyber.serialization import compact_json


@contextmanager
def atomic_output(path: Path) -> Iterator[BinaryIO]:
    """Replace the target only after a successful write and close in its directory."""
    from tempfile import NamedTemporaryFile

    temp = None
    try:
        with NamedTemporaryFile(mode="wb", dir=path.parent, suffix=".tmp", delete=False) as stream:
            temp = Path(stream.name)
            yield stream
        temp.replace(path)
    except BaseException:
        if temp is not None:
            temp.unlink(missing_ok=True)
        raise


def write_json(path: Path, value: object, *, pretty: bool = False, skip_unchanged: bool = False) -> bytes:
    """Return the published bytes so a checkpoint can be hashed without reopening it."""
    data = (json.dumps(value, indent=2, ensure_ascii=False) if pretty else compact_json(value)).encode("utf-8")
    if skip_unchanged and path.is_file() and path.read_bytes() == data:
        return data
    with atomic_output(path) as stream:
        stream.write(data)
    return data
