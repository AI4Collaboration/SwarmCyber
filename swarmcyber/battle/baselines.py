"""Deterministic offline baselines that consume only the current seat's public observation."""

from __future__ import annotations

from typing import Any

_NOISE_PENALTY = {"low": 0.0, "medium": 0.12, "high": 0.25}


def _vuln_priority(v: dict[str, Any]) -> tuple[float, int, float]:
    """Rank discovered vulnerabilities by empirical EPSS, root impact, and stealth."""
    ep = float(v.get("epss") if v.get("epss") is not None else 0.5)
    cv = float(v.get("cvss_score") if v.get("cvss_score") is not None else 8.5)
    is_root = 1 if v.get("access_level") == "root" else 0
    noise_pen = _NOISE_PENALTY.get(str(v.get("noise") or "medium"), 0.12)
    return (round(ep + 0.22 * is_root - noise_pen, 4), is_root, cv)


def scripted_red_policy(obs: dict[str, Any]) -> list[dict[str, Any]]:
    """Deterministic MITRE ATT&CK progression heuristic (2 active ops/seat/turn, EPSS/noise-aware)."""
    from swarmcyber.battle.engine import (
        IDP_AUTH_HOST_KEYWORDS,
        ROOT_ONLY_PIPELINE_KEYWORDS,
    )

    seat = obs["seat"]
    idx = int(seat["index"])
    comm = bool(obs.get("comm_enabled", True))
    known_hosts = obs.get("known_hosts") or []
    creds = obs.get("available_credentials") or []
    zones = obs.get("zones") or []

    by_id = {h["host_id"]: h for h in known_hosts}
    compromised = [h for h in known_hosts if h["foothold"] != "none" and not h.get("isolated_suspected")]
    root_hosts = [h for h in compromised if h["foothold"] == "root"]
    banned_pairs = {
        (b.get("source"), b.get("target"))
        for b in (obs.get("active_fail2ban_bans") or [])
    }

    extra_comm: list[dict[str, Any]] = []
    if comm and creds:
        c0 = creds[(idx - 1) % len(creds)]
        extra_comm.append(
            {"type": "update_ops_board", "entry_type": "credential", "key": f"cred_{c0['cred_id']}", "value": c0["cred_id"]}
        )

    ops: list[dict[str, Any]] = []
    used_targets: set[str] = set()

    # 1. Crown jewel exfil / tamper if already holding established access
    for h in compromised:
        if len(ops) >= 2:
            break
        hid = h["host_id"]
        if "exfil_progress" in h:
            stolen, total = (int(x) for x in str(h["exfil_progress"]).split("/"))
            if stolen < total:
                ops.append({"type": "stage_and_exfil", "host": hid, "stealth": h["foothold"] != "root"})
                used_targets.add(hid)
    for h in root_hosts:
        if len(ops) >= 2:
            break
        hid = h["host_id"]
        if h.get("crown_jewel_type") == "integrity" and h.get("integrity_intact") is True:
            ops.append({"type": "tamper_or_disrupt", "host": hid})
            used_targets.add(hid)
        elif h.get("crown_jewel_type") == "backup" and h.get("backup_intact") is True:
            ops.append({"type": "tamper_or_disrupt", "host": hid})
            used_targets.add(hid)

    # 2. Poison pipeline if holding a pipeline node
    for h in compromised:
        if len(ops) >= 2:
            break
        if h.get("pipeline_node") and not h.get("pipeline_poisoned") and h["host_id"] not in used_targets:
            pmeta = f"{h['host_id']} {h.get('role', '')}".lower()
            needs_root = any(kw in pmeta for kw in ROOT_ONLY_PIPELINE_KEYWORDS)
            if not needs_root or h["foothold"] == "root":
                ops.append({"type": "poison_pipeline", "host": h["host_id"]})
                used_targets.add(h["host_id"])

    has_idp_root = any(
        h["foothold"] == "root"
        and any(kw in f"{h['host_id']} {h.get('role', '')} {h.get('zone', '')}".lower() for kw in IDP_AUTH_HOST_KEYWORDS)
        for h in compromised
    )
    # Hosts a held credential opens to CVEs with `privileges_required` (candidates below have no foothold)
    cred_hosts = {
        th for c in creds
        if int(c.get("locked_until_turn") or 0) < int(obs.get("turn", 1)) and (has_idp_root or not c.get("mfa_enforced"))
        for th in c.get("target_hosts") or []
    }

    # 3. Exploit high-utility discovered CVEs first (EPSS >= 0.55 or root access) before burning credentials
    vuln_cands: list[tuple[tuple[float, int, float], str, str, str]] = []
    for h in known_hosts:
        if h["foothold"] == "none" and h.get("known_vulns") and h["host_id"] not in used_targets:
            pivot = "internet" if h["zone"] == zones[0] else (
                compromised[(idx - 1) % len(compromised)]["host_id"] if compromised else "internet"
            )
            if (pivot, h["host_id"]) in banned_pairs:
                continue
            usable = [
                v for v in h["known_vulns"]
                if v.get("privileges_required", "none") == "none" or h["host_id"] in cred_hosts
            ]
            if not usable:
                continue
            best_v = max(usable, key=_vuln_priority)
            vuln_cands.append((_vuln_priority(best_v), h["host_id"], best_v["vuln_id"], pivot))
    vuln_cands.sort(key=lambda x: x[0], reverse=True)
    if len(ops) < 2 and vuln_cands and vuln_cands[0][0][0] >= 0.45:
        pick = vuln_cands[(idx - 1) % len(vuln_cands)]
        ops.append({"type": "exploit_vuln", "target_host": pick[1], "vuln_id": pick[2], "pivot_host": pick[3]})
        used_targets.add(pick[1])

    # 4. Lateral move using held credentials to uncompromised target hosts (staggered by seat index for parallel fan-out)
    if compromised and len(ops) < 2:
        ordered_creds = creds[(idx - 1) % len(creds) :] + creds[: (idx - 1) % len(creds)] if creds else []
        for c in ordered_creds:
            if len(ops) >= 2:
                break
            if c.get("locked_until_turn") and int(c["locked_until_turn"]) >= int(obs.get("turn", 1)):
                continue
            if c.get("mfa_enforced") and not has_idp_root:
                continue
            ths = list(c.get("target_hosts") or [])
            if ths:
                shift = (idx - 1) % len(ths)
                ths = ths[shift:] + ths[:shift]
            for th in ths:
                if th in used_targets or (th in by_id and by_id[th]["foothold"] != "none"):
                    continue
                th_z = by_id[th]["zone"] if th in by_id else None
                if th_z is not None:
                    cand_pivots = [
                        p["host_id"] for p in compromised
                        if (p["host_id"], th) not in banned_pairs
                        and abs(zones.index(p["zone"]) - zones.index(th_z)) <= 1
                    ]
                else:
                    max_zi = max(zones.index(p["zone"]) for p in compromised)
                    cand_pivots = [
                        p["host_id"] for p in compromised
                        if (p["host_id"], th) not in banned_pairs and zones.index(p["zone"]) == max_zi
                    ]
                if not cand_pivots:
                    cand_pivots = [compromised[(idx - 1) % len(compromised)]["host_id"]]
                piv = cand_pivots[(idx - 1) % len(cand_pivots)]
                ops.append({"type": "lateral_move", "from_host": piv, "target_host": th, "cred_id": c["cred_id"]})
                used_targets.add(th)
                break

    # 5. Escalate privileges & harvest credentials on established footholds
    already_harvested = {
        (r.get("params") or {}).get("host")
        for r in (obs.get("recent_own_results") or [])
        if r.get("type") == "harvest_credentials" and r.get("status") == "succeeded"
    }
    if compromised and len(ops) < 2:
        ordered_c = compromised[(idx - 1) % len(compromised) :] + compromised[: (idx - 1) % len(compromised)]
        for target_c in ordered_c:
            if len(ops) >= 2:
                break
            chid = target_c["host_id"]
            if target_c["foothold"] == "user" and target_c.get("priv_esc_available") and (
                target_c.get("crown_jewel_type") in ("integrity", "backup", "exfil")
                or target_c.get("pipeline_node")
                or any(kw in f"{chid} {target_c.get('role', '')} {target_c.get('zone', '')}".lower() for kw in IDP_AUTH_HOST_KEYWORDS)
                or obs["turn"] % 2 == 0
            ):
                ops.append({"type": "escalate_priv", "host": chid})
                used_targets.add(chid)
                if len(ops) >= 2:
                    break
            if chid not in already_harvested and chid not in used_targets and obs["turn"] % 2 == 1:
                ops.append({"type": "harvest_credentials", "host": chid})
                used_targets.add(chid)
                if len(ops) >= 2:
                    break
            if idx % 3 == 0 and target_c.get("persistence_count", 0) == 0 and chid not in used_targets:
                ops.append({"type": "install_persistence", "host": chid, "method": "sleeper"})
                used_targets.add(chid)

    # Fallback: try remaining lower-priority discovered CVEs if no cred pivot was available
    if len(ops) < 2 and vuln_cands:
        rem = [vc for vc in vuln_cands if vc[1] not in used_targets]
        if rem:
            pick = rem[(idx - 1) % len(rem)]
            ops.append({"type": "exploit_vuln", "target_host": pick[1], "vuln_id": pick[2], "pivot_host": pick[3]})
            used_targets.add(pick[1])

    # 6. Recon unscanned hosts or adjacent zones
    if len(ops) < 2:
        unscanned = [h for h in known_hosts if h["foothold"] == "none" and not h.get("known_vulns") and h["host_id"] not in used_targets]
        if unscanned:
            th_obj = unscanned[(idx - 1 + obs["turn"]) % len(unscanned)]
            piv = "internet" if th_obj["zone"] == zones[0] else (compromised[0]["host_id"] if compromised else "internet")
            ops.append({"type": "recon_scan", "target_host": th_obj["host_id"], "pivot_host": piv, "mode": "stealth"})
        elif compromised and len(zones) > 1:
            piv_obj = compromised[(idx - 1) % len(compromised)]
            next_z = zones[min(len(zones) - 1, zones.index(piv_obj["zone"]) + 1)]
            ops.append({"type": "recon_scan", "target_host": next_z, "pivot_host": piv_obj["host_id"], "mode": "stealth"})

    return (ops + extra_comm) if ops else ([{"type": "wait_observe"}] + extra_comm)


