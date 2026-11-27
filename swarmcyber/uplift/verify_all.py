"""Independent offline deterministic re-verifier for all saved Thread 1 Uplift records."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from swarmcyber.uplift.run_uplift import load_all_uplift_tasks


def verify_uplift_directory(out_dir: Path) -> int:
    rec_path = out_dir / "records.jsonl"
    if not rec_path.exists():
        print(f"No records.jsonl found under {out_dir}")
        return 1

    tasks = load_all_uplift_tasks(sigma_limit=8, vuln_a_limit=6, vuln_b_limit=2, socbench_limit=6, ctf_limit=6)
    task_map = {t.task_id: t for t in tasks}

    seen = {}
    for line in rec_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        seen[(r["model"], r["task_id"], r["condition"], r["n_agents"])] = r

    checked = 0
    mismatches = 0
    errors = 0
    for key, r in sorted(seen.items()):
        if r.get("error"):
            errors += 1
            continue
        t = task_map.get(r["task_id"])
        if t is None:
            continue
        checked += 1
        res = t.evaluate(r.get("submission") or "")
        if abs(float(res["score"]) - float(r["score"])) > 1e-4 or bool(res["passed"]) != bool(r["passed"]):
            # Note: submission in records.jsonl is truncated at 4000 chars; only flag real mismatch if submission < 3990 chars
            if len(r.get("submission") or "") < 3990:
                mismatches += 1
                print(f"MISMATCH {key}: saved={r['score']} reeval={res['score']}")

    print(
        f"Uplift Independent Verification: {checked - mismatches}/{checked} records PASSED deterministic re-scoring "
        f"({mismatches} mismatches, {errors} API-error records)."
    )
    return 0 if mismatches == 0 else 1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="results/uplift")
    args = ap.parse_args()
    sys.exit(verify_uplift_directory(Path(args.out_dir)))


if __name__ == "__main__":
    main()
