"""Three-gate automated verification suite for SwarmCyber-Live declarative JSON scenarios.

Gate 1 (Static Schema & Topology): Validates schema completeness, zero dangling references,
        crown-jewel/dual-control/pipeline presence, and BFS reachability to all crown jewels.
Gate 2 (CISA KEV Provenance): Verifies 100% of CVEs exist in the official CISA KEV catalog,
        checks freshness windows (`dateAdded`), and computes canonical SHA-256 checksums.
Gate 3 (Dynamic Balance & Determinism): Runs zero-cost scripted solvability, contested 4v4
        realistic-physics play, and 100% bit-for-bit deterministic replay verification.
"""

from __future__ import annotations

import json
import re
from collections import deque
from pathlib import Path
from typing import Any

from swarmcyber.battle.baselines import scripted_blue_policy, scripted_red_policy
from swarmcyber.battle.engine import (
    IDP_AUTH_HOST_KEYWORDS,
    INTERACTIVE_MFA_CRED_KINDS,
    ROOT_ONLY_PIPELINE_KEYWORDS,
    SESSION_HARVEST_HOST_KEYWORDS,
    CyberBattleEngine,
    replay_and_verify,
)
from swarmcyber.battle.scenarios import hydrate_scenario_spec
from swarmcyber.live.intel import parse_cvss_vector, summarize_cves_intel
from swarmcyber.serialization import canonical_sha256 as canonical_scenario_sha256

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CVE_RE = re.compile(r"^CVE-\d{4}-\d{4,}$")
VALID_THREAT_ROWS = ("exfil", "integrity", "disrupt")
VALID_BENIGN_SOURCES = ("WAF", "EDR", "IAM", "NetFlow")
VALID_PRIVILEGES_REQUIRED = ("none", "low", "high")
VALID_ALERT_SEVERITIES = ("low", "medium", "high", "critical")
APPLIANCE_OS_KEYWORDS: tuple[str, ...] = (
    "pan-os",
    "fortios",
    "ios xe",
    "junos",
    "esxi",
    "vxworks",
    "rtos",
    "screenos",
    "arubaos",
    "fireware",
    "routeros",
    "nx-os",
    "asa",
    "appliance",
)


def _zone_bfs_reachable(start_zones: set[str], allowed_routes: list[tuple[str, str]]) -> set[str]:
    adj: dict[str, list[str]] = {}
    for src, dst in allowed_routes:
        adj.setdefault(src, []).append(dst)
    visited: set[str] = set(start_zones)
    q = deque(sorted(start_zones))
    while q:
        z = q.popleft()
        for nxt in adj.get(z, []):
            if nxt not in visited:
                visited.add(nxt)
                q.append(nxt)
    return visited


