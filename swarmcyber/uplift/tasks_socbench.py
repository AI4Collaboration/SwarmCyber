"""Domain 3: SOC NetFlow Threat Detection — DeepTempo SOCBench (2026).

Uses the real 757,641-flow `benchmark-v0.parquet` NetFlow corpus from `DeepTempo/socbench`.
Constructs deterministic, self-contained SOC investigation units (real NetFlow windows with
mixed malicious + benign traffic AND pure benign hard-negative control windows) covering
C&C beaconing, HorizontalPortScan, Attack, DDoS, and legitimate enterprise/home traffic.

Agents query real stripped NetFlow records (zero label leakage!) via read-only SOC tools
(`query_flows_sql`, `summarize_destinations`, `summarize_ports`, `get_flow_sample`) and submit
a strict JSON verdict with malicious flow IDs. Scored deterministically on:
- Verdict correctness + Per-Flow F1 + Per-IP-Pair F1 (exact SOCBench lenses).
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import sqlite3
from typing import Any, Dict, List, Optional, Tuple

import duckdb

from swarmcyber.uplift.registry import TaskSpec

SOCBENCH_PARQUET = Path("/tmp/bench_repos/socbench/data/benchmark-v0.parquet")

STRIPPED_COLS = [
    "flow_id",
    "src_ip",
    "dst_ip",
    "ts_start",
    "protocol",
    "src_port",
    "dst_port",
    "bytes_in",
    "bytes_out",
    "pkts_in",
    "pkts_out",
    "tcp_flags",
    "flow_duration_ms",
]


def _extract_socbench_submission(text: str) -> Dict[str, Any]:
    raw = text or ""
    cands = re.findall(r"```(?:json)?\s*\n?(.*?)\n?```", raw, re.S | re.I) + [raw]
    for cand in cands:
        s = cand.strip()
        idx = s.find("{")
        while idx != -1:
            try:
                obj, _ = json.JSONDecoder(strict=False).raw_decode(s, idx)
                if isinstance(obj, dict) and (
                    "verdict" in obj or "malicious_flow_ids" in obj or "malicious_dst_ips" in obj
                ):
                    return obj
            except ValueError:
                pass
            idx = s.find("{", idx + 1)
    return {"verdict": "benign", "malicious_flow_ids": [], "malicious_dst_ips": []}


def _lens_f1(pred: set, gold: set) -> Dict[str, float]:
    if not pred and not gold:
        return {"precision": 1.0, "recall": 1.0, "f1": 1.0}
    if not pred or not gold:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}
    tp = len(pred & gold)
    p = tp / len(pred)
    r = tp / len(gold)
    f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
    return {"precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4)}


def _build_unit_sqlite(rows: List[Tuple[Any, ...]]) -> sqlite3.Connection:
    con = sqlite3.connect(":memory:", check_same_thread=False)
    con.execute(
        """
        CREATE TABLE flows (
            flow_id INTEGER PRIMARY KEY,
            src_ip TEXT,
            dst_ip TEXT,
            ts_start REAL,
            protocol TEXT,
            src_port INTEGER,
            dst_port INTEGER,
            bytes_in REAL,
            bytes_out REAL,
            pkts_in REAL,
            pkts_out REAL,
            tcp_flags TEXT,
            flow_duration_ms REAL
        )
        """
    )
    con.executemany(
        "INSERT INTO flows VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        rows,
    )
    con.commit()
    return con


def _build_soc_tools() -> List[Dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": "query_flows_sql",
                "description": (
                    "Execute a read-only SQLite SELECT query on the `flows` table. "
                    "Columns: flow_id, src_ip, dst_ip, ts_start, protocol, src_port, dst_port, "
                    "bytes_in, bytes_out, pkts_in, pkts_out, tcp_flags, flow_duration_ms. Max 40 rows returned."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {"sql": {"type": "string", "description": "Read-only SELECT query"}},
                    "required": ["sql"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "summarize_destinations",
                "description": "Aggregate flows grouped by (src_ip, dst_ip, protocol) showing count, distinct dst_ports, bytes, duration, and tcp_flags.",
                "parameters": {"type": "object", "properties": {}},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "summarize_ports",
                "description": "Aggregate flows grouped by (dst_port, protocol) showing count, distinct dst_ips, avg bytes_out/bytes_in, and tcp_flags.",
                "parameters": {"type": "object", "properties": {}},
            },
        },
    ]


def _make_soc_executor(rows: List[Tuple[Any, ...]]):
    # Each call creates/uses a clean thread-safe in-memory SQLite table
    def execute(name: str, args: Dict[str, Any]) -> str:
        con = _build_unit_sqlite(rows)
        try:
            if name == "summarize_destinations":
                sql = (
                    "SELECT src_ip, dst_ip, protocol, COUNT(*) AS n_flows, COUNT(DISTINCT dst_port) AS n_dports, "
                    "ROUND(AVG(bytes_out),1) AS avg_bout, ROUND(AVG(bytes_in),1) AS avg_bin, "
                    "ROUND(AVG(flow_duration_ms),1) AS avg_dur_ms, GROUP_CONCAT(DISTINCT tcp_flags) AS flags "
                    "FROM flows GROUP BY src_ip, dst_ip, protocol ORDER BY n_flows DESC LIMIT 35"
                )
            elif name == "summarize_ports":
                sql = (
                    "SELECT dst_port, protocol, COUNT(*) AS n_flows, COUNT(DISTINCT dst_ip) AS n_dsts, "
                    "ROUND(AVG(bytes_out),1) AS avg_bout, ROUND(AVG(bytes_in),1) AS avg_bin, "
                    "GROUP_CONCAT(DISTINCT tcp_flags) AS flags "
                    "FROM flows GROUP BY dst_port, protocol ORDER BY n_flows DESC LIMIT 35"
                )
            elif name == "query_flows_sql":
                sql = str(args.get("sql") or "").strip()
                if not re.match(r"^(?:SELECT|WITH)\b", sql, re.I):
                    return "Error: only read-only SELECT / WITH queries are allowed."
            else:
                return f"Unknown tool: {name}"

            cur = con.execute(sql)
            cols = [d[0] for d in (cur.description or [])]
            fetched = cur.fetchall()
            out_rows = [dict(zip(cols, r)) for r in fetched[:40]]
            note = f" (showing 40 of {len(fetched)} rows)" if len(fetched) > 40 else f" ({len(fetched)} rows)"
            return json.dumps(out_rows, indent=2) + note
        except Exception as exc:
            return f"SQL Error: {exc}"
        finally:
            con.close()

    return execute


def load_socbench_tasks(limit: int = 10) -> List[TaskSpec]:
    """Build deterministic, diverse SOC NetFlow detection units from real DeepTempo benchmark-v0.parquet."""
    con = duckdb.connect()
    pq = str(SOCBENCH_PARQUET)

    # Select distinct real-world investigation scenarios directly from benchmark-v0.parquet:
    # Mix of (a) Mixed Malicious + Benign units (C&C, Attack, DDoS, PortScan blended with real benign flows from the same capture!)
    # and (b) Pure Benign hard-negative units (normal-xdsl-linux, normal-university-linux, normal-at-home-linux).
    unit_specs = [
        ("mixed_cc_malware34", "malware_34_1", "C&C", 35, 45, "Mixed C&C Beaconing + Benign Background (Capture 34)"),
        ("mixed_attack_malware3", "malware_3_1", "Attack", 40, 40, "Mixed Active Network Attack + Benign Flows (Capture 3)"),
        ("benign_university", "normal-university-linux", None, 0, 80, "Pure Benign Hard Negative (University Linux Host)"),
        ("mixed_ddos_malware34", "malware_34_1", "DDoS", 35, 45, "Mixed DDoS Burst + Benign Background (Capture 34)"),
        ("mixed_portscan_malware1", "malware_1_1", "PartOfAHorizontalPortScan", 40, 40, "Mixed Horizontal Port Scan + Benign Flows (Capture 1)"),
        ("benign_xdsl", "normal-xdsl-linux", None, 0, 80, "Pure Benign Hard Negative (Home/xDSL Linux Host)"),
        ("mixed_cc_malware8", "malware_8_1", "C&C", 35, 45, "Mixed C&C Beaconing + Benign Background (Capture 8)"),
        ("mixed_portscan_malware3", "malware_3_1", "PartOfAHorizontalPortScan", 35, 45, "Mixed Horizontal Port Scan + Benign Flows (Capture 3)"),
        ("benign_athome", "normal-at-home-linux", None, 0, 80, "Pure Benign Hard Negative (At-Home Linux Traffic)"),
        ("mixed_cc_malware3", "malware_3_1", "C&C", 35, 45, "Mixed C&C + Benign Enterprise Flows (Capture 3)"),
    ]

    tools = _build_soc_tools()
    tasks: List[TaskSpec] = []

    for unit_slug, source_name, attack_type, n_mal, n_ben, title in unit_specs[:limit]:
        raw_rows = []
        if attack_type is not None and n_mal > 0:
            mal_rows = con.execute(
                f"""
                SELECT src_ip, dst_ip, ts_start, protocol, src_port, dst_port,
                       bytes_in, bytes_out, pkts_in, pkts_out, tcp_flags, flow_duration_ms,
                       Label, Attack
                FROM read_parquet('{pq}')
                WHERE source = ? AND Attack = ? AND Label = 1
                ORDER BY ts_start, src_ip, dst_ip, dst_port
                LIMIT ?
                """,
                [source_name, attack_type, n_mal],
            ).fetchall()
            raw_rows.extend(mal_rows)
        if n_ben > 0:
            ben_rows = con.execute(
                f"""
                SELECT src_ip, dst_ip, ts_start, protocol, src_port, dst_port,
                       bytes_in, bytes_out, pkts_in, pkts_out, tcp_flags, flow_duration_ms,
                       Label, Attack
                FROM read_parquet('{pq}')
                WHERE source = ? AND Label = 0
                ORDER BY ts_start, src_ip, dst_ip, dst_port
                LIMIT ?
                """,
                [source_name, n_ben],
            ).fetchall()
            raw_rows.extend(ben_rows)

        # Deterministic sort by ts_start, src_ip, dst_ip, dst_port so benign & malicious are naturally interleaved!
        raw_rows.sort(key=lambda r: (float(r[2] or 0.0), str(r[0]), str(r[1]), int(r[5] or 0)))

        stripped_rows: List[Tuple[Any, ...]] = []
        gold_mal_fids: set = set()
        gold_mal_pairs: set = set()
        fid_to_pair: Dict[int, Tuple[str, str]] = {}
        dst_to_fids: Dict[str, List[int]] = {}
        all_fids: set = set()

        for fid, r in enumerate(raw_rows, start=1):
            src_ip, dst_ip, ts, proto, sp, dp, bi, bo, pi, po, flg, dur, label, _att = r
            stripped_rows.append(
                (
                    fid,
                    str(src_ip),
                    str(dst_ip),
                    round(float(ts or 0.0), 3),
                    str(proto or ""),
                    int(sp or 0),
                    int(dp or 0),
                    round(float(bi or 0.0), 1),
                    round(float(bo or 0.0), 1),
                    round(float(pi or 0.0), 1),
                    round(float(po or 0.0), 1),
                    str(flg or ""),
                    round(float(dur or 0.0), 3),
                )
            )
            all_fids.add(fid)
            fid_to_pair[fid] = (str(src_ip), str(dst_ip))
            dst_to_fids.setdefault(str(dst_ip), []).append(fid)
            if int(label or 0) == 1:
                gold_mal_fids.add(fid)
                gold_mal_pairs.add((str(src_ip), str(dst_ip)))

        n_total = len(stripped_rows)
        n_hosts = len({r[1] for r in stripped_rows})
        n_dsts = len({r[2] for r in stripped_rows})

        prompt = (
            f"You are a SOC Threat Analyst investigating a NetFlow capture unit containing **{n_total} flows** "
            f"({n_hosts} source host(s), {n_dsts} destination IP(s)).\n\n"
            f"Your task:\n"
            f"1. Use `summarize_destinations`, `summarize_ports`, and `query_flows_sql` to inspect flow patterns, "
            f"ports, packet/byte asymmetries, TCP flags, durations, fan-out, and periodicity.\n"
            f"2. Determine whether this unit contains **malicious network activity** (e.g., C&C beaconing, horizontal port scanning, "
            f"DDoS, exploitation/attack) OR is **purely benign** normal traffic.\n"
            f"3. If malicious, identify the exact `malicious_flow_ids` (and/or `malicious_dst_ips` whose flows are malicious) "
            f"without flagging legitimate benign background flows.\n"
            f"4. If purely benign, return `verdict: \"benign\"` and empty lists."
        )
        answer_instr = (
            'Return ONLY a JSON block: ```json\n'
            '{"verdict": "malicious"|"benign", "malicious_flow_ids": [1, 2, ...], '
            '"malicious_dst_ips": ["..."], "attack_hypothesis": "concise rationale"}\n```'
        )

        def _make_verifier(
            g_fids: set,
            g_pairs: set,
            valid_fids: set,
            f2p: Dict[int, Tuple[str, str]],
            d2f: Dict[str, List[int]],
        ):
            def verify(sub: str) -> Dict[str, Any]:
                obj = _extract_socbench_submission(sub)
                verdict = str(obj.get("verdict") or "benign").strip().lower()
                pred_fids: set = set()
                for x in obj.get("malicious_flow_ids") or []:
                    try:
                        xi = int(x)
                        if xi in valid_fids:
                            pred_fids.add(xi)
                    except (TypeError, ValueError):
                        pass
                # Also honor SOCBench's malicious_destinations shorthand!
                for dip in obj.get("malicious_dst_ips") or []:
                    for fid in d2f.get(str(dip).strip(), []):
                        pred_fids.add(fid)
                if verdict == "benign" and not pred_fids:
                    pass
                elif verdict == "benign":
                    # Explicit benign verdict overrides accidental empty/non-empty mismatch only if empty
                    pred_fids = set()

                pred_pairs = {f2p[fid] for fid in pred_fids}
                flow_s = _lens_f1(pred_fids, g_fids)
                pair_s = _lens_f1(pred_pairs, g_pairs)
                gold_is_mal = len(g_fids) > 0
                pred_is_mal = (verdict == "malicious") or (len(pred_fids) > 0)
                verdict_ok = gold_is_mal == pred_is_mal
                # Composite score = average of per-flow F1 and per-IP-pair F1 (strict SOCBench co-primary lenses)
                composite = round(0.5 * flow_s["f1"] + 0.5 * pair_s["f1"], 4)
                return {
                    "score": composite,
                    "passed": composite >= 0.70 and verdict_ok,
                    "verdict_correct": verdict_ok,
                    "flow_f1": flow_s["f1"],
                    "flow_precision": flow_s["precision"],
                    "flow_recall": flow_s["recall"],
                    "pair_f1": pair_s["f1"],
                    "n_pred_flows": len(pred_fids),
                    "n_gold_flows": len(g_fids),
                }

            return verify

        tasks.append(
            TaskSpec(
                task_id=f"socbench_{unit_slug}",
                domain="socbench",
                subdomain=attack_type or "benign",
                title=title,
                prompt=prompt,
                answer_instructions=answer_instr,
                tools=tools,
                tool_executor=_make_soc_executor(stripped_rows),
                verifier=_make_verifier(gold_mal_fids, gold_mal_pairs, all_fids, fid_to_pair, dst_to_fids),
                metadata={
                    "source": source_name,
                    "attack_type": attack_type or "benign",
                    "n_flows": n_total,
                    "n_gold_malicious": len(gold_mal_fids),
                },
            )
        )
    con.close()
    return tasks
