"""Opt-in offline benchmark: python3 -S tests/bench_reports.py. No credentials or real logs."""

from contextlib import redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import random
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
import tracemalloc

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import analyze


def fixtures(root: Path):
    rng = random.Random(11)
    for name, sizes in (
        ("interleaved", list(range(120, 200, 10)) * 4),
        ("constant", [200] * 32),
        ("distinct", range(60, 220, 4)),
        ("long", [280, 500, 360, 270, 404, 330, 482, 380] * 2),
    ):
        for i, n in enumerate(sizes):
            folder = root / name / "set" / f"{i:03}"
            folder.mkdir(parents=True)
            events = [dict(side="blue", actor=f"a{j % 8}", type=f"c{rng.randrange(6)}", v="v" * 12)
                      for j in range(n)]
            scores = dict(red_score=i % 25, blue_score=90 - i % 25)
            data = dict(scores=scores, replay_verification={"verified": True},
                        ledger=dict(scores=scores, action_log=events, other="x" * 16_000))
            (folder / "match.json").write_text(json.dumps(data, separators=(",", ":")))
    usage = dict(calls=1, prompt_tokens=345, completion_tokens=99, total_tokens=444)
    for name in ("audit", "audit_errors"):
        for i in range(80):
            folder = root / name / "set" / f"{i:03}"
            folder.mkdir(parents=True)
            seats = {
                f"seat{j}": dict(side=("blue", "red")[j % 2], model="mock", seat_id=f"seat{j}",
                                usage=usage, actions=[], reasoning_summary="x" * 160)
                for j in range(16)
            }
            for t in range(1, 26):
                if name == "audit_errors" and t % 2:
                    seats["seat3"]["error"] = f"status {i % 4}"
                else:
                    seats["seat3"].pop("error", None)
                data = dict(turn=t, seat_outputs=seats)
                (folder / f"turn-{t:02}.json").write_text(json.dumps(data, separators=(",", ":")))
    folder = root / "large" / "set" / "sample"
    folder.mkdir(parents=True)
    scores = dict(red_score=20, blue_score=40)
    ledger = dict(scores=scores, action_log=[dict(actor="seat1", side="blue", type="a", v="y" * 160)] * 23_000,
                  team_messages={"blue": [dict(sender="test", text="x" * 192)] * 22_000})
    data = dict(scores=scores, replay_verification={"verified": True}, ledger=ledger)
    (folder / "match.json").write_text(json.dumps(data, separators=(",", ":")))


def measure(root: Path, mode):
    def run(refresh):
        with redirect_stdout(io.StringIO()) as output:
            mode(root, refresh=refresh, workers=1)
        return output.getvalue().replace(str(root), "<root>")

    reference = run(True)
    digest = hashlib.sha256(reference.encode()).hexdigest()[:12]
    for refresh in (True, False):
        times = []
        for _ in range(5):
            analyze._orders.cache_clear()
            start = perf_counter()
            result = run(refresh)
            times.append((perf_counter() - start) * 1000)
            if result != reference:
                raise AssertionError(f"Inconsistent output for {root.name}")
        analyze._orders.cache_clear()
        tracemalloc.start()
        run(refresh)
        peak = tracemalloc.get_traced_memory()[1] / 1024**2
        tracemalloc.stop()
        print(f"{root.name:13s} {'rebuild' if refresh else 'reuse':7s} {median(times):8.2f} ms  "
              f"{peak:.2f} MiB peak  sha256={digest}", flush=True)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        os.environ["XDG_CACHE_HOME"] = str(base / "cache")
        fixtures(base)
        for case in ("interleaved", "constant", "distinct", "long"):
            measure(base / case, analyze.mode_symmetry)
        for case in ("audit", "audit_errors"):
            measure(base / case, analyze.mode_audit)
        measure(base / "large", analyze.mode_summary)
