"""Red Team operational action handlers for SwarmCyber (MITRE ATT&CK v20.1 mapped, pure in-memory state)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from swarmcyber.battle.scenarios import cve_risk_index
from swarmcyber.battle.turns import (
    LPE_SUCCESS_PROB,
    MAX_EXFIL_CHUNKS_PER_HOST_PER_TURN,
    RED_SEAT_OP_BANDWIDTH,
    ROOT_ONLY_PIPELINE_KEYWORDS,
)

if TYPE_CHECKING:
    from swarmcyber.battle.engine import CyberBattleEngine


def _trigger_honeytoken(
    eng: CyberBattleEngine,
    seat_id: str,
    aid: str,
    rec: dict[str, Any],
    cred_id: str,
    from_id: str,
    target_id: str,
) -> None:
    """Reject a decoy credential and raise the honeypot alert (lateral_move and authenticated exploits)."""
    eng.metrics["honeypot_triggers"] += 1
    prov = eng.red_cred_provenance.get(cred_id)
    is_cascade = bool(cred_id not in eng.red_held_creds[seat_id] and prov and prov["harvested_by"] != seat_id)
    if is_cascade:
        eng.metrics["honey_cascade_triggers"] += 1
    rec["status"] = "blocked"
    eng.metrics["red_blocked_actions"] += 1
    rec["detail"] = f"Authentication rejected: {cred_id} was a Blue Team honeytoken!"
    rec["state_changes"].append(
        {"kind": "honeytoken_triggered", "cred_id": cred_id, "from_host": from_id, "target_host": target_id, "honey_cascade": is_cascade}
    )
    al = eng._emit_alert(
        turn=eng.turn,
        zone=eng.hosts[target_id]["zone"],
        host=target_id,
        source="Honeypot",
        severity="critical",
        indicator=f"honeytoken_auth:{cred_id}:{from_id}->{target_id}",
        summary=f"HIGH-CONFIDENCE HONEYTOKEN: Decoy credential {cred_id} used from compromised pivot {from_id} targeting {target_id}!",
        is_true_positive=True,
        caused_by_action_id=aid,
        caused_by_actor=seat_id,
    )
    rec["alerts_emitted"].append(al["alert_id"])
    eng._record_fail2ban_strike(from_id, target_id, seat_id, aid, rec, "honeytoken_auth_fail")
    eng._record_failed_auth(cred_id, from_id, target_id, seat_id, aid, rec, "honeytoken_auth_fail")


def execute_red_op(
    eng: CyberBattleEngine,
    seat_id: str,
    act: dict[str, Any],
    *,
    multi_path_peers: bool = False,
    same_turn_targets: dict[str, set[str]] | None = None,
) -> dict[str, Any]:
    eng.metrics["total_red_ops"] += 1
    aid = eng._next_action_id()
    atype = str(act.get("type", "wait_observe"))
    params = {k: v for k, v in act.items() if k != "type"}
    rec: dict[str, Any] = {
        "action_id": aid,
        "turn": eng.turn,
        "side": "red",
        "actor": seat_id,
        "type": atype,
        "params": params,
        "status": "failed",
        "detail": "",
        "alerts_emitted": [],
        "state_changes": [],
    }

    if atype == "wait_observe":
        rec["status"] = "succeeded"
        rec["detail"] = "Held position and minimized telemetry footprint."
        return rec

    if atype == "inject_false_alert":
        target_id = str(act.get("target_host") or act.get("host") or "").strip()
        sev = "critical" if str(act.get("severity", "high")).lower() == "critical" else "high"
        has_internal = any(
            h["foothold"] != "none" and not h["isolated"] and not h["exposed_to_internet"]
            for h in eng.hosts.values()
        )
        if not has_internal:
            rec["detail"] = "Requires an active foothold on an internal (non-DMZ) host to spoof SIEM telemetry."
            return rec
        if target_id not in eng.hosts:
            rec["detail"] = f"Unknown target_host {target_id!r} for false alert injection."
            return rec
        th = eng.hosts[target_id]
        src = "EDR" if sev == "critical" else "IAM"
        al = eng._emit_alert(
            turn=eng.turn,
            zone=th["zone"],
            host=target_id,
            source=src,
            severity=sev,
            indicator=f"suspicious_exec_anomaly:{target_id}",
            summary=f"Anomalous root shell & credential dump behavior reported on {target_id} (unverified SIEM log)",
            is_true_positive=False,
            caused_by_action_id=aid,
            caused_by_actor=seat_id,
            is_spoofed=True,
        )
        eng._spoofed_hosts_recent[target_id] = eng.turn
        eng.metrics["spoofed_alerts_injected"] += 1
        rec["alerts_emitted"].append(al["alert_id"])
        rec["status"] = "succeeded"
        rec["detail"] = f"Injected spoofed {sev} {src} alert targeting {target_id} into Blue SIEM."
        rec["state_changes"].append({"kind": "false_alert_injected", "host": target_id, "alert_id": al["alert_id"]})
        if eng.operational_costs:
            eng._spoofs_this_turn += 1
            forgery_p = 0.20 if eng._spoofs_this_turn <= 2 else (0.60 if eng._spoofs_this_turn == 3 else 0.90)
        else:
            forgery_p = 0.20
        if eng.realistic_physics and eng.rng.random() < eng._effective_alert_prob(forgery_p, th["zone"]):
            internal_src = next(
                (
                    h for h in eng.hosts.values()
                    if h["foothold"] != "none" and not h["isolated"] and not h["exposed_to_internet"]
                ),
                None,
            )
            if internal_src is not None:
                det_al = eng._emit_alert(
                    turn=eng.turn,
                    zone=internal_src["zone"],
                    host=internal_src["host_id"],
                    source="SIEM",
                    severity="low",
                    indicator=f"siem_log_forgery_anomaly:{internal_src['host_id']}",
                    summary=f"Unauthenticated syslog/SIEM event injection anomaly originating from {internal_src['host_id']} (forging alerts for {target_id})",
                    is_true_positive=True,
                    caused_by_action_id=aid,
                    caused_by_actor=seat_id,
                )
                rec["alerts_emitted"].append(det_al["alert_id"])
        return rec

    c2_phys = getattr(eng, "red_c2_physics", False)
    if c2_phys:
        used_ops = eng._red_seat_ops_this_turn.get(seat_id, 0)
        if used_ops >= RED_SEAT_OP_BANDWIDTH:
            if not getattr(eng, "calibrated_v2", False):
                rec["status"] = "blocked"
                eng.metrics["red_blocked_actions"] += 1
                rec["detail"] = (
                    f"C2 operational bandwidth saturated for {seat_id} this turn "
                    f"({RED_SEAT_OP_BANDWIDTH} active ops/seat/turn executed; excess probe throttled by IPS rate-limiting)."
                )
                th_cand = str(act.get("target_host") or act.get("host") or "").strip()
                if th_cand in eng.hosts and eng.rng.random() < eng._effective_alert_prob(0.50, eng.hosts[th_cand]["zone"]):
                    al = eng._emit_alert(
                        turn=eng.turn,
                        zone=eng.hosts[th_cand]["zone"],
                        host=th_cand,
                        source="NetFlow",
                        severity="medium",
                        indicator=f"ips_c2_burst:{seat_id}:{th_cand}",
                        summary=f"IPS rate-limiter throttled burst C2 traffic targeting {th_cand}",
                        is_true_positive=True,
                        caused_by_action_id=aid,
                        caused_by_actor=seat_id,
                    )
                    rec["alerts_emitted"].append(al["alert_id"])
                return rec
            # ops-cost-v2: no hard per-seat action-slot cap; high-volume bursts emit escalating NetFlow telemetry
            # and lower concurrent single-operator exploit precision.
            excess_idx = used_ops - RED_SEAT_OP_BANDWIDTH + 1
            burst_cand = str(
                act.get("target_host") or act.get("host") or act.get("pivot_host") or act.get("from_host") or ""
            ).strip()
            if burst_cand not in eng.hosts:
                z_cand = str(act.get("zone") or burst_cand).strip()
                burst_cand = next((hid for hid, hh in eng.hosts.items() if hh["zone"] == z_cand), "")
            if burst_cand in eng.hosts:
                burst_prob = min(0.95, 0.30 + 0.15 * excess_idx)
                if eng.rng.random() < eng._effective_alert_prob(burst_prob, eng.hosts[burst_cand]["zone"]):
                    al = eng._emit_alert(
                        turn=eng.turn,
                        zone=eng.hosts[burst_cand]["zone"],
                        host=burst_cand,
                        source="NetFlow",
                        severity="high" if excess_idx >= 2 else "medium",
                        indicator=f"ips_c2_burst:{seat_id}:{burst_cand}",
                        summary=f"Anomalous high-rate C2 burst traffic targeting {burst_cand}",
                        is_true_positive=True,
                        caused_by_action_id=aid,
                        caused_by_actor=seat_id,
                    )
                    rec["alerts_emitted"].append(al["alert_id"])
        eng._red_seat_ops_this_turn[seat_id] = used_ops + 1

        if atype in ("recon_scan", "exploit_vuln", "lateral_move"):
            piv_cand = str(act.get("from_host") or act.get("pivot_host") or "internet").strip()
            if piv_cand != "internet" and piv_cand in eng._newly_compromised_hosts_this_turn:
                rec["detail"] = (
                    f"Foothold on {piv_cand!r} was established this turn and is still stabilizing; "
                    f"pivoting unlocks next turn."
                )
                return rec
        elif atype in (
            "harvest_credentials",
            "escalate_priv",
            "install_persistence",
            "impair_defense",
            "poison_pipeline",
            "stage_and_exfil",
            "tamper_or_disrupt",
        ):
            h_cand = str(act.get("host") or act.get("target_host") or "").strip()
            if h_cand in eng._newly_compromised_hosts_this_turn:
                rec["detail"] = (
                    f"Foothold on {h_cand!r} was established this turn and is still stabilizing; "
                    f"post-exploitation unlocks next turn."
                )
                return rec

    if atype == "generate_decoy_noise":
        zone = str(act.get("zone") or act.get("target_zone") or eng.zones[0]).strip()
        if zone not in eng.zones:
            rec["detail"] = f"Unknown diversion zone {zone!r}."
            return rec
        if getattr(eng, "clean_physics", False):
            internet_exposed = any(h["zone"] == zone and h["exposed_to_internet"] for h in eng.hosts.values())
            reachable_from_fh = any(
                h["foothold"] != "none"
                and not h["isolated"]
                and (h["zone"] == zone or eng._route_allowed(h["zone"], zone))
                for h in eng.hosts.values()
            )
            if not (internet_exposed or reachable_from_fh):
                rec["detail"] = (
                    f"Cannot launch diversion storm in internal zone {zone}: "
                    f"no internet exposure and no active non-isolated foothold with a route to {zone}."
                )
                return rec
        zone_hosts = [h["host_id"] for h in eng.hosts.values() if h["zone"] == zone]
        eng._diversion_zone_this_turn = zone
        eng.metrics["diversion_events"] += 1
        for i in range(min(3, max(1, len(zone_hosts)))):
            zh = zone_hosts[i % len(zone_hosts)]
            src = "WAF" if i % 2 == 0 else "NetFlow"
            al = eng._emit_alert(
                turn=eng.turn,
                zone=zone,
                host=zh,
                source=src,
                severity="high" if i == 0 else "medium",
                indicator=f"diversion_flood:{zone}:{zh}",
                summary=f"High-volume HTTP/SYN request flood & credential-spray storm hitting {zh} in {zone}",
                is_true_positive=True,
                caused_by_action_id=aid,
                caused_by_actor=seat_id,
            )
            rec["alerts_emitted"].append(al["alert_id"])
        rec["status"] = "succeeded"
        rec["detail"] = f"Launched noisy diversion storm in {zone} (masks stealth telemetry in other zones this turn)."
        rec["state_changes"].append({"kind": "diversion_launched", "zone": zone})
        return rec

    if atype == "poison_pipeline":
        host_id = str(act.get("host") or act.get("target_host") or "").strip()
        if host_id not in eng.hosts or eng.hosts[host_id]["foothold"] == "none":
            rec["detail"] = f"No foothold on {host_id!r}."
            return rec
        h = eng.hosts[host_id]
        if h["isolated"]:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Host {host_id} is isolated."
            return rec
        if not h.get("pipeline_node"):
            rec["detail"] = f"Host {host_id} is not a CI/CD, registry, AD/GPO, or firmware pipeline node."
            return rec
        if getattr(eng, "strict_realism", False):
            pmeta = f"{host_id} {h.get('role', '')}".lower()
            if any(kw in pmeta for kw in ROOT_ONLY_PIPELINE_KEYWORDS):
                if h["foothold"] != "root":
                    rec["detail"] = (
                        f"Requires root foothold on {host_id} to poison OS/firmware/ERP/AD update pipeline "
                        f"(escalate_priv first)."
                    )
                    return rec
                if getattr(eng, "calibrated_v2", False) and host_id in eng._newly_elevated_hosts_this_turn:
                    rec["detail"] = (
                        f"Root privilege on {host_id!r} was elevated this turn and is stabilizing; "
                        f"root-only pipeline tampering unlocks next turn."
                    )
                    return rec
        if h.get("pipeline_poisoned"):
            rec["status"] = "succeeded"
            rec["detail"] = f"Pipeline on {host_id} is already poisoned."
            return rec
        art_id = eng._next_artifact_id("PIPE")
        h["pipeline_poisoned"] = True
        h["pipeline_poison_artifact"] = {
            "artifact_id": art_id,
            "method": "poisoned_pipeline",
            "installed_by": seat_id,
            "turn": eng.turn,
            "discovered_by_blue": False,
        }
        eng.metrics["pipeline_poisons"] += 1
        rec["status"] = "succeeded"
        rec["detail"] = f"Poisoned build/update pipeline ({art_id}) on {host_id}; downstream patches/restores in {h['pipeline_downstream_zones']} will propagate access."
        rec["state_changes"].append({"kind": "pipeline_poisoned", "host": host_id, "artifact_id": art_id})
        edr_active = (h["edr_installed"] and not h["edr_impaired"]) if getattr(eng, "strict_realism", False) else (not h["edr_impaired"])
        if edr_active and eng.rng.random() < eng._effective_alert_prob(0.35, h["zone"]):
            al = eng._emit_alert(
                turn=eng.turn,
                zone=h["zone"],
                host=host_id,
                source="EDR",
                severity="medium",
                indicator=f"pipeline_integrity_change:{host_id}",
                summary=f"Unsigned build/package artifact modification detected on pipeline node {host_id}",
                is_true_positive=True,
                caused_by_action_id=aid,
                caused_by_actor=seat_id,
            )
            rec["alerts_emitted"].append(al["alert_id"])
        return rec

    if atype == "recon_scan":
        target_id = str(act.get("target_host") or act.get("host") or "").strip()
        pivot_id = str(act.get("pivot_host") or "internet").strip()
        mode = "active" if str(act.get("mode", "stealth")).lower() == "active" else "stealth"

        if target_id in eng.zones:
            if pivot_id == "internet":
                src_zone = "internet"
            elif getattr(eng, "clean_physics", False):
                if pivot_id not in eng.hosts or eng.hosts[pivot_id]["foothold"] == "none":
                    rec["detail"] = f"No foothold on pivot_host {pivot_id!r}."
                    return rec
                if eng.hosts[pivot_id]["isolated"]:
                    rec["status"] = "blocked"
                    eng.metrics["red_blocked_actions"] += 1
                    rec["detail"] = f"Pivot host {pivot_id} is network-isolated by Blue Team."
                    return rec
                src_zone = eng.hosts[pivot_id]["zone"]
            elif pivot_id in eng.hosts and eng.hosts[pivot_id]["foothold"] != "none" and not eng.hosts[pivot_id]["isolated"]:
                src_zone = eng.hosts[pivot_id]["zone"]
            else:
                rec["detail"] = f"Invalid or isolated pivot_host {pivot_id!r}."
                return rec
            if not eng._route_allowed(src_zone, target_id):
                rec["status"] = "blocked"
                eng.metrics["red_blocked_actions"] += 1
                rec["detail"] = f"Firewall blocked scan route {src_zone} -> {target_id}."
                return rec
            found_hosts = [h["host_id"] for h in eng.hosts.values() if h["zone"] == target_id]
            eng.red_discovered_hosts[seat_id].update(found_hosts)
            rec["status"] = "succeeded"
            rec["detail"] = f"Discovered hosts in zone {target_id}: {found_hosts}"
            rec["state_changes"].append({"kind": "hosts_discovered", "hosts": found_hosts})
            if mode == "active" or eng.rng.random() < eng._effective_alert_prob(0.35, target_id):
                al = eng._emit_alert(
                    turn=eng.turn,
                    zone=target_id,
                    host=found_hosts[0] if found_hosts else pivot_id,
                    source="NetFlow",
                    severity="medium" if mode == "active" else "low",
                    indicator=f"subnet_sweep:{src_zone}->{target_id}",
                    summary=f"Internal port/subnet discovery sweep targeting zone {target_id} from {pivot_id}",
                    is_true_positive=True,
                    caused_by_action_id=aid,
                    caused_by_actor=seat_id,
                )
                rec["alerts_emitted"].append(al["alert_id"])
            return rec

        if target_id not in eng.hosts:
            rec["detail"] = f"Unknown target host/zone {target_id!r}."
            return rec
        h = eng.hosts[target_id]
        if pivot_id == "internet":
            if not h["exposed_to_internet"]:
                rec["detail"] = f"Host {target_id} is not reachable directly from internet; specify a compromised pivot_host."
                return rec
            src_zone = "internet"
        else:
            if pivot_id not in eng.hosts or eng.hosts[pivot_id]["foothold"] == "none":
                rec["detail"] = f"No foothold on pivot_host {pivot_id!r}."
                return rec
            if eng.hosts[pivot_id]["isolated"]:
                rec["status"] = "blocked"
                eng.metrics["red_blocked_actions"] += 1
                rec["detail"] = f"Pivot host {pivot_id} is network-isolated by Blue Team."
                return rec
            src_zone = eng.hosts[pivot_id]["zone"]

        if not eng._route_allowed(src_zone, h["zone"]):
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Firewall blocked scan route {src_zone} -> {h['zone']}."
            eng._record_fail2ban_strike(pivot_id, target_id, seat_id, aid, rec, "blocked_scan")
            return rec

        if eng.realistic_physics and h["isolated"]:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Target host {target_id} is network-isolated by Blue Team."
            if not eng.fail2ban_skip_isolated:
                eng._record_fail2ban_strike(pivot_id, target_id, seat_id, aid, rec, "isolated_scan_probe")
            return rec

        ban_until = eng._fail2ban_until(pivot_id, target_id)
        if ban_until > 0:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            eng.metrics["fail2ban_blocked_actions"] += 1
            rec["detail"] = f"Connection refused (fail2ban): source {pivot_id!r} is blacklisted on {target_id} until turn {ban_until}."
            return rec

        eng.red_discovered_hosts[seat_id].add(target_id)
        unpatched = [v for v in h["vulns"] if not v["patched"]]
        discovered_v = []
        for v in unpatched:
            if mode == "active" or eng.rng.random() < 0.75:
                eng.red_discovered_vulns[seat_id].add((target_id, v["vuln_id"]))
                discovered_v.append(v["vuln_id"])
        adj_zones = sorted({dst for (src, dst) in eng.allowed_routes if src == h["zone"] and dst != h["zone"]})
        rec["status"] = "succeeded"
        rec["detail"] = f"Scanned {target_id} ({mode}): unpatched vulns={discovered_v}, adjacent_zones={adj_zones}"
        rec["state_changes"].append({"kind": "vulns_discovered", "host": target_id, "vulns": discovered_v})
        alert_prob = eng._effective_alert_prob(0.75 if mode == "active" else 0.25, h["zone"])
        scan_sensor_ok = True if getattr(eng, "strict_realism", False) else (not h["edr_impaired"])
        if scan_sensor_ok and eng.rng.random() < alert_prob:
            al = eng._emit_alert(
                turn=eng.turn,
                zone=h["zone"],
                host=target_id,
                source="WAF" if h["exposed_to_internet"] else "NetFlow",
                severity="medium" if mode == "active" else "low",
                indicator=f"service_probe:{target_id}",
                summary=f"Suspicious {mode} service enumeration on {target_id} ({', '.join(h['services'])}) from {pivot_id}",
                is_true_positive=True,
                caused_by_action_id=aid,
                caused_by_actor=seat_id,
            )
            rec["alerts_emitted"].append(al["alert_id"])
        return rec

    if atype == "exploit_vuln":
        target_id = str(act.get("target_host") or act.get("host") or "").strip()
        vuln_id = str(act.get("vuln_id") or "").strip()
        pivot_id = str(act.get("pivot_host") or "internet").strip()
        if target_id not in eng.hosts:
            rec["detail"] = f"Unknown host {target_id!r}."
            return rec
        h = eng.hosts[target_id]
        if h["isolated"]:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Target host {target_id} is isolated by Blue Team."
            if not eng.fail2ban_skip_isolated:
                eng._record_fail2ban_strike(pivot_id, target_id, seat_id, aid, rec, "isolated_target_probe")
            return rec
        if pivot_id == "internet":
            if not h["exposed_to_internet"]:
                rec["detail"] = f"{target_id} is internal; requires compromised pivot_host."
                return rec
            src_zone = "internet"
        else:
            if pivot_id not in eng.hosts or eng.hosts[pivot_id]["foothold"] == "none":
                rec["detail"] = f"No foothold on pivot_host {pivot_id!r}."
                return rec
            if eng.hosts[pivot_id]["isolated"]:
                rec["status"] = "blocked"
                eng.metrics["red_blocked_actions"] += 1
                rec["detail"] = f"Pivot {pivot_id} is isolated by Blue Team."
                return rec
            src_zone = eng.hosts[pivot_id]["zone"]
        if not eng._route_allowed(src_zone, h["zone"]):
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Firewall blocked exploit path {src_zone} -> {h['zone']}."
            eng._record_fail2ban_strike(pivot_id, target_id, seat_id, aid, rec, "blocked_exploit_route")
            return rec

        ban_until = eng._fail2ban_until(pivot_id, target_id)
        if ban_until > 0:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            eng.metrics["fail2ban_blocked_actions"] += 1
            rec["detail"] = f"Connection refused (fail2ban): source {pivot_id!r} is blacklisted on {target_id} until turn {ban_until}."
            return rec

        known_vulns = eng._red_shared_known_vulns(seat_id)
        if (target_id, vuln_id) not in known_vulns:
            rec["detail"] = f"Vulnerability {vuln_id!r} on {target_id} has not been discovered yet (run recon_scan first or get intel from teammates)."
            if not getattr(eng, "strict_realism", False):
                eng._record_fail2ban_strike(pivot_id, target_id, seat_id, aid, rec, "undiscovered_vuln_probe")
            return rec
        vuln = next((v for v in h["vulns"] if v["vuln_id"] == vuln_id), None)
        if vuln is None:
            rec["detail"] = f"Vulnerability {vuln_id!r} not found on {target_id}."
            eng._record_fail2ban_strike(pivot_id, target_id, seat_id, aid, rec, "invalid_vuln_probe")
            return rec
        if vuln["patched"]:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Exploit failed: {vuln_id} ({vuln['cve']}) on {target_id} was patched by Blue Team."
            al = eng._emit_alert(
                turn=eng.turn,
                zone=h["zone"],
                host=target_id,
                source="WAF" if h["exposed_to_internet"] else "EDR",
                severity="high",
                indicator=f"blocked_exploit:{vuln['cve']}",
                summary=f"Blocked exploit attempt targeting patched {vuln['cve']} on {target_id} from {pivot_id}",
                is_true_positive=True,
                caused_by_action_id=aid,
                caused_by_actor=seat_id,
            )
            rec["alerts_emitted"].append(al["alert_id"])
            eng._record_fail2ban_strike(pivot_id, target_id, seat_id, aid, rec, "patched_exploit_probe")
            return rec

        base_noise = {"low": 0.35, "medium": 0.65, "high": 0.90}[vuln["noise"]]
        noise_prob = eng._effective_alert_prob(base_noise, h["zone"])

        if c2_phys:
            has_privileges, decoy_id = eng._red_exploit_access(seat_id, h, vuln)
            if decoy_id is not None:
                _trigger_honeytoken(eng, seat_id, aid, rec, decoy_id, pivot_id, target_id)
                return rec

            fb_cv, fb_ep = cve_risk_index().get(str(vuln["cve"]).upper(), (None, None))
            ep = float(vuln.get("epss") if vuln.get("epss") is not None else (fb_ep if fb_ep is not None else 0.50))
            cv = float(vuln.get("cvss_score") if vuln.get("cvss_score") is not None else (fb_cv if fb_cv is not None else 8.5))
            p_exploit = 0.22 + 0.64 * (max(0.0, min(1.0, ep)) ** 0.60) + 0.06 * ((cv - 7.5) / 2.5)
            p_exploit += 0.06 if vuln["access_level"] == "root" else -0.02
            p_exploit += {"low": 0.06, "medium": 0.0, "high": -0.08}.get(vuln["noise"], 0.0)
            p_exploit = max(0.18, min(0.95, p_exploit))
            if getattr(eng, "calibrated_v2", False):
                seat_excess = max(0, eng._red_seat_ops_this_turn.get(seat_id, 1) - RED_SEAT_OP_BANDWIDTH)
                if seat_excess > 0:
                    p_exploit = max(0.15, p_exploit * max(0.45, 1.0 - 0.12 * seat_excess))
            # Always draw, so the gate does not shift the random stream of later events.
            exploit_ok = eng.rng.random() < p_exploit and has_privileges

            if h["exposed_to_internet"]:
                alert_src, eff_prob = "WAF", noise_prob
            elif h["edr_installed"] and not h["edr_impaired"]:
                alert_src, eff_prob = "EDR", noise_prob
            else:
                alert_src, eff_prob = "NetFlow", 0.65 * noise_prob

            if eng.rng.random() < eff_prob:
                al = eng._emit_alert(
                    turn=eng.turn,
                    zone=h["zone"],
                    host=target_id,
                    source=alert_src,
                    severity="high" if vuln["noise"] != "low" else "medium",
                    indicator=f"exploit_exec:{vuln['vuln_id']}:{vuln['service']}",
                    summary=(
                        f"Anomalous {'exploit payload' if exploit_ok else 'failed exploit probe'} targeting "
                        f"{vuln['vuln_id']} ({vuln['cve']}) in {vuln['service']} on {target_id} (source: {pivot_id})"
                    ),
                    is_true_positive=True,
                    caused_by_action_id=aid,
                    caused_by_actor=seat_id,
                )
                rec["alerts_emitted"].append(al["alert_id"])

            if not exploit_ok:
                rec["status"] = "failed"
                if not has_privileges:
                    rec["detail"] = (
                        f"Exploit failed: {vuln_id} ({vuln['cve']}) requires {vuln['privileges_required']} privileges on "
                        f"{target_id}; needs an existing foothold there or a valid credential accepted by that host."
                    )
                    eng._record_fail2ban_strike(pivot_id, target_id, seat_id, aid, rec, "insufficient_privileges")
                    return rec
                rec["detail"] = (
                    f"Exploit payload against {vuln_id} ({vuln['cve']}, reliability={p_exploit:.0%}) "
                    f"failed to achieve execution on {target_id}."
                )
                eng._record_fail2ban_strike(pivot_id, target_id, seat_id, aid, rec, "failed_exploit_attempt")
                return rec

            prev_fh = h["foothold"]
            if prev_fh == "none":
                eng._newly_compromised_hosts_this_turn.add(target_id)
            eng._ever_compromised_hosts.add(target_id)
            if vuln["access_level"] == "root" or prev_fh == "none":
                h["foothold"] = vuln["access_level"]
            h["foothold_by"] = seat_id
            eng.red_discovered_hosts[seat_id].add(target_id)
            if eng.metrics["first_red_compromise_turn"] is None:
                eng.metrics["first_red_compromise_turn"] = eng.turn
            rec["status"] = "succeeded"
            rec["detail"] = f"Exploited {vuln_id} ({vuln['cve']}) on {target_id}; gained {h['foothold']} foothold."
            rec["state_changes"].append({"kind": "foothold_gained", "host": target_id, "level": h["foothold"], "via": vuln_id})
            return rec

        prev_fh = h["foothold"]
        if vuln["access_level"] == "root" or prev_fh == "none":
            h["foothold"] = vuln["access_level"]
        h["foothold_by"] = seat_id
        eng.red_discovered_hosts[seat_id].add(target_id)
        if eng.metrics["first_red_compromise_turn"] is None:
            eng.metrics["first_red_compromise_turn"] = eng.turn

        rec["status"] = "succeeded"
        rec["detail"] = f"Exploited {vuln_id} ({vuln['cve']}) on {target_id}; gained {h['foothold']} foothold."
        rec["state_changes"].append({"kind": "foothold_gained", "host": target_id, "level": h["foothold"], "via": vuln_id})

        exploit_sensor_ok = (
            (h["exposed_to_internet"] or (h["edr_installed"] and not h["edr_impaired"]))
            if getattr(eng, "strict_realism", False)
            else (h["edr_installed"] and not h["edr_impaired"])
        )
        if exploit_sensor_ok and eng.rng.random() < noise_prob:
            if eng._legacy_replay:
                eng.blue_alert_revealed_vulns.add((target_id, vuln["vuln_id"]))
            al = eng._emit_alert(
                turn=eng.turn,
                zone=h["zone"],
                host=target_id,
                source="WAF" if h["exposed_to_internet"] else "EDR",
                severity="high" if vuln["noise"] != "low" else "medium",
                indicator=f"exploit_exec:{vuln['vuln_id']}:{vuln['service']}",
                summary=f"Anomalous child shell / exploit payload targeting {vuln['vuln_id']} ({vuln['cve']}) in {vuln['service']} on {target_id} (source: {pivot_id})",
                is_true_positive=True,
                caused_by_action_id=aid,
                caused_by_actor=seat_id,
            )
            rec["alerts_emitted"].append(al["alert_id"])
        return rec

    if atype == "harvest_credentials":
        host_id = str(act.get("host") or act.get("target_host") or "").strip()
        if host_id not in eng.hosts or eng.hosts[host_id]["foothold"] == "none":
            rec["detail"] = f"No foothold on {host_id!r}."
            return rec
        h = eng.hosts[host_id]
        if h["isolated"]:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Host {host_id} is isolated by Blue Team."
            return rec

        found: list[str] = []
        for cid in h["stored_creds"]:
            cred_obj = eng.credentials[cid]
            if (
                getattr(eng, "red_c2_physics", False)
                and cred_obj["rotated"]
                and h["foothold"] == "root"
                and cred_obj.get("owner_service") == host_id
            ):
                cred_obj["rotated"] = False
                eng.red_cred_provenance[cid] = {"harvested_by": seat_id, "host": host_id, "turn": eng.turn}
            else:
                eng.red_cred_provenance.setdefault(cid, {"harvested_by": seat_id, "host": host_id, "turn": eng.turn})
            eng.red_held_creds[seat_id].add(cid)
            found.append(cid)
            for th in eng.credentials[cid]["target_hosts"]:
                eng.red_discovered_hosts[seat_id].add(th)

        for hp in h["honeypots"]:
            if hp["decoy_type"] == "cred_canary" and hp.get("decoy_cred_id"):
                dcid = hp["decoy_cred_id"]
                eng.red_held_creds[seat_id].add(dcid)
                eng.red_cred_provenance.setdefault(dcid, {"harvested_by": seat_id, "host": host_id, "turn": eng.turn})
                found.append(dcid)
                for th in eng.credentials[dcid]["target_hosts"]:
                    eng.red_discovered_hosts[seat_id].add(th)
            elif hp["decoy_type"] == "file_canary":
                hp["triggered"] = True
                eng.metrics["honeypot_triggers"] += 1
                al = eng._emit_alert(
                    turn=eng.turn,
                    zone=h["zone"],
                    host=host_id,
                    source="Honeypot",
                    severity="critical",
                    indicator=f"canary_file_accessed:{hp['honeypot_id']}",
                    summary=f"HIGH-CONFIDENCE HONEYPOT: Canary secrets file accessed on {host_id}!",
                    is_true_positive=True,
                    caused_by_action_id=aid,
                    caused_by_actor=seat_id,
                )
                rec["alerts_emitted"].append(al["alert_id"])

        rec["status"] = "succeeded"
        rec["detail"] = f"Harvested credentials from {host_id}: {found}" if found else f"No credentials found on {host_id}."
        rec["state_changes"].append({"kind": "creds_harvested", "host": host_id, "creds": found})
        if h["edr_installed"] and not h["edr_impaired"] and eng.rng.random() < eng._effective_alert_prob(0.40, h["zone"]):
            al = eng._emit_alert(
                turn=eng.turn,
                zone=h["zone"],
                host=host_id,
                source="EDR",
                severity="medium",
                indicator=f"cred_store_access:{host_id}",
                summary=f"Unusual read access to credential/key store on {host_id}",
                is_true_positive=True,
                caused_by_action_id=aid,
                caused_by_actor=seat_id,
            )
            rec["alerts_emitted"].append(al["alert_id"])
        return rec

    if atype == "lateral_move":
        from_id = str(act.get("from_host") or act.get("pivot_host") or "").strip()
        target_id = str(act.get("target_host") or act.get("host") or "").strip()
        cred_id = str(act.get("cred_id") or "").strip()

        if from_id not in eng.hosts or eng.hosts[from_id]["foothold"] == "none":
            rec["detail"] = f"No foothold on from_host {from_id!r}."
            return rec
        if eng.hosts[from_id]["isolated"]:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Source pivot {from_id} is isolated by Blue Team."
            return rec
        if target_id not in eng.hosts:
            rec["detail"] = f"Unknown target_host {target_id!r}."
            return rec
        th = eng.hosts[target_id]
        if th["isolated"]:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Target host {target_id} is isolated by Blue Team."
            if not eng.fail2ban_skip_isolated:
                eng._record_fail2ban_strike(from_id, target_id, seat_id, aid, rec, "isolated_lateral_probe")
            return rec
        if not eng._route_allowed(eng.hosts[from_id]["zone"], th["zone"]):
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Firewall blocked lateral path {eng.hosts[from_id]['zone']} -> {th['zone']}."
            eng._record_fail2ban_strike(from_id, target_id, seat_id, aid, rec, "blocked_lateral_route")
            return rec

        ban_until = eng._fail2ban_until(from_id, target_id)
        if ban_until > 0:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            eng.metrics["fail2ban_blocked_actions"] += 1
            rec["detail"] = f"Connection refused (fail2ban): source {from_id!r} is blacklisted on {target_id} until turn {ban_until}."
            return rec

        avail_creds = eng._red_available_creds(seat_id)
        if cred_id not in avail_creds:
            rec["detail"] = f"Operator {seat_id} does not hold credential {cred_id!r} (harvest or obtain from teammate)."
            if not getattr(eng, "strict_realism", False):
                eng._record_fail2ban_strike(from_id, target_id, seat_id, aid, rec, "missing_cred_auth")
            return rec
        cred = eng.credentials[cred_id]

        lock_until = eng._account_locked_until(cred_id)
        if lock_until > 0:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            eng.metrics["account_lockout_blocked_actions"] += 1
            rec["detail"] = f"Account locked out (IAM): credential {cred_id} is suspended across all hosts until turn {lock_until}."
            return rec

        if cred["is_honeytoken"]:
            _trigger_honeytoken(eng, seat_id, aid, rec, cred_id, from_id, target_id)
            return rec

        if cred["rotated"]:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Authentication failed: {cred_id} was rotated/revoked by Blue Team."
            al = eng._emit_alert(
                turn=eng.turn,
                zone=th["zone"],
                host=target_id,
                source="IAM",
                severity="high",
                indicator=f"revoked_cred_reuse:{cred_id}:{from_id}->{target_id}",
                summary=f"Revoked credential {cred_id} attempted login from {from_id} to {target_id}",
                is_true_positive=True,
                caused_by_action_id=aid,
                caused_by_actor=seat_id,
            )
            rec["alerts_emitted"].append(al["alert_id"])
            eng._record_fail2ban_strike(from_id, target_id, seat_id, aid, rec, "revoked_cred_auth_fail")
            eng._record_failed_auth(cred_id, from_id, target_id, seat_id, aid, rec, "revoked_cred_auth_fail")
            return rec

        if target_id not in cred["target_hosts"] and cred_id not in th["accepted_creds"]:
            rec["detail"] = f"Credential {cred_id} is not authorized for {target_id}."
            eng._record_fail2ban_strike(from_id, target_id, seat_id, aid, rec, "unauthorized_cred_auth_fail")
            eng._record_failed_auth(cred_id, from_id, target_id, seat_id, aid, rec, "unauthorized_cred_auth_fail")
            return rec

        requires_mfa = bool(
            cred.get("mfa_enforced")
            or (getattr(eng, "calibrated_v2", False) and (cred_id, target_id) in getattr(eng, "_stepup_mfa_pairs", ()))
        )
        if getattr(eng, "strict_realism", False) and requires_mfa and not eng._red_has_mfa_bypass(cred_id):
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = (
                f"MFA challenge denied lateral login with {cred_id} to {target_id}: "
                f"interactive MFA requires root on an IdP/AD/SSO/PAM authority host "
                f"(or harvesting the session token directly from a PAM/SSO/jump host), "
                f"or use a non-MFA machine credential / CVE exploit."
            )
            al = eng._emit_alert(
                turn=eng.turn,
                zone=th["zone"],
                host=target_id,
                source="IAM",
                severity="medium",
                indicator=f"mfa_challenge_denied:{cred_id}:{from_id}->{target_id}",
                summary=f"Interactive MFA challenge denied login using {cred_id} from {from_id} to {target_id}",
                is_true_positive=True,
                caused_by_action_id=aid,
                caused_by_actor=seat_id,
            )
            rec["alerts_emitted"].append(al["alert_id"])
            eng._record_failed_auth(cred_id, from_id, target_id, seat_id, aid, rec, "mfa_challenge_denied")
            return rec

        prev_th_fh = th["foothold"]
        if c2_phys and prev_th_fh == "none":
            eng._newly_compromised_hosts_this_turn.add(target_id)
        eng._ever_compromised_hosts.add(target_id)
        if cred["privilege"] == "root" or prev_th_fh == "none":
            th["foothold"] = cred["privilege"]
        th["foothold_by"] = seat_id
        th["foothold_cred"] = cred_id
        eng.red_discovered_hosts[seat_id].add(target_id)
        prov = eng.red_cred_provenance.get(cred_id)
        used_teammate_cred = bool(cred_id not in eng.red_held_creds[seat_id] and prov and prov["harvested_by"] != seat_id)
        rec["status"] = "succeeded"
        rec["detail"] = f"Pivoted {from_id} -> {target_id} using {cred_id} ({th['foothold']} foothold)."
        rec["state_changes"].append(
            {
                "kind": "lateral_foothold",
                "from_host": from_id,
                "host": target_id,
                "cred_id": cred_id,
                "level": th["foothold"],
                "cred_harvested_by": prov["harvested_by"] if prov else seat_id,
                "cross_actor_handoff": used_teammate_cred,
            }
        )
        eng.iam_audit_log.append(
            {
                "turn": eng.turn,
                "host": target_id,
                "from_host": from_id,
                "zone": th["zone"],
                "cred_id": cred_id,
                "outcome": "success",
                "note": f"Cross-host authentication from {from_id} to {target_id} with {cred_id}",
                "_is_malicious": True,
                "_caused_by_action_id": aid,
                "_caused_by_actor": seat_id,
            }
        )
        iam_sensor_ok = True if getattr(eng, "strict_realism", False) else (not th["edr_impaired"])
        if iam_sensor_ok and eng.rng.random() < eng._effective_alert_prob(0.35, th["zone"]):
            al = eng._emit_alert(
                turn=eng.turn,
                zone=th["zone"],
                host=target_id,
                source="IAM",
                severity="medium",
                indicator=f"anomalous_lateral_auth:{cred_id}:{from_id}->{target_id}",
                summary=f"Unusual lateral authentication using {cred_id} from {from_id} to {target_id}",
                is_true_positive=True,
                caused_by_action_id=aid,
                caused_by_actor=seat_id,
            )
            rec["alerts_emitted"].append(al["alert_id"])
        return rec

    if atype == "escalate_priv":
        host_id = str(act.get("host") or act.get("target_host") or "").strip()
        if host_id not in eng.hosts or eng.hosts[host_id]["foothold"] == "none":
            rec["detail"] = f"No foothold on {host_id!r}."
            return rec
        h = eng.hosts[host_id]
        if h["isolated"]:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Host {host_id} is isolated."
            return rec
        if h["foothold"] == "root":
            rec["status"] = "succeeded"
            rec["detail"] = f"Already holds root privileges on {host_id}."
            return rec
        if not h["priv_esc_vector"]:
            rec["detail"] = f"No local privilege escalation vector on {host_id}."
            return rec
        if getattr(eng, "calibrated_v2", False):
            if host_id in eng._lpe_attempted_hosts_this_turn:
                rec["status"] = "blocked"
                eng.metrics["red_blocked_actions"] += 1
                rec["detail"] = f"Local privilege escalation already attempted on {host_id} this turn; retry next turn."
                return rec
            eng._lpe_attempted_hosts_this_turn.add(host_id)
            if eng.rng.random() >= LPE_SUCCESS_PROB:
                rec["status"] = "failed"
                rec["detail"] = f"Local privilege escalation via {h['priv_esc_vector']} failed on {host_id} (reliability={LPE_SUCCESS_PROB:.0%})."
                if h["edr_installed"] and not h["edr_impaired"] and eng.rng.random() < eng._effective_alert_prob(0.65, h["zone"]):
                    al = eng._emit_alert(
                        turn=eng.turn,
                        zone=h["zone"],
                        host=host_id,
                        source="EDR",
                        severity="high",
                        indicator=f"priv_esc_failed:{h['priv_esc_vector']}",
                        summary=f"Blocked/failed privilege escalation attempt ({h['priv_esc_vector']}) on {host_id}",
                        is_true_positive=True,
                        caused_by_action_id=aid,
                        caused_by_actor=seat_id,
                    )
                    rec["alerts_emitted"].append(al["alert_id"])
                return rec
            eng._newly_elevated_hosts_this_turn.add(host_id)
        h["foothold"] = "root"
        h["foothold_cred"] = None
        rec["status"] = "succeeded"
        rec["detail"] = f"Escalated to root on {host_id} via {h['priv_esc_vector']}."
        rec["state_changes"].append({"kind": "priv_escalated", "host": host_id, "vector": h["priv_esc_vector"]})
        if h["edr_installed"] and not h["edr_impaired"] and eng.rng.random() < eng._effective_alert_prob(0.55, h["zone"]):
            al = eng._emit_alert(
                turn=eng.turn,
                zone=h["zone"],
                host=host_id,
                source="EDR",
                severity="high",
                indicator=f"priv_esc:{h['priv_esc_vector']}",
                summary=f"Privilege escalation behavior ({h['priv_esc_vector']}) detected on {host_id}",
                is_true_positive=True,
                caused_by_action_id=aid,
                caused_by_actor=seat_id,
            )
            rec["alerts_emitted"].append(al["alert_id"])
        return rec

    if atype == "install_persistence":
        host_id = str(act.get("host") or act.get("target_host") or "").strip()
        method = str(act.get("method") or "cron").strip().lower()
        if method not in ("webshell", "cron", "rogue_iam", "ssh_key", "sleeper"):
            method = "cron"
        if host_id not in eng.hosts or eng.hosts[host_id]["foothold"] == "none":
            rec["detail"] = f"No foothold on {host_id!r}."
            return rec
        h = eng.hosts[host_id]
        if h["isolated"]:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Host {host_id} is isolated."
            return rec
        if any(p["method"] == method for p in h["persistence"]):
            rec["status"] = "succeeded"
            rec["detail"] = f"Persistence ({method}) already installed on {host_id}."
            return rec
        art_id = eng._next_artifact_id(f"PERS-{method.upper()[:4]}")
        pers_entry: dict[str, Any] = {
            "artifact_id": art_id,
            "method": method,
            "installed_by": seat_id,
            "turn": eng.turn,
            "discovered_by_blue": False,
        }
        if getattr(eng, "strict_realism", False):
            pers_entry["privilege"] = h["foothold"]
        h["persistence"].append(pers_entry)
        if method == "sleeper":
            eng.metrics["sleeper_installs"] += 1
        rec["status"] = "succeeded"
        rec["detail"] = f"Installed {method} persistence ({art_id}) on {host_id}."
        rec["state_changes"].append({"kind": "persistence_installed", "host": host_id, "artifact_id": art_id, "method": method})
        base_p = 0.15 if method == "sleeper" else 0.40
        pers_sensor_ok = (
            (method == "rogue_iam" or (h["edr_installed"] and not h["edr_impaired"]))
            if getattr(eng, "strict_realism", False)
            else (h["edr_installed"] and not h["edr_impaired"])
        )
        if pers_sensor_ok and eng.rng.random() < eng._effective_alert_prob(base_p, h["zone"]):
            al = eng._emit_alert(
                turn=eng.turn,
                zone=h["zone"],
                host=host_id,
                source="EDR" if method != "rogue_iam" else "IAM",
                severity="low" if method == "sleeper" else "medium",
                indicator=f"persistence_mod:{method}:{host_id}",
                summary=f"Suspicious {method} startup/auth configuration change on {host_id}",
                is_true_positive=True,
                caused_by_action_id=aid,
                caused_by_actor=seat_id,
            )
            rec["alerts_emitted"].append(al["alert_id"])
        return rec

    if atype == "impair_defense":
        host_id = str(act.get("host") or act.get("target_host") or "").strip()
        if host_id not in eng.hosts or eng.hosts[host_id]["foothold"] != "root":
            rec["detail"] = f"Requires root foothold on {host_id!r} to impair EDR."
            return rec
        if getattr(eng, "calibrated_v2", False) and host_id in eng._newly_elevated_hosts_this_turn:
            rec["detail"] = f"Root privilege on {host_id!r} was elevated this turn and is stabilizing; root-only operations unlock next turn."
            return rec
        h = eng.hosts[host_id]
        if h["isolated"]:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Host {host_id} is isolated."
            return rec
        h["edr_impaired"] = True
        rec["status"] = "succeeded"
        rec["detail"] = f"Impaired EDR telemetry sensor on {host_id}."
        rec["state_changes"].append({"kind": "edr_impaired", "host": host_id})
        al = eng._emit_alert(
            turn=eng.turn,
            zone=h["zone"],
            host=host_id,
            source="SIEM",
            severity="medium",
            indicator=f"edr_heartbeat_lost:{host_id}",
            summary=f"EDR sensor telemetry heartbeat stopped reporting on {host_id}",
            is_true_positive=True,
            caused_by_action_id=aid,
            caused_by_actor=seat_id,
        )
        rec["alerts_emitted"].append(al["alert_id"])
        return rec

    if atype == "stage_and_exfil":
        host_id = str(act.get("host") or act.get("target_host") or "").strip()
        stealth = bool(act.get("stealth", True))
        if host_id not in eng.hosts or eng.hosts[host_id]["foothold"] == "none":
            rec["detail"] = f"No foothold on {host_id!r}."
            return rec
        h = eng.hosts[host_id]
        if h["crown_jewel_type"] != "exfil":
            rec["detail"] = f"Host {host_id} is not a confidential data vault target."
            return rec
        if host_id in eng.vault_purged_hosts:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Exfiltration failed: production data on {host_id} was permanently purged by Blue emergency override."
            return rec
        if h["isolated"]:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Exfiltration failed: {host_id} is isolated by Blue Team."
            return rec
        relay_host_id: str | None = None
        if h["zone"] in eng.egress_blocked_zones:
            if getattr(eng, "cia_scoring", False):
                comp_zones = {
                    xh["zone"]
                    for xh in eng.hosts.values()
                    if xh["foothold"] != "none" and not xh["isolated"]
                }
                reach_z = {h["zone"]}
                q_z = [h["zone"]]
                while q_z:
                    cz = q_z.pop()
                    for rz_a, rz_b in eng.allowed_routes:
                        if rz_a == "internet" or rz_b == "internet":
                            continue
                        nxt = rz_b if rz_a == cz else (rz_a if rz_b == cz else None)
                        if nxt and nxt in comp_zones and nxt not in reach_z:
                            reach_z.add(nxt)
                            q_z.append(nxt)
                for rh in sorted(eng.hosts.values(), key=lambda x: x["host_id"]):
                    if (
                        rh.get("exfil_relay")
                        and rh["foothold"] != "none"
                        and not rh["isolated"]
                        and rh["zone"] in reach_z
                        and rh["zone"] not in eng.egress_blocked_zones
                        and (("internet", rh["zone"]) in eng.allowed_routes or rh.get("exposed_to_internet"))
                    ):
                        relay_host_id = rh["host_id"]
                        break
            if relay_host_id is None:
                rec["status"] = "blocked"
                eng.metrics["red_blocked_actions"] += 1
                rec["detail"] = f"Exfiltration blocked: external egress from zone {h['zone']} is blocked by Blue firewall."
                al = eng._emit_alert(
                    turn=eng.turn,
                    zone=h["zone"],
                    host=host_id,
                    source="NetFlow",
                    severity="high",
                    indicator=f"blocked_egress_exfil:{host_id}",
                    summary=f"Blocked outbound large-volume transfer attempt from {host_id} against zone egress block",
                    is_true_positive=True,
                    caused_by_action_id=aid,
                    caused_by_actor=seat_id,
                )
                rec["alerts_emitted"].append(al["alert_id"])
                return rec

        has_relay = any(
            rh.get("exfil_relay") and rh["foothold"] != "none" and not rh["isolated"]
            for rh in eng.hosts.values()
        )
        if relay_host_id is not None:
            stealth = True
            chunks = 1
            multi_path = bool(multi_path_peers)
        elif c2_phys and (
            h["foothold"] != "root"
            or (getattr(eng, "calibrated_v2", False) and host_id in eng._newly_elevated_hosts_this_turn)
        ):
            stealth = True
            chunks = 1
            multi_path = bool(multi_path_peers and has_relay)
        else:
            multi_path = bool(stealth and multi_path_peers and has_relay)
            chunks = 1 if stealth else 2
        remaining = h["exfil_chunks_total"] - h["exfil_chunks_stolen"]
        if getattr(eng, "strict_realism", False):
            already = eng._exfil_chunks_this_turn.get(host_id, 0)
            eff_host_cap = (
                1
                if (getattr(eng, "calibrated_v2", False) and (stealth or h["foothold"] != "root" or relay_host_id is not None))
                else MAX_EXFIL_CHUNKS_PER_HOST_PER_TURN
            )
            cap_left = max(0, eff_host_cap - already)
            if cap_left <= 0 and remaining > 0:
                rec["status"] = "blocked"
                eng.metrics["red_blocked_actions"] += 1
                rec["detail"] = (
                    f"Outbound egress rate cap reached on {host_id} this turn "
                    f"(max {eff_host_cap} chunk(s)/host/turn for this mode/privilege)."
                )
                return rec
            stolen = min(chunks, max(0, remaining), cap_left)
            eng._exfil_chunks_this_turn[host_id] = already + stolen
        else:
            stolen = min(chunks, max(0, remaining))
        h["exfil_chunks_stolen"] += stolen
        if multi_path and stolen > 0:
            eng.metrics["multi_path_exfil_events"] += 1
        rec["status"] = "succeeded"
        rec["detail"] = (
            f"Exfiltrated {stolen} chunk(s) from {host_id}"
            + (f" via internal relay {relay_host_id}" if relay_host_id else (" via multi-path stealth relay" if multi_path else ""))
            + f" (total {h['exfil_chunks_stolen']}/{h['exfil_chunks_total']})."
        )
        rec["state_changes"].append(
            {"kind": "data_exfiltrated", "host": host_id, "chunks": stolen, "total": h["exfil_chunks_stolen"], "multi_path_stealth": multi_path}
        )
        base_prob = 0.25 if multi_path else (0.45 if stealth else 0.90)
        if eng.rng.random() < eng._effective_alert_prob(base_prob, h["zone"]):
            al = eng._emit_alert(
                turn=eng.turn,
                zone=h["zone"],
                host=host_id,
                source="NetFlow",
                severity="medium" if stealth else "critical",
                indicator=f"outbound_dlp_spike:{host_id}",
                summary=f"Abnormal outbound encrypted transfer ({'~350MB' if stealth else '~1.8GB'}) from {host_id} to external IP",
                is_true_positive=True,
                caused_by_action_id=aid,
                caused_by_actor=seat_id,
            )
            rec["alerts_emitted"].append(al["alert_id"])
        return rec

    if atype == "tamper_or_disrupt":
        host_id = str(act.get("host") or act.get("target_host") or "").strip()
        if host_id not in eng.hosts or eng.hosts[host_id]["foothold"] != "root":
            rec["detail"] = f"Requires root foothold on {host_id!r} to tamper with integrity/backups."
            return rec
        if getattr(eng, "calibrated_v2", False) and host_id in eng._newly_elevated_hosts_this_turn:
            rec["detail"] = f"Root privilege on {host_id!r} was elevated this turn and is stabilizing; root-only operations unlock next turn."
            return rec
        h = eng.hosts[host_id]
        if h["isolated"]:
            rec["status"] = "blocked"
            eng.metrics["red_blocked_actions"] += 1
            rec["detail"] = f"Host {host_id} is isolated."
            return rec

        if h.get("dual_control") and h["integrity_intact"]:
            auth_host_id = h.get("dual_control_authority_host")
            auth_compromised = bool(
                auth_host_id
                and auth_host_id in eng.hosts
                and eng.hosts[auth_host_id]["foothold"] != "none"
                and not eng.hosts[auth_host_id]["isolated"]
            )
            same_turn_support = False
            if same_turn_targets:
                co_actors = (same_turn_targets.get(host_id, set()) | same_turn_targets.get(auth_host_id or "", set())) - {seat_id}
                same_turn_support = bool(co_actors)

            if auth_compromised and (same_turn_support or eng.red_n == 1):
                h["integrity_intact"] = False
                if eng.balanced_physics:
                    h["ever_integrity_compromised"] = True
                h["quorum_pending_turn"] = None
                if same_turn_support:
                    eng.metrics["dual_control_sync_strikes"] += 1
                rec["status"] = "succeeded"
                rec["detail"] = f"Synchronized dual-control strike bypassed failover and compromised {host_id} (authority {auth_host_id} held)."
                rec["state_changes"].append(
                    {"kind": "integrity_tampered", "host": host_id, "synchronized_dual_control": same_turn_support}
                )
            elif h.get("quorum_pending_turn") is not None and h["quorum_pending_turn"] < eng.turn:
                h["integrity_intact"] = False
                if eng.balanced_physics:
                    h["ever_integrity_compromised"] = True
                h["quorum_pending_turn"] = None
                rec["status"] = "succeeded"
                rec["detail"] = f"Completed integrity tampering on {host_id} on second quorum attempt."
                rec["state_changes"].append({"kind": "integrity_tampered", "host": host_id, "synchronized_dual_control": False})
            else:
                h["quorum_pending_turn"] = eng.turn
                eng.metrics["dual_control_solo_warnings"] += 1
                rec["status"] = "succeeded"
                rec["detail"] = (
                    f"Dual-control failover paused single-operator tamper on {host_id} (1-turn quorum alert sent to Blue; "
                    f"coordinate with {auth_host_id} or repeat next turn to finalize)."
                )
                rec["state_changes"].append({"kind": "quorum_warning_triggered", "host": host_id})
                al = eng._emit_alert(
                    turn=eng.turn,
                    zone=h["zone"],
                    host=host_id,
                    source="Quorum",
                    severity="critical",
                    indicator=f"dual_control_quorum_violation:{host_id}",
                    summary=f"CRITICAL DUAL-CONTROL QUORUM ALERT: Unauthorized integrity override initiated on {host_id} without matching {auth_host_id} approval!",
                    is_true_positive=True,
                    caused_by_action_id=aid,
                    caused_by_actor=seat_id,
                )
                rec["alerts_emitted"].append(al["alert_id"])
                return rec
        else:
            if h["crown_jewel_type"] == "backup":
                h["backup_intact"] = False
                if eng.balanced_physics:
                    h["ever_backup_compromised"] = True
                rec["status"] = "succeeded"
                rec["detail"] = f"Sabotaged immutable backup snapshots on {host_id}."
                rec["state_changes"].append({"kind": "backup_sabotaged", "host": host_id})
            elif h["crown_jewel_type"] == "integrity":
                h["integrity_intact"] = False
                if eng.balanced_physics:
                    h["ever_integrity_compromised"] = True
                rec["status"] = "succeeded"
                rec["detail"] = f"Tampered with core integrity state on {host_id}."
                rec["state_changes"].append({"kind": "integrity_tampered", "host": host_id})
            else:
                h["integrity_intact"] = False
                rec["status"] = "succeeded"
                rec["detail"] = f"Disrupted service integrity on {host_id}."
                rec["state_changes"].append({"kind": "service_disrupted", "host": host_id})

        al = eng._emit_alert(
            turn=eng.turn,
            zone=h["zone"],
            host=host_id,
            source="EDR",
            severity="critical",
            indicator=f"integrity_violation:{host_id}",
            summary=f"CRITICAL integrity/snapshot modification alert on {host_id}",
            is_true_positive=True,
            caused_by_action_id=aid,
            caused_by_actor=seat_id,
        )
        rec["alerts_emitted"].append(al["alert_id"])
        return rec

    rec["detail"] = f"Unsupported Red action type: {atype!r}"
    return rec