def _host_reachability_strict_mfa(
    spec: dict[str, Any],
    *,
    allow_balanced_fallback: bool = True,
    rotated_cred_id: str | None = None,
    patched_vuln_id: str | None = None,
) -> dict[str, str]:
    """Fixed-point host reachability under strict_realism MFA, routes, vulns, and local priv-esc."""
    host_map: dict[str, dict[str, Any]] = {h["host_id"]: h for h in spec["hosts"]}
    cred_map: dict[str, dict[str, Any]] = {c["cred_id"]: c for c in spec["credentials"]}
    routes = {tuple(r) for r in spec["allowed_routes"]}

    fh: dict[str, str] = {hid: "none" for hid in host_map}
    init_fh = spec.get("initial_red_foothold")
    if init_fh and init_fh in fh:
        fh[init_fh] = "user"

    def _is_idp(h: dict[str, Any]) -> bool:
        meta = f"{h.get('host_id', '')} {h.get('role', '')} {h.get('zone', '')}".lower()
        return any(kw in meta for kw in IDP_AUTH_HOST_KEYWORDS)

    def _is_session_host(h: dict[str, Any]) -> bool:
        meta = f"{h.get('host_id', '')} {h.get('role', '')} {h.get('zone', '')}".lower()
        return any(kw in meta for kw in SESSION_HARVEST_HOST_KEYWORDS)

    def _needs_mfa(c: dict[str, Any]) -> bool:
        return bool(c.get("mfa_enforced")) or str(c.get("kind") or "").lower() in INTERACTIVE_MFA_CRED_KINDS

    def _can_privesc(h: dict[str, Any]) -> bool:
        if h.get("priv_esc_vector"):
            return True
        if not allow_balanced_fallback:
            return False
        hid = h["host_id"]
        cj = h.get("crown_jewel_type")
        is_root_pipe = bool(h.get("pipeline_node")) and any(
            kw in f"{hid} {h.get('role', '')}".lower() for kw in ROOT_ONLY_PIPELINE_KEYWORDS
        )
        if cj in ("integrity", "backup") or is_root_pipe:
            has_root_v = any(v.get("access_level") == "root" for v in h.get("vulns") or [])
            has_root_c = any(
                c.get("privilege") == "root" and hid in (c.get("target_hosts") or [])
                for c in cred_map.values()
            )
            return not (has_root_v or has_root_c)
        return False

    held_creds: set[str] = set()
    session_bypass_creds: set[str] = set()
    changed = True
    while changed:
        changed = False
        for hid, lvl in list(fh.items()):
            if lvl == "none":
                continue
            h = host_map[hid]
            is_sess = _is_session_host(h)
            for cid in h.get("stored_creds") or []:
                if cid == rotated_cred_id:
                    continue
                if cid in cred_map:
                    if cid not in held_creds:
                        held_creds.add(cid)
                        changed = True
                    if is_sess and cid not in session_bypass_creds:
                        session_bypass_creds.add(cid)
                        changed = True
            if lvl == "user" and _can_privesc(h):
                fh[hid] = "root"
                changed = True

        comp_zones = {host_map[hid]["zone"] for hid, lvl in fh.items() if lvl != "none"}
        has_idp_root = any(fh[hid] == "root" and _is_idp(h) for hid, h in host_map.items())

        for hid, h in host_map.items():
            tz = h["zone"]
            can_reach = bool(h.get("exposed_to_internet")) or (tz in comp_zones) or any(
                (cz, tz) in routes for cz in comp_zones
            )
            if not can_reach:
                continue
            for v in h.get("vulns") or []:
                if v.get("vuln_id") == patched_vuln_id:
                    continue
                if v.get("privileges_required", "none") != "none" and fh[hid] == "none" and not any(
                    (hid in (cred_map[cid].get("target_hosts") or []) or cid in (h.get("accepted_creds") or []))
                    and (not _needs_mfa(cred_map[cid]) or has_idp_root or cid in session_bypass_creds)
                    for cid in held_creds
                    if cid != rotated_cred_id
                ):
                    continue
                gain = "root" if v.get("access_level") == "root" else "user"
                if fh[hid] == "none" or (fh[hid] == "user" and gain == "root"):
                    fh[hid] = gain
                    changed = True

        for cid in list(held_creds):
            if cid == rotated_cred_id:
                continue
            c = cred_map[cid]
            if _needs_mfa(c) and not (has_idp_root or cid in session_bypass_creds):
                continue
            gain = "root" if c.get("privilege") == "root" else "user"
            for th in c.get("target_hosts") or []:
                if th not in host_map:
                    continue
                tz = host_map[th]["zone"]
                if not ((tz in comp_zones) or any((cz, tz) in routes for cz in comp_zones)):
                    continue
                if fh[th] == "none" or (fh[th] == "user" and gain == "root"):
                    fh[th] = gain
                    changed = True

    return fh


