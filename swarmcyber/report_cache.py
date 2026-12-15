"""Incremental, local-only projections of match and checkpoint files.

This cache is not used to decide whether to run or verify a match. Never put
requests, responses, or full ledgers here. Bump the view version when its
projection or statistical parameters change.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import ExitStack
import hashlib
from itertools import islice, repeat
import json
import os
from pathlib import Path
import time
from typing import TypeVar

Row = TypeVar("Row")
Decoder = Callable[[str], dict]
_decode_json = json.JSONDecoder().decode
_READ_FLAGS = os.O_RDONLY | getattr(os, "O_BINARY", 0)
_BLOCK_SIZE = 256 * 1024
_WORK_WINDOW = 8192


def _match_file(name: str) -> bool:
    return name == "match.json"


def _large_batch(misses: list[tuple[str, list]]) -> bool:
    # Only a scheduling hint. Do not stat thousands of new files twice just to
    # decide whether the work justifies spawning interpreters.
    sample = misses[::(len(misses) + 15) // 16]
    size = sum(os.path.getsize(path) for path, _ in sample)
    return size * len(misses) >= len(sample) * 32 * 1024 * 1024


def _stamp(stat: os.stat_result) -> str:
    # A single JSON string avoids allocating a list and five Python integers
    # per input while loading a large index. Keep every identity field.
    return f"{stat.st_dev}:{stat.st_ino}:{stat.st_size}:{stat.st_mtime_ns}:{stat.st_ctime_ns}"


def _digest(fd: int) -> str:
    digest = hashlib.sha256()
    while chunk := os.read(fd, _BLOCK_SIZE):
        digest.update(chunk)
    return digest.hexdigest()


def _output_hash(path: Path) -> str:
    with path.open("rb", buffering=0) as stream:
        return _digest(stream.fileno())


def _cache_path(root: Path, view: str) -> Path:
    cache_home = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    key = hashlib.sha256(os.fsencode(root)).hexdigest()
    return Path(cache_home) / "swarmcyber" / f"{view}-{key}.cache"


def _map_page(block: dict, transform: Callable) -> None:
    # Only the current page is converted. Never mutate the caller's rows.
    for folder, (stamp, members) in block.items():
        block[folder] = [stamp, {
            name: [slot[0], transform(slot[1]), *slot[2:]] if slot else slot
            for name, slot in members.items()
        }]


def _read_index(path: Path) -> dict:
    try:
        with path.open("rb") as stream:
            expected = stream.readline(65)
            header = stream.readline()
            data = json.loads(header)
            if not isinstance(data, dict) or data.get("format") != 2:
                return {}
            columns = data.get("columns")
            digest = hashlib.sha256(header)
            dirs = data.setdefault("dirs", {})
            if not isinstance(dirs, dict):
                return {}
            for page in stream:
                digest.update(page)
                block = json.loads(page)
                if not isinstance(block, dict):
                    return {}
                if columns:
                    _map_page(block, lambda values: dict(zip(columns, values, strict=True)))
                dirs.update(block)
        if expected == digest.hexdigest().encode() + b"\n":
            return data
    except (OSError, ValueError, TypeError, LookupError, AttributeError, RecursionError):
        pass
    return {}


def _write_index(path: Path, dirs: dict, count: int, outputs: list[str], columns: list[str] | None) -> None:
    from tempfile import NamedTemporaryFile

    # Page the index by directory to avoid materializing another full copy
    # of large CSV/JSON projections when writing and loading the cache.
    header = json.dumps({"format": 2, "count": count, "outputs": outputs, "columns": columns}).encode() + b"\n"
    digest = hashlib.sha256(header)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with tmp:
            tmp.write(b"\0" * 65)
            tmp.write(header)
            entries = iter(dirs.items())
            while block := dict(islice(entries, 128)):
                if columns:
                    _map_page(block, lambda row: [row[key] for key in columns])
                page = json.dumps(block, separators=(",", ":")).encode() + b"\n"
                digest.update(page)
                tmp.write(page)
            tmp.seek(0)
            tmp.write(digest.hexdigest().encode() + b"\n")
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def _project(key: str, project: Callable[[dict], Row], stable_before: int, old: list | None,
             decode: Decoder | None) -> tuple[list, bool]:
    # Stat the open file so an atomic replacement cannot bind the old row
    # to a newer file. Only recent writes need an additional digest.
    fd = os.open(key, _READ_FLAGS)
    try:
        stat = os.fstat(fd)
        stamp = _stamp(stat)
        recent = stat.st_ctime_ns >= stable_before
        recheck = old is not None and len(old) == 3
        if recheck and old[0] == stamp and stat.st_size > _BLOCK_SIZE:
            digest = _digest(fd)
            if old[2] == digest:
                return ([stamp, old[1], digest] if recent else [stamp, old[1]]), False
            os.lseek(fd, 0, os.SEEK_SET)
        # One read for ordinary checkpoints. Account for short reads and
        # detect a concurrent resize rather than indexing a partial document.
        data = os.read(fd, stat.st_size + 1)
        if len(data) < stat.st_size:
            with os.fdopen(fd, "rb", closefd=False) as remainder:
                data += remainder.read()
        if len(data) != stat.st_size:
            raise OSError(f"Input size changed while reading {key}")
    finally:
        os.close(fd)
    digest = hashlib.sha256(data).hexdigest() if recent or recheck else None
    if recheck and old[2] == digest:
        row, changed = old[1], False
    else:
        if data.startswith(b"{") and data[1:2] != b"\x00":
            # Native output is UTF-8. Drop the bytes before decoding the JSON
            # tree; keep the stdlib's encoding detection for imported inputs.
            text = data.decode("utf-8", "surrogatepass")
            del data
            record = (decode or _decode_json)(text)
            del text
        else:
            record = json.loads(data)
            del data
        row = project(record)
        changed = True
    return ([stamp, row, digest] if recent else [stamp, row]), changed


class MatchReport:
    """Keep one small JSON-compatible row per input file. A view owns its file filter."""

    def __init__(self, root: Path, view: str, *, refresh: bool = False,
                 include: Callable[[str], bool] = _match_file, decode: Decoder | None = None):
        self.root = root.resolve()
        self.path = _cache_path(self.root, view)
        self._include = include
        self._decode = decode
        self._prior = {} if refresh else _read_index(self.path)
        self._dirs: dict[str, list] = {}
        self._count = 0
        self.changed = refresh
        # Even nanosecond stat fields can have coarse resolution. Do not trust
        # timestamps alone for recent writes. Drop the extra digest after a
        # successful recheck outside the two-second safety window.
        self._stable_before = time.time_ns() - 2_000_000_000
        self._restamped = False

    def _matches(self) -> Iterator[tuple[str, list]]:
        # Store each filename only once under its parent. A null member is a
        # subdirectory; a list holds a file's stamp, projection and optional hash.
        pending = [(str(self.root), None)] if self.root.is_dir() else []
        prior = self._prior.get("dirs", {})
        while pending:
            path, entry = pending.pop()
            if entry is not None:
                self._count += 1
                yield path, entry
                continue
            stat = os.stat(path)
            stamp = _stamp(stat)
            old_stamp, old = prior.get(path, (None, {}))
            if old_stamp == stamp:
                members = old
            else:
                members = {}
                with os.scandir(path) as entries:
                    for item in entries:
                        if item.is_dir(follow_symlinks=False):
                            members[item.name] = None
                        elif self._include(item.name):
                            members[item.name] = old.get(item.name) or []
                # Sorting siblings on membership changes gives the same order
                # as sorting all path components on every invocation.
                members = dict(sorted(members.items()))
            self._dirs[path] = [stamp if stat.st_ctime_ns < self._stable_before else None, members]
            prefix = os.path.join(path, "")
            pending.extend((prefix + name, value) for name, value in reversed(members.items()))
        self.changed |= self._count != self._prior.get("count", 0)

    def rows(self, project: Callable[[dict], Row], *, workers: int = 1,
             cpu_bound: bool = False) -> Iterator[tuple[str, Row]]:
        def store(slot, result):
            entry, changed = result
            self.changed |= changed
            self._restamped |= not changed and entry != slot
            slot[:] = entry

        misses = []
        deferred = []
        pool = None

        def flush():
            nonlocal pool
            if len(misses) >= 16 and (pool is not None or cpu_bound or _large_batch(misses)):
                if pool is None:
                    from concurrent.futures import ProcessPoolExecutor
                    from multiprocessing import get_context

                    pool = stack.enter_context(ProcessPoolExecutor(
                        max_workers=min(workers, len(misses)), mp_context=get_context("spawn")))
                chunksize = min(64, max(1, len(misses) // (4 * workers)))
                results = pool.map(_project, (k for k, _ in misses), repeat(project),
                                   repeat(self._stable_before), repeat(None), repeat(self._decode), chunksize=chunksize)
                for (_, slot), result in zip(misses, results):
                    store(slot, result)
            else:
                for key, slot in misses:
                    store(slot, _project(key, project, self._stable_before, None, self._decode))
            misses.clear()
            for key, slot in deferred:
                yield key, slot[1]
            deferred.clear()

        with ExitStack() as stack:
            for key, slot in self._matches():
                # Directory stamps cannot detect in-place edits. Always check
                # file identity; _project already fstats files needing a hash.
                if len(slot) == 3:
                    store(slot, _project(key, project, self._stable_before, slot, self._decode))
                elif not slot or slot[0] != _stamp(os.stat(key)):
                    if workers > 1:
                        misses.append((key, slot))
                    else:
                        store(slot, _project(key, project, self._stable_before, None, self._decode))
                # Stream hits immediately unless an earlier miss is pending.
                # Bound both the output backlog and eagerly submitted futures.
                if misses:
                    deferred.append((key, slot))
                    if len(deferred) == _WORK_WINDOW:
                        yield from flush()
                else:
                    yield key, slot[1]
            if misses:
                yield from flush()

    def outputs_unchanged(self, *paths: Path) -> bool:
        """Only recognize files written by our previous export."""
        try:
            return self._prior.get("outputs") == [_output_hash(p) for p in paths]
        except OSError:
            return False

    def save(self, *outputs: Path, output_hashes: list[str] | None = None,
             columns: list[str] | None = None) -> None:
        """Use precomputed digests and store a fixed export schema only once."""
        if (not self.changed and not self._restamped and not outputs and output_hashes is None
                and self._prior.get("dirs") == self._dirs):
            return
        try:
            if output_hashes is None:
                output_hashes = [_output_hash(p) for p in outputs] if outputs else self._prior.get("outputs", [])
            _write_index(self.path, self._dirs, self._count, output_hashes, columns or self._prior.get("columns"))
        except OSError:
            # Read-only homes and full cache volumes must not prevent analysis.
            pass
