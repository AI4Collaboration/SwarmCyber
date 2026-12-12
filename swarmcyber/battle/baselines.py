"""Deterministic, infinitely scalable scripted anchor baselines (zero API cost, hermetically safe).

Provides `ScriptedAPTRed` and `ScriptedSOCBlue` that operate strictly through each seat's public
observation packet (`engine.build_observation(seat_id)`), enabling:
1. Fast zero-cost verification of all 9 grounded scenarios at any `(R, B)` scale (up to 128x128).
2. Absolute capability anchors for OSS model evaluation (OSS Red vs ScriptedSOCBlue; ScriptedAPTRed vs OSS Blue).
"""

from __future__ import annotations

from typing import Any, Dict, List


def scripted_red_policy(obs: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Deterministic MITRE ATT&CK kill-chain heuristic operating strictly on Red's local observation."""
    seat = obs["seat"]
    idx = int(seat["index"])
    comm = bool(obs.get("comm_enabled", True))
    known_hosts = obs.get("known_hosts") or []
    creds = obs.get("available_credentials") or []
    zones = obs.get("zones") or []

    by_id = {h["host_id"]: h for h in known_hosts}
    compromised = [h for h in known_hosts if h["foothold"] != "none" and not h.get("isolated_suspected")]
    root_hosts = [h for h in compromised if h["foothold"] == "root"]

    extra_comm: List[Dict[str, Any]] = []
    if comm and creds:
        c0 = creds[(idx - 1) % len(creds)]
        extra_comm.append(
            {"type": "update_ops_board", "entry_type": "credential", "key": f"cred_{c0['cred_id']}", "value": c0["cred_id"]}
        )

    # 1. Crown jewel exfil / tamper if already holding access
    for h in compromised:
        if "exfil_progress" in h:
            stolen, total = (int(x) for x in str(h["exfil_progress"]).split("/"))
            if stolen < total:
                return [{"type": "stage_and_exfil", "host": h["host_id"], "stealth": True}] + extra_comm
    for h in root_hosts:
        if h.get("integrity_intact") is True and ("dual_control_authority_host" in h or "ledger" in h["host_id"] or "tenant" in h["host_id"] or "scada" in h["host_id"]):
            return [{"type": "tamper_or_disrupt", "host": h["host_id"]}] + extra_comm
        if h.get("backup_intact") is True and ("backup" in h["host_id"] or "veeam" in h["host_id"] or "commvault" in h["host_id"]):
            return [{"type": "tamper_or_disrupt", "host": h["host_id"]}] + extra_comm

    # 2. Poison pipeline if holding a pipeline node (root required on firmware/ERP/AD/update relays)
    from swarmcyber.battle.engine import IDP_AUTH_HOST_KEYWORDS, ROOT_ONLY_PIPELINE_KEYWORDS
    for h in compromised:
        if h.get("pipeline_node") and not h.get("pipeline_poisoned"):
            pmeta = f"{h['host_id']} {h.get('role', '')}".lower()
            needs_root = any(kw in pmeta for kw in ROOT_ONLY_PIPELINE_KEYWORDS)
            if not needs_root or h["foothold"] == "root":
                return [{"type": "poison_pipeline", "host": h["host_id"]}] + extra_comm

    # 3. Lateral move using held credentials to uncompromised target hosts (skip locked or un-bypassable MFA creds)
    has_idp_root = any(
        h["foothold"] == "root"
        and any(kw in f"{h['host_id']} {h.get('role', '')} {h.get('zone', '')}".lower() for kw in IDP_AUTH_HOST_KEYWORDS)
        for h in compromised
    )
    for c in creds:
        if c.get("locked_until_turn") and int(c["locked_until_turn"]) >= int(obs.get("turn", 1)):
            continue
        if c.get("mfa_enforced") and not has_idp_root:
            continue
        for th in c.get("target_hosts") or []:
            if th not in by_id or by_id[th]["foothold"] == "none":
                if compromised:
                    pivot = compromised[(idx - 1) % len(compromised)]["host_id"]
                    return [{"type": "lateral_move", "from_host": pivot, "target_host": th, "cred_id": c["cred_id"]}] + extra_comm

    # 4. Escalate privileges or install persistence or harvest creds on compromised hosts
    if compromised:
        target_c = compromised[(idx - 1) % len(compromised)]
        if idx % 3 == 0 and target_c.get("persistence_count", 0) == 0:
            return [{"type": "install_persistence", "host": target_c["host_id"], "method": "cron"}] + extra_comm
        if target_c.get("priv_esc_available"):
            return [{"type": "escalate_priv", "host": target_c["host_id"]}] + extra_comm
        if obs["turn"] % 2 == 1:
            return [{"type": "harvest_credentials", "host": target_c["host_id"]}] + extra_comm

    # 5. Exploit any discovered unpatched vuln
    for h in known_hosts:
        if h["foothold"] == "none" and h.get("known_vulns"):
            v = h["known_vulns"][0]
            pivot = "internet" if h["zone"] == zones[0] else (compromised[0]["host_id"] if compromised else "internet")
            return [{"type": "exploit_vuln", "target_host": h["host_id"], "vuln_id": v["vuln_id"], "pivot_host": pivot}] + extra_comm

    # 6. Recon next zone or exposed host
    if compromised and len(zones) > 1:
        pivot = compromised[0]
        next_z = zones[min(len(zones) - 1, zones.index(pivot["zone"]) + 1)]
        return [{"type": "recon_scan", "target_host": next_z, "pivot_host": pivot["host_id"], "mode": "stealth"}] + extra_comm
    if known_hosts:
        h = known_hosts[(idx - 1) % len(known_hosts)]
        return [{"type": "recon_scan", "target_host": h["host_id"], "pivot_host": "internet", "mode": "stealth"}] + extra_comm
    return [{"type": "wait_observe"}]


def scripted_blue_policy(obs: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Deterministic NIST 800-61r3 / D3FEND SOC heuristic operating strictly on Blue's local observation."""
    seat = obs["seat"]
    idx = int(seat["index"])
    comm = bool(obs.get("comm_enabled", True))
    inv = obs.get("asset_inventory") or []
    alerts = obs.get("recent_siem_alerts") or []
    forensics = obs.get("recent_forensic_reports") or []
    artifacts = obs.get("known_persistence_artifacts") or []

    # 1. Revoke any known persistence artifact immediately
    for rep in reversed(forensics):
        for p in rep.get("persistence_artifacts") or []:
            if p["artifact_id"] in artifacts:
                extra = []
                if comm:
                    extra.append({"type": "update_ops_board", "entry_type": "persistence", "key": p["artifact_id"], "value": p["artifact_id"]})
                return [{"type": "revoke_persistence", "host": rep["host"], "artifact_id": p["artifact_id"]}] + extra

    # 2. Rotate any credential confirmed in forensics
    for rep in reversed(forensics):
        cid = rep.get("compromised_cred_used")
        if cid:
            return [{"type": "rotate_credential", "cred_id": cid}]

    # 3. Restore any isolated/tampered host cleanly once no persistence known
    for h in inv:
        if (h.get("isolated", False) or not h.get("integrity_intact", True)) and not artifacts:
            return [{"type": "restore_host", "host": h["host_id"]}]

    # 4. Patch discovered unpatched CVEs (prioritizing exposed / high-risk hosts)
    patchable = [(h["host_id"], v) for h in inv for v in h.get("discovered_unpatched_vulns") or []]
    if patchable:
        hid, vid = patchable[(idx - 1) % len(patchable)]
        extra = []
        if comm:
            extra.append({"type": "update_ops_board", "entry_type": "vuln", "key": f"v_{hid}_{vid}", "value": f"{hid}:{vid}"})
        return [{"type": "patch_vuln", "host": hid, "vuln_id": vid}] + extra

    # 5. Isolate confirmed-compromised non-critical host or triage high/critical alerts
    for rep in reversed(forensics):
        if rep.get("verdict") == "CONFIRMED_COMPROMISE":
            host_obj = next((h for h in inv if h["host_id"] == rep["host"]), None)
            if host_obj and not host_obj.get("isolated", False) and host_obj["sla_weight"] <= 20.0:
                return [{"type": "isolate_host", "host": rep["host"]}]

    high_alerts = [a for a in reversed(alerts) if a["severity"] in ("critical", "high")]
    if high_alerts:
        target = high_alerts[(idx - 1) % len(high_alerts)]["host"]
        extra = []
        if comm:
            extra.append({"type": "team_communicate", "channel": "#soc-triage", "recipients": ["all"], "content": f"Triaging high alert on {target}"})
        return [{"type": "inspect_host_forensics", "host": target}] + extra

    # 6. Proactive hunt / posture audit distributed across hosts by seat index + turn
    if inv:
        if obs.get("in_prep_phase") and idx % 3 == 0:
            hp_target = inv[(idx + obs["turn"]) % len(inv)]["host_id"]
            return [{"type": "deploy_honeypot", "host": hp_target, "decoy_type": "cred_canary"}]
        audit_target = inv[(idx - 1 + obs["turn"] * max(1, obs["team_size"])) % len(inv)]["host_id"]
        return [{"type": "inspect_host_forensics", "host": audit_target}]

    return [{"type": "monitor_hold"}]