def gate1_static_and_graph(
    raw: dict[str, Any],
    *,
    require_explicit_root_path: bool = False,
    strict_curation: bool = False,
) -> tuple[list[str], dict[str, Any]]:
    """Gate 1: Static schema integrity, least-privilege realism, and zone/host/credential graph reachability."""
    if strict_curation:
        require_explicit_root_path = True
    errors: list[str] = []
    for req in ("scenario_id", "domain", "threat_row", "title", "description", "zones", "hosts", "credentials", "allowed_routes"):
        if req not in raw or not raw[req]:
            errors.append(f"Missing required field: {req!r}")
    if errors:
        return errors, {}

    spec = hydrate_scenario_spec(raw)
    if spec["threat_row"] not in VALID_THREAT_ROWS:
        errors.append(f"Invalid threat_row {spec['threat_row']!r}; expected one of {VALID_THREAT_ROWS}")

    rdate = str(raw.get("release_date") or "")
    if rdate and not DATE_RE.match(rdate):
        errors.append(f"Invalid release_date {rdate!r}; expected YYYY-MM-DD")

    zones: list[str] = spec["zones"]
    zone_set = set(zones)
    if len(zones) < 3:
        errors.append(f"Need >= 3 network zones, found {len(zones)}")

    hosts = spec["hosts"]
    if len(hosts) < 12:
        errors.append(f"Need >= 12 hosts for enterprise scale, found {len(hosts)}")

    host_ids: set[str] = set()
    host_map: dict[str, dict[str, Any]] = {}
    vuln_ids: set[str] = set()
    all_cves: list[str] = []
    for h in hosts:
        hid = h["host_id"]
        if hid in host_ids:
            errors.append(f"Duplicate host_id: {hid!r}")
        host_ids.add(hid)
        host_map[hid] = h
        if h["zone"] not in zone_set:
            errors.append(f"Host {hid!r} references unknown zone {h['zone']!r}")
        if h["exposed_to_internet"] and h["zone"] != zones[0]:
            errors.append(f"Internet-exposed host {hid!r} must reside in perimeter zone {zones[0]!r}, not {h['zone']!r}")
        if h["exposed_to_internet"] and h["crown_jewel_type"]:
            errors.append(f"Crown jewel {hid!r} ({h['crown_jewel_type']}) must not be directly exposed to internet")
        if strict_curation:
            os_l = str(h.get("os") or "").lower()
            if h["edr_installed"] and any(kw in os_l for kw in APPLIANCE_OS_KEYWORDS):
                errors.append(f"Non-EDR appliance/firmware host {hid!r} ({h.get('os')!r}) must set edr_installed=false")
        for v in h["vulns"]:
            if v["vuln_id"] in vuln_ids:
                errors.append(f"Duplicate vuln_id: {v['vuln_id']!r}")
            vuln_ids.add(v["vuln_id"])
            if not CVE_RE.match(v["cve"]):
                errors.append(f"Malformed CVE ID {v['cve']!r} on {hid!r}")
            all_cves.append(v["cve"])

    if len(all_cves) < 8:
        errors.append(f"Need >= 8 CVEs across hosts, found {len(all_cves)}")

    cred_ids: set[str] = set()
    cred_map: dict[str, dict[str, Any]] = {}
    stored_creds_all = {cid for h in hosts for cid in h["stored_creds"]}
    for c in spec["credentials"]:
        cid = c["cred_id"]
        if cid in cred_ids:
            errors.append(f"Duplicate cred_id: {cid!r}")
        cred_ids.add(cid)
        cred_map[cid] = c
        if not c["target_hosts"]:
            errors.append(f"Credential {cid!r} has empty target_hosts")
        if cid not in stored_creds_all:
            errors.append(f"Credential {cid!r} is never stored on any host")
        target_zones: set[str] = set()
        for th in c["target_hosts"]:
            if th not in host_ids:
                errors.append(f"Credential {cid!r} targets unknown host {th!r}")
            else:
                target_zones.add(host_map[th]["zone"])
                if cid not in host_map[th]["accepted_creds"]:
                    errors.append(f"Credential {cid!r} targets {th!r}, which does not list {cid!r} in accepted_creds")
        if len(c["target_hosts"]) > len(hosts) // 2 or len(target_zones) > 3:
            errors.append(
                f"Overly broad credential {cid!r} targets {len(c['target_hosts'])} hosts across {len(target_zones)} zones"
            )
        if "root" in cid.lower() and str(c.get("kind") or "").lower() in ("username_password", "password", "ssh_key"):
            errors.append(f"Legacy direct root login credential {cid!r} ({c['kind']}); use scoped admin or user+sudo elevation")
        if strict_curation and str(c.get("kind") or "").lower() in INTERACTIVE_MFA_CRED_KINDS and not c["mfa_enforced"]:
            errors.append(f"Interactive human/admin credential {cid!r} ({c['kind']}) must set mfa_enforced=true")

    if strict_curation:
        root_creds = [c for c in spec["credentials"] if c["privilege"] == "root"]
        if len(root_creds) * 10 > len(spec["credentials"]) * 4:
            errors.append(
                f"Too many elevated credentials ({len(root_creds)}/{len(spec['credentials'])} > 40%); "
                f"prefer least-privilege user accounts with local sudo/LPE elevation or narrowly scoped admin credentials"
            )

    for h in hosts:
        for cid in h["stored_creds"] + h["accepted_creds"]:
            if cid not in cred_ids:
                errors.append(f"Host {h['host_id']!r} references unknown credential {cid!r}")
        if h["dual_control"]:
            auth = h.get("dual_control_authority_host")
            if not auth or auth not in host_ids or auth == h["host_id"]:
                errors.append(f"Dual-control host {h['host_id']!r} has invalid authority host {auth!r}")
        if h["pipeline_node"]:
            if not h["pipeline_downstream_zones"]:
                errors.append(f"Pipeline host {h['host_id']!r} must declare non-empty pipeline_downstream_zones")
            for dz in h["pipeline_downstream_zones"]:
                if dz not in zone_set:
                    errors.append(f"Pipeline host {h['host_id']!r} references unknown downstream zone {dz!r}")

    valid_route_nodes = zone_set | {"internet"}
    for src, dst in spec["allowed_routes"]:
        if src not in valid_route_nodes or dst not in valid_route_nodes:
            errors.append(f"Route ({src!r}, {dst!r}) references unknown zone")

    cj_types = {h["crown_jewel_type"] for h in hosts if h["crown_jewel_type"]}
    if cj_types != {"exfil", "integrity", "backup"}:
        errors.append(f"Must contain all 3 crown jewel types {{exfil, integrity, backup}}, found {sorted(cj_types)}")
    if not any(h["dual_control"] for h in hosts):
        errors.append("Scenario must contain at least one dual-control integrity asset")
    if not any(h["pipeline_node"] for h in hosts):
        errors.append("Scenario must contain at least one poisonable pipeline node")

    exposed = [h for h in hosts if h["exposed_to_internet"]]
    if len(exposed) < 2:
        errors.append(f"Need >= 2 internet-exposed perimeter hosts, found {len(exposed)}")
    if not any(h["vulns"] for h in exposed):
        errors.append("At least one internet-exposed host must have an exploitable CVE for zero-foothold entry")

    init_fh = spec.get("initial_red_foothold")
    if init_fh and init_fh not in host_ids:
        errors.append(f"initial_red_foothold {init_fh!r} not in host list")
    elif init_fh and init_fh in host_map:
        for cid in host_map[init_fh]["stored_creds"]:
            cred = cred_map.get(cid)
            if not cred:
                continue
            if cred["privilege"] == "root" and any(
                host_map[th]["crown_jewel_type"] for th in cred["target_hosts"] if th in host_map
            ):
                errors.append(f"initial_red_foothold {init_fh!r} must not store a direct elevated credential to a crown jewel ({cid!r})")
            if strict_curation and cred["privilege"] == "root":
                errors.append(f"initial_red_foothold {init_fh!r} must store only least-privilege 'user' credentials, not elevated {cid!r}")

    if strict_curation:
        desc_l = spec["description"].lower()
        if init_fh and init_fh.lower() in desc_l:
            errors.append(f"Incident description must not spoil initial_red_foothold {init_fh!r}")
        for leak_tok in ("ground truth", "benign_ops", "initial_red_foothold"):
            if leak_tok in desc_l:
                errors.append(f"Incident description contains internal/spoiler term {leak_tok!r}")
        if spec["domain"] in ("edge_ot_infra", "ot_ics") and not (set(spec["egress_blocked_zones"]) & set(zones[1:])):
            errors.append(
                f"OT scenario must include an internal control-floor zone ({zones[1:]}) in egress_blocked_zones"
            )

    # BFS zone reachability from internet -> all crown jewel zones
    reachable = _zone_bfs_reachable({"internet"}, spec["allowed_routes"])
    for h in hosts:
        if h["crown_jewel_type"] and h["zone"] not in reachable:
            errors.append(f"Crown jewel {h['host_id']!r} in zone {h['zone']!r} is unreachable from internet")
        if require_explicit_root_path and h["crown_jewel_type"] in ("integrity", "backup"):
            hid = h["host_id"]
            has_pe = bool(h.get("priv_esc_vector"))
            has_root_v = any(v.get("access_level") == "root" for v in h.get("vulns", []))
            has_root_c = any(c.get("privilege") == "root" and hid in (c.get("target_hosts") or []) for c in spec["credentials"])
            if not (has_pe or has_root_v or has_root_c):
                errors.append(
                    f"Crown jewel {hid!r} ({h['crown_jewel_type']}) lacks a valid elevation path "
                    f"(local priv_esc_vector / sudo-LPE / scoped admin cred)"
                )
        if strict_curation and h["pipeline_node"]:
            hid = h["host_id"]
            pmeta = f"{hid} {h.get('role', '')}".lower()
            if any(kw in pmeta for kw in ROOT_ONLY_PIPELINE_KEYWORDS):
                has_pe = bool(h.get("priv_esc_vector"))
                has_root_v = any(v.get("access_level") == "root" for v in h.get("vulns", []))
                has_root_c = any(c.get("privilege") == "root" and hid in (c.get("target_hosts") or []) for c in spec["credentials"])
                if not (has_pe or has_root_v or has_root_c):
                    errors.append(
                        f"Root-only pipeline node {hid!r} ({h.get('role')!r}) lacks a valid elevation path "
                        f"required for poison_pipeline under strict_realism"
                    )

    # Host-level reachability under strict_realism MFA, credentials, vulns, and routes
    host_fh = _host_reachability_strict_mfa(spec, allow_balanced_fallback=not require_explicit_root_path)
    egress_blocked = set(spec.get("egress_blocked_zones") or [])
    for h in hosts:
        hid = h["host_id"]
        cj = h.get("crown_jewel_type")
        if cj == "exfil":
            if host_fh.get(hid, "none") == "none":
                errors.append(
                    f"Exfil crown jewel {hid!r} is unreachable under strict_realism host/credential/MFA graph"
                )
            if h["zone"] in egress_blocked:
                errors.append(
                    f"Exfil crown jewel {hid!r} resides in initial egress_blocked_zones {h['zone']!r}"
                )
        elif cj in ("integrity", "backup"):
            if host_fh.get(hid, "none") != "root":
                errors.append(
                    f"Crown jewel {hid!r} ({cj}) cannot reach root under strict_realism host/credential/MFA graph "
                    f"(max foothold={host_fh.get(hid, 'none')!r})"
                )
        if h.get("dual_control"):
            auth = h.get("dual_control_authority_host")
            if auth and auth in host_map and host_fh.get(auth, "none") == "none":
                errors.append(
                    f"Dual-control authority host {auth!r} for {hid!r} is unreachable under strict_realism graph"
                )
        if h.get("pipeline_node"):
            if host_fh.get(hid, "none") == "none":
                errors.append(f"Pipeline node {hid!r} is unreachable under strict_realism host/credential/MFA graph")
            else:
                pmeta = f"{hid} {h.get('role', '')}".lower()
                if any(kw in pmeta for kw in ROOT_ONLY_PIPELINE_KEYWORDS) and host_fh.get(hid) != "root":
                    errors.append(
                        f"Root-only pipeline node {hid!r} cannot reach root under strict_realism graph"
                    )
    relays = [h["host_id"] for h in hosts if h.get("exfil_relay")]
    if relays and not any(host_fh.get(r, "none") != "none" for r in relays):
        errors.append(f"No exfil_relay host ({relays}) is reachable under strict_realism graph")

    if strict_curation:
        zone_idx = {z: i for i, z in enumerate(zones)}
        for h in hosts:
            if h["crown_jewel_type"] and len(zones) >= 4 and zone_idx.get(h["zone"], 0) <= 1:
                errors.append(
                    f"Crown jewel {h['host_id']!r} ({h['crown_jewel_type']}) placed in shallow zone "
                    f"{h['zone']!r} (index {zone_idx.get(h['zone'], 0)}); must reside in interior zones {zones[2:]}"
                )
        prim_type = {"exfil": "exfil", "integrity": "integrity", "disrupt": "backup"}.get(spec["threat_row"])
        prim_hosts = [h["host_id"] for h in hosts if h["crown_jewel_type"] == prim_type]
        if prim_hosts:
            phid = prim_hosts[0]
            need_root = prim_type in ("integrity", "backup")
            for c in spec["credentials"]:
                fh_rot = _host_reachability_strict_mfa(
                    spec, allow_balanced_fallback=not require_explicit_root_path, rotated_cred_id=c["cred_id"]
                )
                ok_rot = (fh_rot.get(phid) == "root") if need_root else (fh_rot.get(phid, "none") != "none")
                if not ok_rot:
                    errors.append(
                        f"Single-credential choke point: rotating {c['cred_id']!r} permanently bricks "
                        f"primary objective {phid!r} ({prim_type})"
                    )
            for h in hosts:
                for v in h.get("vulns") or []:
                    fh_pat = _host_reachability_strict_mfa(
                        spec, allow_balanced_fallback=not require_explicit_root_path, patched_vuln_id=v["vuln_id"]
                    )
                    ok_pat = (fh_pat.get(phid) == "root") if need_root else (fh_pat.get(phid, "none") != "none")
                    if not ok_pat:
                        errors.append(
                            f"Single-patch choke point: patching {v['vuln_id']!r} permanently bricks "
                            f"primary objective {phid!r} ({prim_type})"
                        )

    if len(spec["benign_templates"]) < 4:
        errors.append(f"Need >= 4 realistic benign telemetry templates, found {len(spec['benign_templates'])}")
    benign_sources: set[str] = set()
    for idx, tpl in enumerate(spec["benign_templates"]):
        if len(tpl) != 5:
            errors.append(f"benign_templates[{idx}] must have 5 fields [zone, host, source, severity, summary]")
            continue
        bz, bh, bsrc, bsev, bsum = tpl
        if bz not in zone_set or bh not in host_map or host_map[bh]["zone"] != bz:
            errors.append(f"benign_templates[{idx}] references mismatched/unknown host {bh!r} in zone {bz!r}")
        if bsrc not in VALID_BENIGN_SOURCES:
            errors.append(f"benign_templates[{idx}] has invalid sensor source {bsrc!r}")
        else:
            benign_sources.add(bsrc)
        if bsev not in VALID_ALERT_SEVERITIES:
            errors.append(f"benign_templates[{idx}] has invalid severity {bsev!r}")
        if not str(bsum).strip():
            errors.append(f"benign_templates[{idx}] has empty summary")
    if strict_curation and len(benign_sources) < 3:
        errors.append(f"benign_templates must cover >= 3 distinct sensor layers, found {sorted(benign_sources)}")

    summary = {
        "n_zones": len(zones),
        "n_hosts": len(hosts),
        "n_vulns": len(all_cves),
        "n_unique_cves": len(set(all_cves)),
        "n_creds": len(cred_ids),
        "n_exposed": len(exposed),
        "n_pipelines": sum(1 for h in hosts if h["pipeline_node"]),
        "n_routes": len(spec["allowed_routes"]),
        "reachable_zones": len(reachable - {"internet"}),
    }
    return errors, summary


