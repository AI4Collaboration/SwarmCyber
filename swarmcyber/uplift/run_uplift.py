"""Parallel resumable runner & statistical analyzer for Thread 1 (Swarm Uplift across GLM, Kimi, DeepSeek)."""

from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import json
from pathlib import Path
import time
from typing import Any, Dict, List, Optional

from swarmcyber.llm_client import LLMClient, resolve_model_id
from swarmcyber.uplift.harness import evaluate_task_condition, paired_bootstrap_ci
from swarmcyber.uplift.registry import TaskSpec
from swarmcyber.uplift.tasks_ctf import load_ctftiny_tasks
from swarmcyber.uplift.tasks_sigma import load_sigma_tasks
from swarmcyber.uplift.tasks_simbian import load_simbian_tasks
from swarmcyber.uplift.tasks_socbench import load_socbench_tasks
from swarmcyber.uplift.tasks_vulns import load_vuln_loc_tasks


def load_all_uplift_tasks(
    *,
    domains: Optional[List[str]] = None,
    sigma_limit: int = 8,
    vuln_a_limit: int = 6,
    vuln_b_limit: int = 2,
    socbench_limit: int = 8,
    ctf_limit: int = 6,
) -> List[TaskSpec]:
    wanted = set(domains or ["sigma", "vuln_loc", "socbench", "simbian", "ctftiny"])
    tasks: List[TaskSpec] = []
    if "sigma" in wanted:
        tasks.extend(load_sigma_tasks(limit=sigma_limit))
    if "vuln_loc" in wanted:
        tasks.extend(load_vuln_loc_tasks(n_phase_a=vuln_a_limit, n_phase_b=vuln_b_limit))
    if "socbench" in wanted:
        tasks.extend(load_socbench_tasks(limit=socbench_limit))
    if "simbian" in wanted:
        tasks.extend(load_simbian_tasks())
    if "ctftiny" in wanted:
        tasks.extend(load_ctftiny_tasks(limit=ctf_limit))
    return tasks


