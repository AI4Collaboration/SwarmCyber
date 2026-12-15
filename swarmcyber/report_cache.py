"""Incremental, local-only projections of match and checkpoint files.

This cache is not used to decide whether to run or verify a match. Never put
requests, responses, or full ledgers here. Bump the view version when its
projection or statistical parameters change.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
import hashlib
import io
import json
import os
from pathlib import Path
import time
from typing import TypeVar

Row = TypeVar("Row")


def _match_file(name: str) -> bool:
    return name == "match.json"


def _large_batch(paths: list[str]) -> bool:
    # For small JSON projections spawning interpreters costs more than parsing.
    remaining = 32 * 1024 * 1024
    for path in paths:
        remaining -= os.path.getsize(path)
        if remaining <= 0:
            return True
    return False


def _stamp(stat: os.stat_result) -> list[int]:
    return [stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]


def _cache_path(root: Path, view: str) -> Path:
    cache_home = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    key = hashlib.sha256(os.fsencode(root)).hexdigest()
    return Path(cache_home) / "swarmcyber" / f"{view}-{key}.cache"


def _read_index(path: Path) -> dict:
    try:
        digest, payload = path.read_bytes().split(b"\n", 1)
        if digest == hashlib.sha256(payload).hexdigest().encode():
            data = json.loads(payload)
            if isinstance(data, dict):
                return data
    except (OSError, ValueError):
        pass
    return {}


def _write_index(path: Path, data: dict) -> None:
    from tempfile import NamedTemporaryFile

    payload = json.dumps(data, separators=(",", ":")).encode()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with tmp:
            tmp.write(hashlib.sha256(payload).hexdigest().encode() + b"\n")
            tmp.write(payload)
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def _project(key: str, project: Callable[[dict], Row], stable_before: int, old: list | None) -> tuple[list, bool]:
    # Stat the open file so an atomic replacement cannot bind the old row
    # to a newer file. Only recent writes need an additional digest.
    with open(key, "rb") as stream:
        stamp = _stamp(os.fstat(stream.fileno()))
        recent = stamp[-1] >= stable_before
        recheck = old is not None and len(old) == 3
        data = stream.read() if recent or recheck else None
        digest = hashlib.sha256(data).hexdigest() if data is not None else None
        if recheck and old[2] == digest:
            row, changed = old[1], False
        else:
            row, changed = project(json.load(stream if data is None else io.BytesIO(data))), True
    return ([stamp, row, digest] if recent else [stamp, row]), changed


class MatchReport:
    """Keep one small JSON-compatible row per input file. A view owns its file filter."""

    def __init__(self, root: Path, view: str, *, refresh: bool = False,
                 include: Callable[[str], bool] = _match_file):
        self.root = root.resolve()
        self.path = _cache_path(self.root, view)
        self._include = include
        self._prior = {} if refresh else _read_index(self.path)
        self._rows: dict[str, list] = {}
        self._dirs: dict[str, list] = {}
        self.changed = refresh
        # Even nanosecond stat fields can have coarse resolution. Do not trust
        # timestamps alone for recent writes. Drop the extra digest after a
        # successful recheck outside the two-second safety window.
        self._stable_before = time.time_ns() - 2_000_000_000
        self._restamped = False

    def _matches(self) -> Iterator[str]:
        # Directory metadata guards membership, not file contents. Recheck each
        # match below even when no files have been added, replaced or removed.
        if not self.root.is_dir():
            return
        pending = [str(self.root)]
        prior = self._prior.get("dirs", {})
        while pending:
            folder = pending.pop()
            stamp = _stamp(os.stat(folder))
            cached = prior.get(folder)
            if cached and cached[0] == stamp and isinstance(cached[2], list):
                _, children, names = cached
            else:
                children, names = [], []
                with os.scandir(folder) as entries:
                    for entry in entries:
                        if entry.is_dir(follow_symlinks=False):
                            children.append(entry.path)
                        elif self._include(entry.name):
                            names.append(entry.name)
            stable = stamp[-1] < self._stable_before
            self._dirs[folder] = [stamp if stable else None, children, names]
            pending.extend(children)
            for name in names:
                yield os.path.join(folder, name)

    def rows(self, project: Callable[[dict], Row], *, workers: int = 1,
             cpu_bound: bool = False) -> Iterator[tuple[str, Row]]:
        paths = sorted(self._matches(), key=lambda name: name.split(os.sep))
        prior = self._prior.get("rows", {})
        self.changed |= len(prior) != len(paths)

        def store(key, result):
            entry, changed = result
            self.changed |= changed
            self._restamped |= not changed and entry != prior[key]
            self._rows[key] = entry

        misses = []
        for key in paths:
            entry = prior.get(key)
            if entry is None or entry[0] != _stamp(os.stat(key)):
                misses.append(key)
            elif len(entry) == 3:
                # Still verify recently written bytes, but don't launch workers
                # for a checksum-only pass on a warm cache.
                store(key, _project(key, project, self._stable_before, entry))
            else:
                self._rows[key] = entry

        # Have workers open just their own files and return small rows. Keep
        # small updates in process and preserve sorted output in either case.
        if workers > 1 and len(misses) >= 16 and (cpu_bound or _large_batch(misses)):
            from concurrent.futures import ProcessPoolExecutor
            from itertools import repeat
            from multiprocessing import get_context

            # Avoid forking a caller with live threads or inherited client state.
            chunksize = min(64, max(1, len(misses) // (4 * workers)))
            with ProcessPoolExecutor(max_workers=min(workers, len(misses)), mp_context=get_context("spawn")) as pool:
                results = pool.map(_project, misses, repeat(project), repeat(self._stable_before),
                                   map(prior.get, misses), chunksize=chunksize)
                for key, result in zip(misses, results):
                    store(key, result)
        else:
            for key in misses:
                store(key, _project(key, project, self._stable_before, prior.get(key)))
        for key in paths:
            yield key, self._rows[key][1]

    def outputs_unchanged(self, *paths: Path) -> bool:
        """Only recognize files written by our previous export."""
        try:
            return self._prior.get("outputs") == [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
        except OSError:
            return False

    def save(self, *outputs: Path) -> None:
        if not self.changed and not self._restamped and not outputs and self._prior.get("dirs") == self._dirs:
            return
        try:
            digests = ([hashlib.sha256(p.read_bytes()).hexdigest() for p in outputs]
                       if outputs else self._prior.get("outputs", []))
            _write_index(self.path, {"dirs": self._dirs, "rows": self._rows, "outputs": digests})
        except OSError:
            # Read-only homes and full cache volumes must not prevent analysis.
            pass