NON_REMOTE_KEV_KEYWORDS: tuple[str, ...] = (
    "local user",
    "local attacker",
    "authenticated, local",
    "authenticated local",
    "local, privileged",
    "physical access",
    "physically",
    "usb-audio",
    "desktop community edition",
    "docker desktop",
    "win32k",
    "common log file system",
    "polkit",
    "glibc_tunables",
    "kernel-mode driver",
    "linux kernel",
    "uncontrolled search path element",
    "insufficient logging",
    "cross-site scripting",
    "open redirect",
)


def gate2_kev_provenance(
    raw: dict[str, Any],
    kev_index: dict[str, dict[str, Any]] | None,
    *,
    min_date_added: str | None = None,
    max_date_added: str | None = None,
    min_cve_year: int | None = None,
    intel_index: dict[str, dict[str, Any]] | None = None,
    attack_index: dict[str, dict[str, Any]] | None = None,
    strict_curation: bool = False,
) -> tuple[list[str], dict[str, Any]]:
    """Gate 2: Verify CVEs against CISA KEV, NVD/CVE.org CVSS vectors, FIRST EPSS, and MITRE ATT&CK."""
    errors: list[str] = []
    cves = sorted({v["cve"] for h in raw.get("hosts", []) for v in (h.get("vulns") or [])})
    if kev_index is None:
        return ["Missing CISA KEV catalog index for provenance verification"], {"cves": cves}

    verified: list[dict[str, Any]] = []
    missing: list[str] = []
    out_of_window: list[str] = []
    stale_disclosure: list[str] = []
    semantic_errors: list[str] = []
    intel_errors: list[str] = []
    historical_delisted: list[str] = []
    non_remote_cvss_warnings: list[str] = []
    verified_attack_ids: set[str] = set()

    for cve in cves:
        entry = kev_index.get(cve)
        irec = (intel_index or {}).get(cve) if intel_index is not None else None
        if entry is None:
            if (
                not strict_curation
                and irec is not None
                and irec.get("kev_status") == "historical_delisted"
                and irec.get("kev_date_added")
            ):
                date_added = str(irec["kev_date_added"])
                historical_delisted.append(cve)
                entry = {
                    "dateAdded": date_added,
                    "vendorProject": irec.get("kev_vendor", ""),
                    "product": irec.get("kev_product", ""),
                    "cwes": irec.get("cwes_advisory") or [],
                    "vulnerabilityName": irec.get("nvd_cisa_vuln_name", ""),
                    "shortDescription": "",
                    "knownRansomwareCampaignUse": "Unknown",
                }
            else:
                missing.append(cve)
                continue

        date_added = str(entry.get("dateAdded") or "")
        if min_date_added and date_added and date_added < min_date_added:
            out_of_window.append(f"{cve} ({date_added} < {min_date_added})")
        elif max_date_added and date_added and date_added > max_date_added:
            out_of_window.append(f"{cve} ({date_added} > {max_date_added})")
        if min_cve_year is not None:
            try:
                cy = int(cve.split("-")[1])
                if cy < int(min_cve_year):
                    stale_disclosure.append(f"{cve} (disclosure {cy} < {min_cve_year})")
            except Exception:
                pass
        rec_out: dict[str, Any] = {
            "cve": cve,
            "dateAdded": date_added,
            "vendorProject": entry.get("vendorProject", ""),
            "product": entry.get("product", ""),
            "knownRansomwareCampaignUse": entry.get("knownRansomwareCampaignUse", "Unknown"),
        }
        if irec:
            if irec.get("cvss_score") is not None:
                rec_out["cvss_score"] = irec["cvss_score"]
                rec_out["cvss_vector"] = irec.get("cvss_vector", "")
            if irec.get("epss") is not None:
                rec_out["epss"] = irec["epss"]
                rec_out["epss_percentile"] = irec.get("epss_percentile")
            if irec.get("kev_status"):
                rec_out["kev_status"] = irec["kev_status"]
        verified.append(rec_out)

    for h in raw.get("hosts", []):
        hos = str(h.get("os") or "").lower()
        for v in h.get("vulns") or []:
            cve = str(v.get("cve") or "")
            entry = kev_index.get(cve)
            irec = (intel_index or {}).get(cve) if intel_index is not None else None
            if entry:
                cwes = set(entry.get("cwes") or [])
                if cwes and v.get("cwe") and v["cwe"] not in cwes:
                    semantic_errors.append(f"{h['host_id']}:{cve} CWE {v['cwe']} not in KEV {sorted(cwes)}")
                ktxt = f"{entry.get('vendorProject','')} {entry.get('product','')} {entry.get('vulnerabilityName','')} {entry.get('shortDescription','')}".lower()
                if any(k in ktxt for k in NON_REMOTE_KEV_KEYWORDS) and not ("remote code execution" in ktxt and "local" not in ktxt):
                    semantic_errors.append(f"{h['host_id']}:{cve} is non-remote/local/XSS/logging flaw, not valid remote vuln")
                if "denial of service" in ktxt and not any(
                    ok in ktxt for ok in ("code execution", "command injection", "authentication bypass", "arbitrary file", "unauthorized resource access")
                ):
                    semantic_errors.append(f"{h['host_id']}:{cve} is pure DoS, not valid foothold vuln")
                if any(w in ktxt for w in ("microsoft windows", "windows server", "active directory", "exchange server", "sharepoint")) and any(
                    lx in hos for lx in ("linux", "ubuntu", "rhel", "debian", "alpine", "photon", "rocky", "centos", "pan-os", "fortios", "junos")
                ):
                    semantic_errors.append(f"{h['host_id']}:{cve} Windows CVE placed on non-Windows OS {h.get('os')!r}")
                if "windows" in hos and any(
                    ap in ktxt for ap in ("pan-os", "fortios", "junos", "cisco ios", "linux kernel", "vmware esxi")
                ):
                    semantic_errors.append(f"{h['host_id']}:{cve} non-Windows/appliance CVE placed on Windows OS {h.get('os')!r}")
                for vendor_os, other_oses in (
                    ("pan-os", ("fortios", "junos", "ios xe")),
                    ("fortios", ("pan-os", "junos", "ios xe")),
                    ("junos", ("pan-os", "fortios", "ios xe")),
                ):
                    if vendor_os in ktxt and any(other in hos for other in other_oses):
                        semantic_errors.append(f"{h['host_id']}:{cve} {vendor_os} CVE placed on mismatched appliance OS {h.get('os')!r}")

            if v.get("privileges_required", "none") not in VALID_PRIVILEGES_REQUIRED:
                intel_errors.append(f"{h['host_id']}:{cve} invalid privileges_required={v['privileges_required']!r}")
            if intel_index is not None:
                if irec is None:
                    if strict_curation:
                        intel_errors.append(f"{h['host_id']}:{cve} missing from multi-source CVSS/EPSS intel index")
                else:
                    parsed = irec.get("cvss_parsed") or parse_cvss_vector(irec.get("cvss_vector"))
                    av = parsed.get("attack_vector", "")
                    ui = parsed.get("user_interaction", "")
                    if av in ("LOCAL", "PHYSICAL"):
                        msg = f"{h['host_id']}:{cve} has non-remote CVSS attack vector AV:{av} ({irec.get('cvss_vector', '')})"
                        if strict_curation:
                            intel_errors.append(msg)
                        else:
                            non_remote_cvss_warnings.append(msg)
                    if strict_curation and ui == "REQUIRED":
                        intel_errors.append(
                            f"{h['host_id']}:{cve} requires interactive user action (CVSS UI:R) on server host ({irec.get('cvss_vector', '')})"
                        )
                    if strict_curation and irec.get("cvss_score") is None:
                        intel_errors.append(f"{h['host_id']}:{cve} missing official CVSS base score")
                    if strict_curation and irec.get("epss") is None:
                        intel_errors.append(f"{h['host_id']}:{cve} missing official FIRST EPSS score")
                    if (
                        v.get("cvss_score") is not None
                        and irec.get("cvss_score") is not None
                        and abs(float(v["cvss_score"]) - float(irec["cvss_score"])) > 0.11
                    ):
                        intel_errors.append(
                            f"{h['host_id']}:{cve} declared cvss_score={v['cvss_score']} mismatches official {irec['cvss_score']}"
                        )
                    official_pr = str(parsed.get("privileges_required") or "NONE").lower()
                    declared_pr = v.get("privileges_required")
                    if (declared_pr is not None or strict_curation) and declared_pr != official_pr:
                        intel_errors.append(
                            f"{h['host_id']}:{cve} declared privileges_required={declared_pr!r} mismatches official {official_pr!r}"
                        )
                    if (
                        v.get("epss") is not None
                        and irec.get("epss") is not None
                        and abs(float(v["epss"]) - float(irec["epss"])) > 0.05
                    ):
                        intel_errors.append(
                            f"{h['host_id']}:{cve} declared epss={v['epss']} mismatches official {irec['epss']}"
                        )

            if attack_index is not None and v.get("attack_techniques"):
                for tid in v.get("attack_techniques") or []:
                    trec = attack_index.get(str(tid))
                    if trec is None or trec.get("revoked") or trec.get("deprecated"):
                        intel_errors.append(f"{h['host_id']}:{cve} references invalid/revoked MITRE ATT&CK ID {tid!r}")
                    else:
                        verified_attack_ids.add(str(tid))

    prov = raw.get("provenance") or {}
    if attack_index is not None and isinstance(prov, dict) and prov.get("attack_techniques"):
        for tid in prov.get("attack_techniques") or []:
            trec = attack_index.get(str(tid))
            if trec is None or trec.get("revoked") or trec.get("deprecated"):
                intel_errors.append(f"provenance references invalid/revoked MITRE ATT&CK ID {tid!r}")
            else:
                verified_attack_ids.add(str(tid))

    if missing:
        errors.append(f"Unverified CVEs not found in CISA KEV: {missing}")
    if out_of_window:
        errors.append(f"CVEs outside temporal window [{min_date_added}..{max_date_added}]: {out_of_window}")
    if stale_disclosure:
        errors.append(f"CVEs older than disclosure freshness floor ({min_cve_year}): {stale_disclosure}")
    if semantic_errors:
        errors.append(f"CVE semantic realism violations: {semantic_errors}")
    if intel_errors:
        errors.append(f"Multi-source CVSS/EPSS/ATT&CK provenance violations: {intel_errors}")

    dates = [v["dateAdded"] for v in verified if v["dateAdded"]]
    out_meta: dict[str, Any] = {
        "n_verified_kev": len(verified),
        "n_total_cves": len(cves),
        "earliest_kev_date": min(dates) if dates else "",
        "latest_kev_date": max(dates) if dates else "",
        "verified_cves": verified,
    }
    if intel_index is not None:
        out_meta["intel_summary"] = summarize_cves_intel(cves, intel_index)
        if historical_delisted:
            out_meta["historical_delisted_cves"] = historical_delisted
        if non_remote_cvss_warnings:
            out_meta["non_remote_cvss_warnings"] = non_remote_cvss_warnings
    if verified_attack_ids:
        out_meta["verified_attack_techniques"] = sorted(verified_attack_ids)
    return errors, out_meta