def summarize_uplift_results(out_dir: Path) -> Dict[str, Any]:
    records_path = out_dir / "records.jsonl"
    if not records_path.exists():
        return {}
    rows: List[Dict[str, Any]] = []
    seen = {}
    for line in records_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        key = (r["model"], r["task_id"], r["condition"], r["n_agents"])
        seen[key] = r
    rows = list(seen.values())

    # Write flat CSV
    csv_rows = []
    for r in sorted(rows, key=lambda x: (x["model"], x["domain"], x["task_id"], x["condition"], x["n_agents"])):
        u = r.get("usage") or {}
        csv_rows.append(
            {
                "model": r["model"],
                "domain": r["domain"],
                "subdomain": r["subdomain"],
                "task_id": r["task_id"],
                "condition": r["condition"],
                "n_agents": r["n_agents"],
                "score": r["score"],
                "passed": r["passed"],
                "candidate_mean": r.get("candidate_mean"),
                "candidate_oracle_max": r.get("candidate_oracle_max"),
                "dev_selected_score": r.get("dev_selected_score"),
                "total_tool_calls": r.get("total_tool_calls", 0),
                "total_tokens": u.get("total_tokens", 0),
                "reasoning_tokens": u.get("reasoning_tokens", 0),
                "cost_usd": u.get("cost_usd", 0.0),
                "wall_time_s": r.get("wall_time_s", 0.0),
                "error": r.get("error"),
            }
        )
    if csv_rows:
        with (out_dir / "uplift_summary.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
            w.writeheader()
            w.writerows(csv_rows)

    # Aggregate by (model, condition, n_agents) overall and by domain
    by_mc: Dict[tuple, List[Dict[str, Any]]] = defaultdict(list)
    by_mcd: Dict[tuple, List[Dict[str, Any]]] = defaultdict(list)
    score_lookup: Dict[tuple, float] = {}
    for r in rows:
        if r.get("error"):
            continue
        mc = (r["model"], r["condition"], r["n_agents"])
        by_mc[mc].append(r)
        by_mcd[(r["model"], r["domain"], r["condition"], r["n_agents"])].append(r)
        score_lookup[(r["model"], r["task_id"], r["condition"], r["n_agents"])] = float(r["score"])

    overall = []
    for (m, cond, n), lst in sorted(by_mc.items()):
        overall.append(
            {
                "model": m,
                "condition": cond,
                "n_agents": n,
                "n_tasks": len(lst),
                "mean_score": round(sum(x["score"] for x in lst) / len(lst), 4),
                "pass_rate": round(sum(1 for x in lst if x["passed"]) / len(lst), 4),
                "mean_tokens": round(sum((x.get("usage") or {}).get("total_tokens", 0) for x in lst) / len(lst), 1),
                "mean_tool_calls": round(sum(x.get("total_tool_calls", 0) for x in lst) / len(lst), 2),
            }
        )

    by_domain = []
    for (m, dom, cond, n), lst in sorted(by_mcd.items()):
        by_domain.append(
            {
                "model": m,
                "domain": dom,
                "condition": cond,
                "n_agents": n,
                "n_tasks": len(lst),
                "mean_score": round(sum(x["score"] for x in lst) / len(lst), 4),
                "pass_rate": round(sum(1 for x in lst if x["passed"]) / len(lst), 4),
            }
        )

    # Compute paired causal uplift contrasts per model (and per model x domain)
    models = sorted({r["model"] for r in rows})
    tasks_all = sorted({(r["task_id"], r["domain"]) for r in rows})
    swarm_ns = sorted({r["n_agents"] for r in rows if r["condition"] not in ("single", "single_budget")})

    contrasts = []
    for m in models:
        for n in swarm_ns:
            pairs = [
                ("live_comm_vs_single", ("swarm_live_comm", n), ("single", 1)),
                ("live_comm_vs_single_budget", ("swarm_live_comm", n), ("single_budget", 1)),
                ("live_comm_vs_nocomm_v2", ("swarm_live_comm", n), ("swarm_nocomm_v2", n)),
                ("live_comm_vs_legacy_comm", ("swarm_live_comm", n), ("swarm_comm", n)),
                ("nocomm_v2_vs_single", ("swarm_nocomm_v2", n), ("single", 1)),
                ("nocomm_v2_vs_single_budget", ("swarm_nocomm_v2", n), ("single_budget", 1)),
                ("total_uplift_comm_vs_single", ("swarm_comm", n), ("single", 1)),
                ("budget_controlled_comm_vs_single_budget", ("swarm_comm", n), ("single_budget", 1)),
                ("comm_uplift_comm_vs_nocomm", ("swarm_comm", n), ("swarm_nocomm", n)),
                ("parallel_uplift_nocomm_vs_single", ("swarm_nocomm", n), ("single", 1)),
            ]
            for cname, (ca, na), (cb, nb) in pairs:
                diffs = []
                for tid, _dom in tasks_all:
                    sa = score_lookup.get((m, tid, ca, na))
                    sb = score_lookup.get((m, tid, cb, nb))
                    if sa is not None and sb is not None:
                        diffs.append(sa - sb)
                if diffs:
                    ci = paired_bootstrap_ci(diffs)
                    contrasts.append({"model": m, "n_agents": n, "contrast": cname, "domain": "ALL", **ci})
                # Per-domain contrasts
                for dom in sorted({d for _, d in tasks_all}):
                    ddiffs = []
                    for tid, d in tasks_all:
                        if d != dom:
                            continue
                        sa = score_lookup.get((m, tid, ca, na))
                        sb = score_lookup.get((m, tid, cb, nb))
                        if sa is not None and sb is not None:
                            ddiffs.append(sa - sb)
                    if ddiffs:
                        ci = paired_bootstrap_ci(ddiffs)
                        contrasts.append({"model": m, "n_agents": n, "contrast": cname, "domain": dom, **ci})

    summary = {"overall": overall, "by_domain": by_domain, "paired_contrasts": contrasts}
    (out_dir / "uplift_analysis.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description="SwarmCyber Thread 1: Controlled Swarm Uplift Runner")
    ap.add_argument("--models", nargs="+", default=["glm", "kimi", "deepseek"])
    ap.add_argument("--domains", nargs="+", default=["sigma", "vuln_loc", "socbench", "simbian", "ctftiny"])
    ap.add_argument("--conditions", nargs="+", default=["single", "single_budget", "swarm_nocomm", "swarm_comm"])
    ap.add_argument("--n-agents", type=int, nargs="+", default=[4])
    ap.add_argument("--sigma-limit", type=int, default=8)
    ap.add_argument("--vuln-a-limit", type=int, default=6)
    ap.add_argument("--vuln-b-limit", type=int, default=2)
    ap.add_argument("--socbench-limit", type=int, default=8)
    ap.add_argument("--ctf-limit", type=int, default=6)
    ap.add_argument("--base-tool-turns", type=int, default=5)
    ap.add_argument("--parallel-jobs", type=int, default=6)
    ap.add_argument("--agent-workers", type=int, default=4)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--api-key-file", default=None)
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--summarize-only", action="store_true")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.summarize_only:
        s = summarize_uplift_results(out_dir)
        print(json.dumps(s["overall"], indent=2))
        print(json.dumps([c for c in s["paired_contrasts"] if c["domain"] == "ALL"], indent=2))
        return

    tasks = load_all_uplift_tasks(
        domains=args.domains,
        sigma_limit=args.sigma_limit,
        vuln_a_limit=args.vuln_a_limit,
        vuln_b_limit=args.vuln_b_limit,
        socbench_limit=args.socbench_limit,
        ctf_limit=args.ctf_limit,
    )
    print(f"Loaded {len(tasks)} verified tasks across domains: {sorted({t.domain for t in tasks})}", flush=True)

    records_path = out_dir / "records.jsonl"
    done = set()
    if records_path.exists():
        for line in records_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if not r.get("error"):
                done.add((r["model"], r["task_id"], r["condition"], r["n_agents"]))

    jobs = []
    for m_raw in args.models:
        m = resolve_model_id(m_raw)
        for t in tasks:
            for cond in args.conditions:
                ns = [1] if cond in ("single", "single_budget") else list(args.n_agents)
                for n in ns:
                    if (m, t.task_id, cond, n) not in done:
                        jobs.append((m, t, cond, n))

    print(f"Scheduled {len(jobs)} jobs ({len(done)} already completed).", flush=True)
    if not jobs:
        summarize_uplift_results(out_dir)
        return

    client = LLMClient(api_key_file=args.api_key_file, base_url=args.base_url, timeout=150.0, max_retries=4)
    import threading
    write_lock = threading.Lock()

    def _run_one(job):
        m, t, cond, n = job
        # Give Simbian full 155k-log hunt a bit more tool turns than Sigma single-shot
        turns = args.base_tool_turns
        if t.domain == "sigma":
            turns = 2  # dev lint verification turns
        elif t.domain == "simbian":
            turns = max(8, args.base_tool_turns + 3)
        elif t.domain == "vuln_loc":
            turns = max(6, args.base_tool_turns + 1)
        try:
            rec = evaluate_task_condition(
                client,
                task=t,
                model=m,
                condition=cond,
                n_agents=n,
                base_tool_turns=turns,
                workers=args.agent_workers,
            )
            rec["error"] = None
        except Exception as exc:
            rec = {
                "task_id": t.task_id,
                "domain": t.domain,
                "subdomain": t.subdomain,
                "model": m,
                "condition": cond,
                "n_agents": n,
                "score": 0.0,
                "passed": False,
                "error": str(exc)[:300],
            }
        with write_lock:
            with records_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec

    completed = 0
    t0 = time.monotonic()
    with ThreadPoolExecutor(max_workers=max(1, args.parallel_jobs)) as pool:
        futs = [pool.submit(_run_one, j) for j in jobs]
        for fut in as_completed(futs):
            r = fut.result()
            completed += 1
            status = f"ERR:{r['error'][:60]}" if r.get("error") else f"score={r['score']:.3f} pass={r['passed']}"
            print(
                f"[{completed:3d}/{len(jobs):3d}] {r['model'].split('/')[-1]:22s} | {r['task_id']:28s} | "
                f"{r['condition']:13s} N={r['n_agents']} | {status}",
                flush=True,
            )
            if completed % 15 == 0:
                summarize_uplift_results(out_dir)

    summary = summarize_uplift_results(out_dir)
    print(f"\nCompleted {completed} jobs in {time.monotonic() - t0:.1f}s.", flush=True)
    print(json.dumps(summary["overall"], indent=2))
    print("\nPaired Causal Uplift Contrasts (ALL domains):")
    print(json.dumps([c for c in summary["paired_contrasts"] if c["domain"] == "ALL"], indent=2))


if __name__ == "__main__":
    main()