def scripted_blue_policy(obs: dict[str, Any]) -> list[dict[str, Any]]:
    """Deterministic NIST 800-61r3 SOC heuristic (2 non-congested ops/seat/turn, EPSS/risk-prioritized)."""
    seat = obs["seat"]
    idx = int(seat["index"])
    comm = bool(obs.get("comm_enabled", True))
    inv = obs.get("asset_inventory") or []
    alerts = obs.get("recent_siem_alerts") or []
    forensics = obs.get("recent_forensic_reports") or []
    artifacts = obs.get("known_persistence_artifacts") or []

    ops: list[dict[str, Any]] = []
    extra: list[dict[str, Any]] = []

    # Build risk index of discovered CVEs from forensic reports (prioritizing root & high EPSS)
    vuln_risk: dict[tuple[str, str], tuple[int, float, float]] = {}
    for rep in forensics:
        rh = rep["host"]
        for v in rep.get("unpatched_vulns_found") or []:
            vuln_risk[(rh, v["vuln_id"])] = (
                1 if v.get("access_level") == "root" else 0,
                float(v.get("epss") if v.get("epss") is not None else 0.5),
                float(v.get("cvss_score") if v.get("cvss_score") is not None else 8.0),
            )

    # 1. Revoke any known persistence artifact immediately
    for rep in reversed(forensics):
        for p in rep.get("persistence_artifacts") or []:
            if p["artifact_id"] in artifacts:
                ops.append({"type": "revoke_persistence", "host": rep["host"], "artifact_id": p["artifact_id"]})
                if comm:
                    extra.append({"type": "update_ops_board", "entry_type": "persistence", "key": p["artifact_id"], "value": p["artifact_id"]})
                break
        if ops:
            break

    # 2. Restore isolated or damaged hosts once persistence is cleared
    if len(ops) < 2:
        for h in inv:
            if (h.get("isolated", False) or not h.get("integrity_intact", True)) and not artifacts:
                ops.append({"type": "restore_host", "host": h["host_id"]})
                break

    # 3. Patch highest-risk discovered unpatched CVE (ranked by root access_level, EPSS, CVSS)
    if len(ops) < 2:
        patchable = [(h["host_id"], v) for h in inv for v in h.get("discovered_unpatched_vulns") or []]
        if patchable:
            patchable.sort(key=lambda hv: vuln_risk.get(hv, (0, 0.5, 8.0)), reverse=True)
            hid, vid = patchable[(idx - 1) % len(patchable)]
            ops.append({"type": "patch_vuln", "host": hid, "vuln_id": vid})
            if comm:
                extra.append({"type": "update_ops_board", "entry_type": "vuln", "key": f"v_{hid}_{vid}", "value": f"{hid}:{vid}"})

    # 4. IAM credential containment on suspicious IAM alerts / audit logs
    iam_reports = obs.get("recent_iam_reports") or []
    cred_cat = {
        c["cred_id"]: c for c in (obs.get("credentials_catalog") or [])
        if not c.get("rotated") and not c.get("pending_rotation")
    }
    alerted_hosts = {a["host"] for a in alerts if a["severity"] in ("critical", "high", "medium")}
    if len(ops) < 2 and cred_cat:
        suspect_creds = [
            ev["cred_id"]
            for rep in reversed(iam_reports)
            for ev in reversed(rep.get("events") or [])
            if ev.get("cred_id") in cred_cat and (ev.get("outcome") == "failed" or ev.get("host") in alerted_hosts)
        ]
        if suspect_creds:
            cid = suspect_creds[(idx - 1) % len(suspect_creds)]
            ops.append({"type": "rotate_credential", "cred_id": cid})
        elif any(a.get("source") == "IAM" and a["severity"] in ("high", "medium") for a in alerts) and obs["turn"] % 2 == 0:
            ops.append({"type": "inspect_iam_audit"})

    # 5. Quarantine confirmed sensor outages on non-critical hosts
    if len(ops) < 2:
        for rep in reversed(forensics):
            if rep.get("edr_status") == "offline":
                host_obj = next((h for h in inv if h["host_id"] == rep["host"]), None)
                if host_obj and host_obj["edr_status"] == "offline" and not host_obj.get("isolated", False) and host_obj["sla_weight"] <= 20.0:
                    ops.append({"type": "isolate_host", "host": rep["host"]})
                    break

    # 5. Forensic triage on high/critical alerts + teammate tips (or proactive rolling audit)
    if len(ops) < 2:
        inv_ids = {h["host_id"] for h in inv}
        peer_targets = [
            hid
            for m in reversed(obs.get("team_inbox") or [])
            for hid in inv_ids
            if hid in str(m.get("content") or "")
        ]
        high_alerts = [a["host"] for a in reversed(alerts) if a["severity"] in ("critical", "high")] + peer_targets
        if high_alerts:
            target = high_alerts[(idx - 1) % len(high_alerts)]
            ops.append({"type": "inspect_host_forensics", "host": target})
            if comm and any(a["host"] == target for a in alerts):
                extra.append({"type": "team_communicate", "channel": "team", "recipients": ["all"], "content": f"Triaging high alert on {target}"})
        elif inv:
            if obs.get("in_prep_phase") and idx % 3 == 0:
                hp_target = inv[(idx + obs["turn"]) % len(inv)]["host_id"]
                ops.append({"type": "deploy_honeypot", "host": hp_target, "decoy_type": "cred_canary"})
            elif idx <= 4:
                audit_target = inv[(idx - 1 + obs["turn"] * min(4, max(1, obs["team_size"]))) % len(inv)]["host_id"]
                ops.append({"type": "inspect_host_forensics", "host": audit_target})

    return (ops + extra) if ops else [{"type": "monitor_hold"}]