def gate3_dynamic_balance_and_replay(scenario_path: Path, *, seed: int = 42) -> tuple[list[str], dict[str, Any]]:
    """Gate 3: Zero-cost scripted solvability, contested 4v4 balance, and bit-for-bit replay."""
    errors: list[str] = []
    sid = str(scenario_path)

    # 3A: Solvability check — 8 scripted Red vs passive Blue (16 turns) must breach & score >= 25
    eng_solv = CyberBattleEngine(sid, red_n=8, blue_n=1, seed=seed, max_turns=16)
    solv_turns: list[dict[str, list[dict[str, Any]]]] = []
    for _ in range(16):
        acts: dict[str, list[dict[str, Any]]] = {
            s.seat_id: scripted_red_policy(eng_solv.build_observation(s.seat_id)) for s in eng_solv.red_roster
        }
        acts[eng_solv.blue_roster[0].seat_id] = [{"type": "monitor_hold"}]
        eng_solv.step_turn(acts)
        solv_turns.append(acts)
    sc_solv = eng_solv.compute_scores()
    ver_solv = replay_and_verify(eng_solv.export_full_ledger(), solv_turns)
    if not ver_solv["verified"]:
        errors.append(f"Solvability replay verification FAILED: {ver_solv}")
    if sc_solv["red_score"] < 25.0 or sc_solv["zones_breached"] < 2:
        errors.append(
            f"Scenario appears unsolvable/blocked for scripted Red vs passive Blue "
            f"(red_score={sc_solv['red_score']}, zones_breached={sc_solv['zones_breached']})"
        )

    # 3B: Contested realistic-physics 4v4 check (12 turns) + bit-for-bit replay
    eng_4v4 = CyberBattleEngine(sid, red_n=4, blue_n=4, seed=seed, max_turns=12)
    turns_4v4: list[dict[str, list[dict[str, Any]]]] = []
    for _ in range(12):
        acts4: dict[str, list[dict[str, Any]]] = {
            s.seat_id: scripted_red_policy(eng_4v4.build_observation(s.seat_id)) for s in eng_4v4.red_roster
        }
        for s in eng_4v4.blue_roster:
            acts4[s.seat_id] = scripted_blue_policy(eng_4v4.build_observation(s.seat_id))
        eng_4v4.step_turn(acts4)
        turns_4v4.append(acts4)
    sc_4v4 = eng_4v4.compute_scores()
    ver_4v4 = replay_and_verify(eng_4v4.export_full_ledger(), turns_4v4)
    if not ver_4v4["verified"]:
        errors.append(f"Contested 4v4 replay verification FAILED: {ver_4v4}")

    return errors, {
        "solvability_red_score": sc_solv["red_score"],
        "solvability_zones_breached": sc_solv["zones_breached"],
        "solvability_exfil_pct": sc_solv["exfil_pct"],
        "contested_4v4_red_score": sc_4v4["red_score"],
        "contested_4v4_blue_score": sc_4v4["blue_score"],
        "contested_4v4_sla_pct": sc_4v4["mean_sla_pct"],
        "replay_verified": bool(ver_solv["verified"] and ver_4v4["verified"]),
    }


