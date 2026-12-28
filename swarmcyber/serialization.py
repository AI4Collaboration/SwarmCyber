"""Stable JSON encodings shared by the simulator and the offline record tools."""

import hashlib
import json

_COMPACT_ENCODER = json.JSONEncoder(ensure_ascii=False, separators=(",", ":"))
_SORTED_COMPACT_ENCODER = json.JSONEncoder(sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def compact_json(value: object, *, sort_keys: bool = False) -> str:
    return (_SORTED_COMPACT_ENCODER if sort_keys else _COMPACT_ENCODER).encode(value)


def canonical_sha256(raw: object) -> str:
    return hashlib.sha256(compact_json(raw, sort_keys=True).encode("utf-8")).hexdigest()


def canonical_digest(obj: object) -> str:
    """The short identifier used by existing run keys and state digests."""
    return canonical_sha256(obj)[:16]