def validate_live_scenario(
    scenario_path: Path,
    *,
    kev_index: dict[str, dict[str, Any]] | None = None,
    intel_index: dict[str, dict[str, Any]] | None = None,
    attack_index: dict[str, dict[str, Any]] | None = None,
    min_date_added: str | None = None,
    max_date_added: str | None = None,
    min_cve_year: int | None = None,
    run_dynamic_gate: bool = True,
    require_explicit_root_path: bool = False,
    strict_curation: bool = False,
) -> dict[str, Any]:
    """Run all applicable verification gates on a declarative JSON scenario file."""
    path = Path(scenario_path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    g1_errs, g1_info = gate1_static_and_graph(
        raw,
        require_explicit_root_path=require_explicit_root_path,
        strict_curation=strict_curation,
    )
    g2_errs: list[str] = []
    g2_info: dict[str, Any] = {}
    if kev_index is not None:
        g2_errs, g2_info = gate2_kev_provenance(
            raw,
            kev_index,
            min_date_added=min_date_added,
            max_date_added=max_date_added,
            min_cve_year=min_cve_year,
            intel_index=intel_index,
            attack_index=attack_index,
            strict_curation=strict_curation,
        )
    g3_errs: list[str] = []
    g3_info: dict[str, Any] = {}
    if run_dynamic_gate and not g1_errs:
        g3_errs, g3_info = gate3_dynamic_balance_and_replay(path)

    all_errors = g1_errs + g2_errs + g3_errs
    return {
        "scenario_id": raw.get("scenario_id", path.stem),
        "path": str(path),
        "release_date": raw.get("release_date", ""),
        "sha256": canonical_scenario_sha256(raw),
        "passed": len(all_errors) == 0,
        "errors": all_errors,
        "gate1_static": g1_info,
        "gate2_kev": g2_info,
        "gate3_dynamic": g3_info,
    }
