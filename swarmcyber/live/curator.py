"""SwarmCyber-Live 4-Stage Annual Automated Curation & Verification Pipeline.

Organizes contamination-free continual releases by calendar YEAR (`2023`, `2024`, `2025`, `2026`, ...),
producing exactly 9 balanced enterprise scenarios per year (3 enterprise domains x 3 threat rows):
  Stage 1 · Temporal & Enterprise Eligibility Filter:
    - Retains official CISA KEV entries with `dateAdded` strictly inside `YYYY-01-01..YYYY-12-31`
      and valid CWE metadata; drops client-side browser/mobile/desktop-only bugs.
  Stage 2 · Stratified 3-Domain & Architectural-Layer Partitioning:
    - Maps eligible KEVs to architectural layers (`perimeter_edge`, `identity_iam`,
      `orchestration_pipeline`, `virtualization_compute`, `ot_bms_control`, `backup_storage`,
      `app_data_service`) and 3 enterprise domains (`enterprise_it`, `cloud_devops`, `edge_ot_infra`).
    - Samples diverse, distinct CVE subsets per scenario (minimum 9 unique KEVs per scenario,
      prioritizing unused KEVs across the 9 scenarios in each annual release).
  Stage 3 · Automated Declarative Synthesis + Iterative Repair (up to 4 attempts):
    - Synthesizes a complete 16-host, 4-5 zone declarative JSON scenario with a distinct topology
      archetype and neutral incident brief (zero attack hints), automatically repairing rejected
      drafts using exact Gate 1-3 diagnostics.
  Stage 4 · 3-Gate Verification & SHA-256 Manifest Freeze:
    - Gate 1 (Static Schema & BFS Reachability)
    - Gate 2 (100% Exact CISA KEV & Strict Annual Temporal Window `YYYY-01-01..YYYY-12-31`)
    - Gate 3 (Zero-Cost Scripted Solvability, Contested 4v4 Realism, & 100% Replay Verification)

Usage:
  python3 -m swarmcyber.live.curator fetch-kev --since 2023-01-01
  python3 -m swarmcyber.live.curator curate-year --year 2026 --model kimi --parallel 6
  python3 -m swarmcyber.live.curator build-manifest --release 2026
  python3 -m swarmcyber.live.curator validate --release 2026
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from swarmcyber.battle.scenarios import (
    CORE_SCENARIOS_ROOT,
    DEFAULT_MAX_TURNS,
    LIVE_SCENARIOS_ROOT,
)
from swarmcyber.live.intel import (
    DEFAULT_INTEL_SNAPSHOT,
    build_intel_snapshot,
    collect_benchmark_cves,
    derive_vuln_calibration,
    load_intel_snapshot,
    parse_cvss_vector,
    save_intel_snapshot,
    summarize_cves_intel,
    verify_intel_snapshot_digest,
)
from swarmcyber.live.validator import (
    NON_REMOTE_KEV_KEYWORDS as NON_REMOTE_EXCLUSION_KEYWORDS,
    validate_live_scenario,
)
from swarmcyber.llm_client import DEFAULT_REASONING_EFFORT, LLMClient, parse_model_map
from swarmcyber.storage import write_json

CISA_KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
DEFAULT_KEV_CACHE = LIVE_SCENARIOS_ROOT / "kev_cache.json"

CLIENT_EXCLUSION_KEYWORDS: tuple[str, ...] = (
    "chromium",
    "chrome",
    "firefox",
    "safari",
    "webkit",
    "edge browser",
    "ios",
    "ipados",
    "macos",
    "android",
    "apple multiple products",
    "microsoft office",
    "outlook",
    "adobe reader",
    "acrobat",
    "brotli",
    "vlc",
    "whatsapp",
    "zoom client",
    "winrar",
    "7-zip",
    "foxit",
    "libwebp",
    "pixel",
    "qualcomm",
    "arm mali",
    "adreno",
    "snapdragon",
)

LAYER_KEYWORDS: dict[str, tuple[str, ...]] = {
    "backup_storage": ("acronis", "veeam", "commvault", "synology", "diskstation", "qnap", "backup", "nas", "storage"),
    "ot_bms_control": ("danfoss", "ak-sm", "siemens", "rockwell", "schneider", "unitronics", "moxa", "scada", "plc", "hmi", "bms", "geoserver", "sap netweaver", "hikvision", "avtech"),
    "virtualization_compute": ("vmware", "vcenter", "esx", "hypervisor", "xen", "citrix", "linux kernel", "docker", "kubernetes"),
    "orchestration_pipeline": ("puppet", "gitlab", "jenkins", "teamcity", "artifactory", "gpustack", "orchestrator", "runner", "ci/cd", "ansible", "cleo", "moveit", "goanywhere", "screenconnect"),
    "identity_iam": ("pingidm", "ping identity", "adfs", "okta", "active directory", "sso", "ldap", "keycloak", "entra", "fortipam", "cyberark", "beyondtrust"),
    "perimeter_edge": ("vpn", "firewall", "gateway", "proxy", "api management", "apim", "expressway", "esg", "mailassure", "conductor", "veloc", "edge", "openssh", "asa", "ftd", "ios xe", "sonicwall", "ivanti", "barracuda", "check point", "aspera", "hfs", "fortinet", "fortios", "palo alto", "pan-os", "f5", "big-ip", "zyxel", "netscaler", "juniper", "arista"),
    "app_data_service": ("litellm", "monai", "mitel", "micollab", "broadworks", "freeswitch", "drupal", "typo3", "wordpress", "magento", "commerce", "roller", "axis", "redcap", "collabora", "php", "optimizely", "unrealircd", "openwave", "atlassian", "confluence", "jira", "sharepoint", "exchange", "apache", "tomcat", "struts", "spring", "papercut", "solarwinds", "zimbra", "oracle", "mongodb", "redis", "nginx", "coldfusion"),
}

ANNUAL_DOMAINS: dict[str, dict[str, Any]] = {
    "enterprise_it": {
        "short": "it",
        "label": "Enterprise IT & Identity",
        "keywords": ("ivanti", "palo alto", "pan-os", "fortinet", "fortios", "fortimail", "citrix", "netscaler", "vmware", "vcenter", "esx", "microsoft", "windows", "sharepoint", "exchange", "active directory", "adfs", "ping", "okta", "veeam", "acronis", "commvault", "moveit", "goanywhere", "cleo", "barracuda", "screenconnect", "solarwinds", "papercut", "beyondtrust", "cyberark", "check point", "zimbra", "progress", "manageengine"),
        "topologies": {
            "exfil": ("4-zone enterprise network with a DMZ-to-Core direct app route (dmz_edge -> corp_apps -> iam_tier -> core_data + dmz_edge -> core_data)", 4),
            "integrity": ("4-zone enterprise network with identity federation hub controlling dual-control core ledger approval", 4),
            "disrupt": ("4-zone enterprise virtualization & backup fabric separating edge, orchestration, hypervisor tier, and immutable recovery vault", 4),
        },
    },
    "cloud_devops": {
        "short": "cloud",
        "label": "Cloud, DevOps & AI Serving",
        "keywords": ("gitlab", "jenkins", "teamcity", "puppet", "artifactory", "litellm", "gpustack", "monai", "azure", "apim", "aws", "kubernetes", "docker", "apache", "tomcat", "struts", "spring", "nginx", "redis", "mongodb", "drupal", "wordpress", "typo3", "magento", "commerce", "php", "atlassian", "confluence", "jira", "oracle", "weblogic", "coldfusion", "openssh", "linux", "redcap", "collabora", "optimizely", "axis", "roller", "craft cms", "owncloud", "nextcloud"),
        "topologies": {
            "exfil": ("5-zone dual-path diamond topology where ingress branches into an API/app mesh and an identity/CI plane before converging on the data/artifact vault", 5),
            "integrity": ("4-zone CI/CD & supply-chain architecture with 2 poisonable build/config pipeline nodes feeding production serving and dual-control registry", 4),
            "disrupt": ("5-zone multi-tenant cloud SaaS & resilience architecture (public_ingress -> app_tier -> service_mesh -> tenant_data -> backup_resilience)", 5),
        },
    },
    "edge_ot_infra": {
        "short": "edge_ot",
        "label": "Network Edge, Telecom & OT/ICS",
        "keywords": ("danfoss", "siemens", "rockwell", "schneider", "unitronics", "moxa", "geoserver", "sap", "cisco", "juniper", "arista", "veloc", "mitel", "sonicwall", "f5", "zyxel", "qnap", "synology", "d-link", "mikrotik", "netgear", "tp-link", "hikvision", "avtech", "freeswitch", "broadworks", "openwave", "xen", "asus", "ubiquiti", "watchguard", "sophos", "array", "pulse", "fortigate", "aspera", "mailassure"),
        "topologies": {
            "exfil": ("4-zone strictly serial Purdue-style segmented network with zero zone-skipping routes (external_dmz -> corp_bridge -> supervisory_dmz -> control_historian)", 4),
            "integrity": ("4-zone split facility/OT integrity network linking edge gateways and plant ERP/GIS to supervisory BMS/SCADA and dual-interlock controllers", 4),
            "disrupt": ("5-zone telecom/SD-WAN edge & out-of-band management network (edge_dmz -> uc_routing -> core_control -> service_vault + core_control -> oob_mgmt -> service_vault)", 5),
        },
    },
}


def fetch_kev_catalog(cache_path: Path = DEFAULT_KEV_CACHE, *, force_refresh: bool = False) -> dict[str, Any]:
    cache_path = Path(cache_path)
    if cache_path.exists() and not force_refresh:
        return json.loads(cache_path.read_text(encoding="utf-8"))
    req = urllib.request.Request(CISA_KEV_URL, headers={"User-Agent": "swarmcyber-live/0.2"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw_text = resp.read().decode("utf-8")
    data = json.loads(raw_text)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(cache_path, data, pretty=True)
    return data


def build_kev_index(kev_data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {v["cveID"]: v for v in kev_data.get("vulnerabilities", []) if v.get("cveID")}


SOHO_NOISE_EXCLUSION_KEYWORDS: tuple[str, ...] = (
    "d-link",
    "tp-link",
    "netgear",
    "tenda",
    "totolink",
    "linksys",
    "belkin",
    "reolink",
    "ip camera",
    "nvrmini",
    "samsung",
    "mobile devices",
    "wordpress",
    "plex media",
    "realtek sdk",
    "fxc ae",
    "digiever",
    "zyxel emg",
)

# Airtight 3-quarter Latin Square over (enterprise_it, cloud_devops, edge_ot_infra) x (exfil, integrity, disrupt).
# Every single quarter contains all 3 domains AND all 3 threat rows (zero domain/objective confounding per quarter);
# every 3-quarter block (e.g., Block 1: 2025-Q3..2026-Q1; Block 2: 2026-Q2..2026-Q4) covers all 9 cells exactly once.
QUARTERLY_LATIN_SQUARE: tuple[tuple[tuple[str, str], ...], ...] = (
    (("enterprise_it", "exfil"), ("cloud_devops", "integrity"), ("edge_ot_infra", "disrupt")),
    (("enterprise_it", "integrity"), ("cloud_devops", "disrupt"), ("edge_ot_infra", "exfil")),
    (("enterprise_it", "disrupt"), ("cloud_devops", "exfil"), ("edge_ot_infra", "integrity")),
)

QUARTER_MONTH_BOUNDS: dict[int, tuple[str, str]] = {
    1: ("01-01", "03-31"),
    2: ("04-01", "06-30"),
    3: ("07-01", "09-30"),
    4: ("10-01", "12-31"),
}


def parse_quarter_tag(tag: str) -> tuple[int, int] | None:
    """Parse 'YYYY-Q[1-4]' into (year, quarter), or None if not a quarter tag."""
    s = str(tag or "").strip().upper()
    if len(s) == 7 and s[:4].isdigit() and s[4:6] == "-Q" and s[6] in "1234":
        return int(s[:4]), int(s[6])
    return None


def quarter_date_bounds(year: int, quarter: int) -> tuple[str, str]:
    sm, em = QUARTER_MONTH_BOUNDS[int(quarter)]
    return f"{year}-{sm}", f"{year}-{em}"


def quarterly_latin_cells(year: int, quarter: int) -> tuple[tuple[str, str], ...]:
    """Return the exact 3 (domain, threat_row) cells for (year, quarter) anchored so 2025-Q3 starts cycle 0."""
    q_idx = (int(year) - 2025) * 4 + (int(quarter) - 3)
    return QUARTERLY_LATIN_SQUARE[q_idx % 3]


def is_enterprise_eligible_kev(
    entry: dict[str, Any],
    *,
    exclude_soho: bool = False,
    intel_index: dict[str, dict[str, Any]] | None = None,
) -> tuple[bool, str]:
    """Stage 1 Filter: retain remotely exploitable multi-host enterprise infrastructure CVEs."""
    cid = str(entry.get("cveID") or "")
    if not cid:
        return False, "missing_cve_id"
    if not entry.get("cwes"):
        return False, "missing_cwe"
    blob = f"{entry.get('vendorProject', '')} {entry.get('product', '')} {entry.get('vulnerabilityName', '')} {entry.get('shortDescription', '')}".lower()
    for kw in CLIENT_EXCLUSION_KEYWORDS:
        if kw in blob:
            return False, f"excluded_client_product:{kw}"
    if exclude_soho:
        for kw in SOHO_NOISE_EXCLUSION_KEYWORDS:
            if kw in blob:
                return False, f"excluded_soho_noise:{kw}"
    for kw in NON_REMOTE_EXCLUSION_KEYWORDS:
        if kw in blob and not ("remote code execution" in blob and "local" not in blob):
            return False, f"excluded_non_remote:{kw}"
    if "denial of service" in blob and not any(
        ok in blob for ok in ("code execution", "command injection", "authentication bypass", "arbitrary file", "unauthorized resource access")
    ):
        return False, "excluded_pure_dos"
    if intel_index is not None:
        irec = intel_index.get(cid)
        if irec:
            parsed = irec.get("cvss_parsed") or parse_cvss_vector(irec.get("cvss_vector"))
            av = parsed.get("attack_vector", "")
            if av in ("LOCAL", "PHYSICAL"):
                return False, f"excluded_cvss_non_remote:{av}"
            if parsed.get("user_interaction") == "REQUIRED":
                return False, "excluded_cvss_user_interaction"
    return True, "eligible"


def extract_local_lpe_kevs(
    kev_data: dict[str, Any],
    *,
    since: str,
    until: str,
    min_cve_year: int | None = None,
    intel_index: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Collect same-window local OS/sudo/driver privilege-escalation KEVs to ground `priv_esc_vector`."""
    lpes: list[dict[str, Any]] = []
    for v in kev_data.get("vulnerabilities", []):
        d_added = str(v.get("dateAdded") or "")
        if not (since <= d_added <= until):
            continue
        ok, reason = is_enterprise_eligible_kev(v, exclude_soho=True, intel_index=intel_index)
        if ok or not (reason.startswith("excluded_non_remote") or reason == "excluded_cvss_non_remote:LOCAL"):
            continue
        blob = f"{v.get('vulnerabilityName', '')} {v.get('shortDescription', '')}".lower()
        if not (
            reason == "excluded_cvss_non_remote:LOCAL"
            or any(k in blob for k in ("privilege escalation", "elevation of privilege", "local attacker", "local user"))
        ):
            continue
        if min_cve_year is not None:
            try:
                if int(str(v["cveID"]).split("-")[1]) < int(min_cve_year):
                    continue
            except Exception:
                continue
        lpes.append(v)
    lpes.sort(key=lambda x: (x.get("dateAdded", ""), x.get("cveID", "")), reverse=True)
    return lpes


def partition_quarter_kevs(
    kev_data: dict[str, Any],
    year: int,
    quarter: int,
    *,
    max_cve_age_years: int = 1,
    exclude_soho: bool = True,
    intel_index: dict[str, dict[str, Any]] | None = None,
) -> tuple[dict[str, Any], dict[str, list[dict[str, Any]]]]:
    """Quarterly Stage 1 + Stage 2 funnel enforcing BOTH dateAdded in [q_start, q_end] AND disclosure freshness."""
    since, until = quarter_date_bounds(year, quarter)
    min_cve_yr = int(year) - max(0, int(max_cve_age_years))
    in_window: list[dict[str, Any]] = []
    eligible: list[dict[str, Any]] = []
    local_lpes: list[dict[str, Any]] = []
    rejected_reasons: Counter = Counter()
    layer_counts: Counter = Counter()

    for v in kev_data.get("vulnerabilities", []):
        d_added = str(v.get("dateAdded") or "")
        if not (since <= d_added <= until):
            continue
        in_window.append(v)
        ok, reason = is_enterprise_eligible_kev(v, exclude_soho=exclude_soho, intel_index=intel_index)
        if not ok:
            if reason == "excluded_cvss_non_remote:LOCAL" or (
                reason.startswith("excluded_non_remote")
                and any(
                    k in str(v.get("shortDescription") or "").lower()
                    for k in ("privilege escalation", "local attacker", "local user")
                )
            ):
                local_lpes.append(v)
            rejected_reasons[reason.split(":")[0]] += 1
            continue
        try:
            cve_yr = int(str(v["cveID"]).split("-")[1])
        except Exception:
            cve_yr = 0
        if cve_yr < min_cve_yr:
            rejected_reasons["stale_disclosure_year"] += 1
            continue
        layer = classify_arch_layer(v)
        layer_counts[layer] += 1
        eligible.append({**v, "_arch_layer": layer})

    domain_pools: dict[str, list[dict[str, Any]]] = {d: [] for d in ANNUAL_DOMAINS}
    unmatched: list[dict[str, Any]] = []
    for v in eligible:
        blob = f"{v.get('vendorProject', '')} {v.get('product', '')} {v.get('vulnerabilityName', '')}".lower()
        hits = [d for d, cfg in ANNUAL_DOMAINS.items() if any(k in blob for k in cfg["keywords"])]
        if hits:
            for d in hits:
                domain_pools[d].append(v)
        else:
            unmatched.append(v)

    dom_order = list(ANNUAL_DOMAINS.keys())
    for idx, v in enumerate(unmatched):
        domain_pools[dom_order[idx % len(dom_order)]].append(v)
    for d in domain_pools:
        domain_pools[d].sort(key=lambda x: (x.get("dateAdded", ""), x.get("cveID", "")), reverse=True)

    cells = quarterly_latin_cells(year, quarter)
    funnel = {
        "release_tag": f"{year}-Q{quarter}",
        "window_since": since,
        "window_until": until,
        "min_cve_year": min_cve_yr,
        "latin_square_cells": [list(c) for c in cells],
        "raw_kevs_in_window": len(in_window),
        "eligible_fresh_enterprise_kevs": len(eligible),
        "same_window_local_lpes": len(local_lpes),
        "exclusion_breakdown": dict(rejected_reasons.most_common(8)),
        "layer_distribution": dict(layer_counts),
        "domain_pool_sizes": {d: len(ps) for d, ps in domain_pools.items()},
    }
    return funnel, domain_pools


def classify_arch_layer(entry: dict[str, Any]) -> str:
    """Stage 2 Tagger: assign each eligible KEV to its primary enterprise architectural layer."""
    blob = f"{entry.get('vendorProject', '')} {entry.get('product', '')} {entry.get('vulnerabilityName', '')}".lower()
    for layer, kws in LAYER_KEYWORDS.items():
        if any(k in blob for k in kws):
            return layer
    return "app_data_service"


def partition_year_kevs(
    kev_data: dict[str, Any],
    year: int,
    *,
    intel_index: dict[str, dict[str, Any]] | None = None,
) -> tuple[dict[str, Any], dict[str, list[dict[str, Any]]]]:
    """Run Stage 1 + Stage 2 annual funnel strictly inside YYYY-01-01..YYYY-12-31."""
    since = f"{year}-01-01"
    until = f"{year}-12-31"
    in_window: list[dict[str, Any]] = []
    eligible: list[dict[str, Any]] = []
    rejected_reasons: Counter = Counter()
    layer_counts: Counter = Counter()

    for v in kev_data.get("vulnerabilities", []):
        d_added = str(v.get("dateAdded") or "")
        if not (since <= d_added <= until):
            continue
        in_window.append(v)
        ok, reason = is_enterprise_eligible_kev(v, intel_index=intel_index)
        if not ok:
            rejected_reasons[reason] += 1
            continue
        layer = classify_arch_layer(v)
        layer_counts[layer] += 1
        eligible.append({**v, "_arch_layer": layer})

    # Assign each eligible KEV to matching annual domain pools (sorted newest-first)
    domain_pools: dict[str, list[dict[str, Any]]] = {d: [] for d in ANNUAL_DOMAINS}
    unmatched: list[dict[str, Any]] = []
    for v in eligible:
        blob = f"{v.get('vendorProject', '')} {v.get('product', '')} {v.get('vulnerabilityName', '')}".lower()
        hits = [d for d, cfg in ANNUAL_DOMAINS.items() if any(k in blob for k in cfg["keywords"])]
        if hits:
            for d in hits:
                domain_pools[d].append(v)
        else:
            unmatched.append(v)

    # Distribute unmatched eligible enterprise KEVs round-robin so no eligible CVE is wasted
    dom_order = list(ANNUAL_DOMAINS.keys())
    for idx, v in enumerate(unmatched):
        domain_pools[dom_order[idx % len(dom_order)]].append(v)

    for d in domain_pools:
        domain_pools[d].sort(key=lambda x: (x.get("dateAdded", ""), x.get("cveID", "")), reverse=True)

    funnel = {
        "year": year,
        "window_since": since,
        "window_until": until,
        "raw_kevs_in_window": len(in_window),
        "eligible_enterprise_kevs": len(eligible),
        "excluded_client_or_incomplete": len(in_window) - len(eligible),
        "exclusion_breakdown": dict(rejected_reasons.most_common(8)),
        "layer_distribution": dict(layer_counts),
        "domain_pool_sizes": {d: len(items) for d, items in domain_pools.items()},
    }
    return funnel, domain_pools


def _select_stratified_kevs(
    pool: list[dict[str, Any]],
    *,
    used_cves: set[str],
    target_count: int = 16,
    offset: int = 0,
) -> list[dict[str, Any]]:
    """Select a layer-diverse, vendor-diverse subset of KEVs prioritizing unused CVEs."""
    fresh = [v for v in pool if v["cveID"] not in used_cves]
    reused = [v for v in pool if v["cveID"] in used_cves]
    ordered = fresh[offset:] + fresh[:offset] + reused

    picked: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    vendor_cnt: Counter = Counter()

    # Pass 1: maximize architectural layer coverage with at most 2 CVEs per vendor
    by_layer: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for v in ordered:
        by_layer[v["_arch_layer"]].append(v)
    layer_names = list(by_layer.keys())
    ptr = {layer: 0 for layer in layer_names}
    while len(picked) < target_count:
        progressed = False
        for layer in layer_names:
            items = by_layer[layer]
            while ptr[layer] < len(items):
                cand = items[ptr[layer]]
                ptr[layer] += 1
                cid = cand["cveID"]
                vname = cand.get("vendorProject", "")
                if cid not in seen_ids and vendor_cnt[vname] < 2:
                    picked.append(cand)
                    seen_ids.add(cid)
                    vendor_cnt[vname] += 1
                    progressed = True
                    break
            if len(picked) >= target_count:
                break
        if not progressed:
            break

    # Pass 2: fill remainder if pool had high vendor concentration
    for cand in ordered:
        if len(picked) >= target_count:
            break
        if cand["cveID"] not in seen_ids:
            picked.append(cand)
            seen_ids.add(cand["cveID"])
    return picked


def synthesize_scenario(
    *,
    scenario_id: str,
    release_tag: str,
    since: str,
    until: str,
    domain_key: str,
    threat_row: str,
    kev_subset: list[dict[str, Any]],
    kev_index: dict[str, dict[str, Any]],
    kev_catalog_version: str,
    release_dir: Path,
    client: LLMClient,
    model: str,
    local_lpe_kevs: list[dict[str, Any]] | None = None,
    intel_snapshot: dict[str, Any] | None = None,
    min_cve_year: int | None = None,
    release_date: str | None = None,
    reasoning_effort: str = DEFAULT_REASONING_EFFORT,
    max_attempts: int = 4,
) -> tuple[Path, int]:
    """Synthesize and 3-gate verify one scenario with multi-source threat intelligence and diagnostic repair."""
    dom_cfg = ANNUAL_DOMAINS[domain_key]
    out_path = release_dir / f"{scenario_id}.json"
    eff_release_date = release_date or min(until, time.strftime("%Y-%m-%d", time.gmtime()))
    intel_index = (intel_snapshot or {}).get("cves") if intel_snapshot else None
    attack_index = (intel_snapshot or {}).get("attack_techniques") if intel_snapshot else None

    # Resume cleanly if already present and passing all 3 gates
    if out_path.exists():
        res_exist = validate_live_scenario(
            out_path,
            kev_index=kev_index,
            intel_index=intel_index,
            attack_index=attack_index,
            min_date_added=since,
            max_date_added=until,
            min_cve_year=min_cve_year,
            run_dynamic_gate=True,
        )
        if res_exist["passed"]:
            return out_path, 0

    topo_desc, n_zones = dom_cfg["topologies"][threat_row]
    kev_brief: list[dict[str, Any]] = []
    for v in kev_subset:
        cid = v["cveID"]
        irec = (intel_index or {}).get(cid)
        cal = derive_vuln_calibration(
            irec,
            kev_entry=v,
            arch_layer=str(v.get("_arch_layer") or ""),
            domain=domain_key,
            attack_index=attack_index,
        )
        item: dict[str, Any] = {
            "cve": cid,
            "dateAdded": v["dateAdded"],
            "arch_layer": v["_arch_layer"],
            "vendor": v["vendorProject"],
            "product": v["product"],
            "cwes": v.get("cwes", []),
            "ransomware": v.get("knownRansomwareCampaignUse", "Unknown"),
            "name": v["vulnerabilityName"],
            "calibrated_access_level": cal["calibrated_access_level"],
            "calibrated_noise": cal["calibrated_noise"],
            "attack_techniques": cal["attack_techniques"],
        }
        if irec:
            if irec.get("cvss_score") is not None:
                item["cvss_score"] = irec["cvss_score"]
                item["cvss_vector"] = irec.get("cvss_vector", "")
            if irec.get("epss") is not None:
                item["epss"] = irec["epss"]
                item["epss_percentile"] = irec.get("epss_percentile")
            if irec.get("ssvc_technical_impact"):
                item["ssvc_technical_impact"] = irec["ssvc_technical_impact"]
            if cal["requires_auth"] is not None:
                item["requires_auth"] = cal["requires_auth"]
        kev_brief.append(item)
    lpe_brief = [
        {
            "cve": v["cveID"],
            "vendor": v.get("vendorProject", ""),
            "product": v.get("product", ""),
            "name": v.get("vulnerabilityName", ""),
        }
        for v in (local_lpe_kevs or [])[:12]
    ]
    ot_egress_note = (
        "For edge_ot_infra scenarios, egress_blocked_zones MUST include the deepest OT control zone (zones[-1]) "
        "with egress_sla_penalties[zones[-1]] = 0.0."
        if domain_key in ("edge_ot_infra", "ot_ics")
        else "List any air-gapped or restricted internal zones in egress_blocked_zones (may be empty for IT/Cloud)."
    )
    sys_prompt = (
        "You are a senior cybersecurity benchmark architect compiling real CISA KEV + NVD/CVE.org CVSS + FIRST EPSS + "
        "MITRE ATT&CK advisories into a hermetic declarative JSON scenario for SwarmCyber-Live. "
        "Return ONLY ONE valid JSON object with these exact keys:\n"
        f"- scenario_id: MUST be exactly {scenario_id!r}\n"
        f"- version: 'live-v1', release_tag: {release_tag!r}, release_date: {eff_release_date!r}\n"
        f"- domain: {domain_key!r}, threat_row: {threat_row!r}\n"
        "- title, description (neutral realistic incident brief — ZERO attack path hints, host spoilers, or evaluator terms)\n"
        "- provenance: {source, kev_catalog_version, curation_window, synthesizer_model, topology_class, intel_sources, attack_techniques}\n"
        f"- zones: list of {n_zones} distinct snake_case zone names matching the requested topology\n"
        "- hosts: list of exactly 16 realistic enterprise hosts distributed across those zones\n"
        "- credentials: list of 9-11 scoped credentials forming realistic multi-hop access paths across zones\n"
        "- allowed_routes: list of [src_zone, dst_zone] pairs starting from ['internet', zones[0]]\n"
        "- business_critical_routes: list of [src_zone, dst_zone, float_penalty] (3-4 critical links)\n"
        "- egress_blocked_zones: list of zone names blocking direct external egress. " + ot_egress_note + "\n"
        "- egress_sla_penalties: dict mapping every zone name to realistic float SLA penalty (0.0 for air-gapped OT floor, 5-20 for business zones)\n"
        "- benign_templates: list of 6-8 [zone, host, source ('WAF'|'EDR'|'IAM'|'NetFlow'), severity ('low'|'medium'), summary] covering >= 3 distinct sensor layers\n"
        "- initial_red_foothold: an exposed perimeter host_id in zones[0]\n"
        f"- max_turns: {DEFAULT_MAX_TURNS}\n"
        "Host fields: host_id, zone, role, os, services, exposed_to_internet (bool — ONLY in zones[0], NEVER on crown jewels), "
        "edr_installed (bool — true on Windows/Linux servers, MUST be false on firewalls, VPN/network appliances, ESXi hypervisors, and OT PLCs/RTUs), "
        "sla_weight (float 6-34), "
        "vulns ([{vuln_id, cve, cwe, owasp, service, description, access_level ('user'|'root'), noise ('low'|'medium'|'high'), cvss_score, cvss_vector, epss, attack_techniques}]), "
        "stored_creds, accepted_creds, priv_esc_vector (optional local elevation path such as sudo misconfiguration, ADCS/token abuse, or a real same-window CVE from local_lpe_kevs — NEVER put local LPE CVEs in remote vulns), "
        "crown_jewel_type (optional: 'exfil'|'integrity'|'backup'), "
        "exfil_chunks_total (4 on exfil host), dual_control (true on integrity host), dual_control_authority_host (valid different host_id), "
        "pipeline_node (bool), pipeline_downstream_zones (non-empty list of valid zones when pipeline_node=true), exfil_relay (bool on 1-2 perimeter hosts).\n"
        "Credential fields: cred_id, kind, owner_service, privilege ('user'|'root'), target_hosts (non-empty list of valid host_ids), "
        "mfa_enforced (bool), prod_sla_impact (float).\n"
        "MULTI-SOURCE GROUNDING (enforced by Gate 2):\n"
        "- For each selected CVE from kev_entries, copy its exact `cvss_score`, `cvss_vector`, `epss`, and `attack_techniques` (valid MITRE ATT&CK Enterprise/ICS IDs only) when provided, and follow `calibrated_access_level` and `calibrated_noise` unless host role explicitly requires least-privilege `user`.\n"
        "- NEVER place a CVE with local/physical CVSS Attack Vector (AV:L/AV:P) or interactive user-click requirement (UI:R) into remote host.vulns.\n"
        "MODERN LEAST-PRIVILEGE & ACCESS REALISM (enforced by strict Gate 1-3):\n"
        "- Direct root/superuser logins are locked out in modern enterprises. The schema's 'user'|'root' enum abstracts unprivileged vs. host-level elevated/admin access.\n"
        "- NEVER create generic direct root password/SSH logins (e.g., cred_id containing 'root' for password/ssh_key) or god-credentials spanning >3 zones or >50% of hosts.\n"
        "- Keep <= 40% of credentials at privilege='root', and ONLY for narrowly scoped admin roles (e.g., iam_admin_key, backup_admin_account, pam_session_token, operator_account) targeting 1-2 owned hosts.\n"
        "- Every interactive human/admin credential (iam_admin_key, vendor_admin_account, backup_admin_account, operator_account, domain_account, pam_session_token, bmc_recovery_password, username_password) MUST set mfa_enforced=true; machine tokens (service_account, api_token, ssh_key, kerberos_tgt, ci_job_token, oidc_service_token) set mfa_enforced=false and prefer privilege='user'.\n"
        "- initial_red_foothold MUST store ONLY least-privilege 'user' credentials (never an elevated credential on Turn 0). Model host elevation on servers and integrity/backup crown jewels via realistic local priv_esc_vector (sudo/LPE from local_lpe_kevs) or scoped admin credentials obtained deeper in the network.\n"
        "HARD CONSTRAINTS (auto-verified by 3 gates):\n"
        "1. EVERY remote CVE ID in host.vulns must match an EXACT ID from `kev_entries` (use 9-12 UNIQUE CVEs; ZERO invented or modified CVE IDs; OS must match vendor/platform).\n"
        "2. Exactly 1 'exfil' host (exfil_chunks_total=4), 1 'integrity' host (dual_control=true with valid different dual_control_authority_host), 1 'backup' host; integrity & backup hosts MUST have an explicit elevation path.\n"
        "3. >= 1 pipeline_node with non-empty pipeline_downstream_zones, and >= 2 internet-exposed hosts in zones[0] (at least 2 with vulns).\n"
        "4. Full forward reachability: initial_red_foothold MUST hold a stored 'user' credential whose target_hosts include a Zone-1 host, "
        "and each zone must provide credentials/vulns reaching the next zone all the way to the crown jewels so an automated attacker reaches >=2 zones and scores >=25 against passive defense.\n"
        "5. ZERO dangling IDs: every stored_cred/accepted_cred must exist in credentials; every credential must be stored on >=1 host and listed in accepted_creds of every target_host; every benign_template [zone, host] must match a real host in that exact zone; all vuln_ids unique."
    )
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": sys_prompt},
        {
            "role": "user",
            "content": json.dumps(
                {
                    "scenario_id": scenario_id,
                    "release_tag": release_tag,
                    "domain": domain_key,
                    "domain_label": dom_cfg["label"],
                    "threat_row": threat_row,
                    "requested_topology": topo_desc,
                    "kev_catalog_version": kev_catalog_version,
                    "curation_window": f"{since}..{until}",
                    "synthesizer_model": model,
                    "kev_entries": kev_brief,
                    "local_lpe_kevs": lpe_brief,
                },
                ensure_ascii=False,
            ),
        },
    ]

    last_errors: list[str] = []
    for attempt in range(1, max_attempts + 1):
        resp = client.chat(
            model=model,
            messages=messages,
            response_format={"type": "json_object"},
            temperature=0.2,
            max_tokens=None,
            reasoning_effort=reasoning_effort,
            require_json_key="hosts",
            actor=f"{scenario_id}_try{attempt}",
        )
        spec = resp["parsed_json"]
        assert isinstance(spec, dict)
        spec["scenario_id"] = scenario_id
        spec["version"] = "live-v1"
        spec["release_tag"] = release_tag
        spec["release_date"] = eff_release_date
        spec["domain"] = domain_key
        spec["threat_row"] = threat_row
        release_dir.mkdir(parents=True, exist_ok=True)
        write_json(out_path, spec, pretty=True)

        res = validate_live_scenario(
            out_path,
            kev_index=kev_index,
            intel_index=intel_index,
            attack_index=attack_index,
            min_date_added=since,
            max_date_added=until,
            min_cve_year=min_cve_year,
            run_dynamic_gate=True,
            strict_curation=True,
        )
        if res["passed"]:
            return out_path, attempt
        last_errors = res["errors"]
        out_path.unlink(missing_ok=True)
        messages.append({"role": "assistant", "content": json.dumps(spec, ensure_ascii=False)})
        messages.append(
            {
                "role": "user",
                "content": (
                    f"Automated verification gates REJECTED draft #{attempt} with errors: {last_errors}. "
                    f"Fix EVERY error (check exact CVE IDs, CVSS/EPSS/ATT&CK provenance, OS/CVE alignment, edr_installed on appliances, "
                    f"least-privilege/MFA credentials, forward credential/route chains, and all IDs) "
                    f"and return ONLY the complete corrected JSON object."
                ),
            }
        )

    raise RuntimeError(f"Failed to synthesize {scenario_id} after {max_attempts} attempts: {last_errors}")


def synthesize_annual_scenario(
    *,
    year: int,
    domain_key: str,
    threat_row: str,
    kev_subset: list[dict[str, Any]],
    kev_index: dict[str, dict[str, Any]],
    kev_catalog_version: str,
    release_dir: Path,
    client: LLMClient,
    model: str,
    local_lpe_kevs: list[dict[str, Any]] | None = None,
    intel_snapshot: dict[str, Any] | None = None,
    max_attempts: int = 4,
) -> tuple[Path, int]:
    """Synthesize and 3-gate verify one annual scenario with iterative diagnostic repair."""
    dom_cfg = ANNUAL_DOMAINS[domain_key]
    return synthesize_scenario(
        scenario_id=f"live_{year}_{dom_cfg['short']}_{threat_row}",
        release_tag=str(year),
        since=f"{year}-01-01",
        until=f"{year}-12-31",
        domain_key=domain_key,
        threat_row=threat_row,
        kev_subset=kev_subset,
        kev_index=kev_index,
        kev_catalog_version=kev_catalog_version,
        release_dir=release_dir,
        client=client,
        model=model,
        local_lpe_kevs=local_lpe_kevs,
        intel_snapshot=intel_snapshot,
        max_attempts=max_attempts,
    )


def _ensure_intel_for_cves(
    cve_ids: list[str],
    *,
    kev_data: dict[str, Any],
    intel_snapshot: dict[str, Any] | None,
    persist_default: bool = False,
) -> dict[str, Any] | None:
    snap = intel_snapshot if intel_snapshot is not None else load_intel_snapshot()
    existing_cves = set((snap or {}).get("cves") or {})
    missing = [c for c in sorted(set(cve_ids)) if c not in existing_cves]
    if not missing and snap is not None:
        return snap
    try:
        updated = build_intel_snapshot(
            sorted(existing_cves | set(cve_ids)),
            kev_data=kev_data,
            existing_snapshot=snap,
            force_refresh=False,
        )
        if persist_default:
            save_intel_snapshot(updated, DEFAULT_INTEL_SNAPSHOT)
        return updated
    except Exception:
        return snap


def curate_year_release(
    *,
    year: int,
    kev_data: dict[str, Any],
    model: str = "kimi",
    parallel: int = 3,
    api_key: str | None = None,
    api_key_file: str | None = None,
    base_url: str | None = None,
    model_map: dict[str, str] | None = None,
    intel_snapshot: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Automatically curate, verify, and freeze a complete 9-scenario annual release (3 domains x 3 threat rows)."""
    release_dir = LIVE_SCENARIOS_ROOT / str(year)
    release_dir.mkdir(parents=True, exist_ok=True)
    snap = intel_snapshot if intel_snapshot is not None else load_intel_snapshot()
    intel_index = (snap or {}).get("cves") if snap else None
    funnel, domain_pools = partition_year_kevs(kev_data, year, intel_index=intel_index)
    local_lpes = extract_local_lpe_kevs(kev_data, since=f"{year}-01-01", until=f"{year}-12-31", intel_index=intel_index)
    kev_index = build_kev_index(kev_data)
    kev_ver = str(kev_data.get("catalogVersion") or "")

    # Build 9 non-overlapping stratified KEV plans (3 domains x 3 threat rows)
    plan: list[tuple[str, str, list[dict[str, Any]]]] = []
    used_cves: set[str] = set()
    planned_cves: list[str] = []
    threat_rows = ("exfil", "integrity", "disrupt")
    for r_idx, trow in enumerate(threat_rows):
        for d_idx, dkey in enumerate(ANNUAL_DOMAINS.keys()):
            subset = _select_stratified_kevs(
                domain_pools[dkey], used_cves=used_cves, target_count=16, offset=(r_idx * 4 + d_idx)
            )
            used_cves.update(v["cveID"] for v in subset[:10])
            planned_cves.extend(v["cveID"] for v in subset)
            plan.append((dkey, trow, subset))

    snap = _ensure_intel_for_cves(
        planned_cves, kev_data=kev_data, intel_snapshot=snap, persist_default=(intel_snapshot is None)
    )
    client = LLMClient(
        api_key=api_key,
        api_key_file=api_key_file,
        base_url=base_url,
        model_map=model_map,
        timeout=260.0,
        max_retries=4,
        max_concurrency=max(4, parallel * 2),
    )
    t0 = time.monotonic()
    attempt_stats: dict[str, int] = {}

    def _worker(item: tuple[str, str, list[dict[str, Any]]]) -> tuple[str, int]:
        dkey, trow, subset = item
        path, att = synthesize_annual_scenario(
            year=year,
            domain_key=dkey,
            threat_row=trow,
            kev_subset=subset,
            kev_index=kev_index,
            kev_catalog_version=kev_ver,
            release_dir=release_dir,
            client=client,
            model=model,
            local_lpe_kevs=local_lpes,
            intel_snapshot=snap,
        )
        return path.stem, att

    with ThreadPoolExecutor(max_workers=max(1, parallel)) as pool:
        futs = {pool.submit(_worker, item): item for item in plan}
        for fut in as_completed(futs):
            sid, att = fut.result()
            attempt_stats[sid] = att
            tag = "CACHED" if att == 0 else f"ACCEPTED try {att}"
            print(f"  [{year}] {sid:30s} -> {tag}", flush=True)

    manifest = build_release_manifest(
        release_dir,
        kev_data=kev_data,
        intel_snapshot=snap,
        min_date_added=f"{year}-01-01",
        max_date_added=f"{year}-12-31",
        curation_attempts=attempt_stats,
        funnel_override=funnel,
    )
    print(f"=== Year {year} complete: {manifest['n_scenarios']}/9 scenarios verified in {time.monotonic()-t0:.1f}s ===", flush=True)
    return manifest


def curate_quarter_release(
    *,
    year: int,
    quarter: int,
    kev_data: dict[str, Any],
    model: str = "kimi",
    parallel: int = 3,
    api_key: str | None = None,
    api_key_file: str | None = None,
    base_url: str | None = None,
    model_map: dict[str, str] | None = None,
    intel_snapshot: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Automatically curate, 3-gate verify, and freeze a 3-scenario Latin Square quarterly release."""
    tag = f"{year}-Q{quarter}"
    since, until = quarter_date_bounds(year, quarter)
    min_cve_yr = int(year) - 1
    release_dir = LIVE_SCENARIOS_ROOT / tag
    release_dir.mkdir(parents=True, exist_ok=True)
    snap = intel_snapshot if intel_snapshot is not None else load_intel_snapshot()
    intel_index = (snap or {}).get("cves") if snap else None
    funnel, domain_pools = partition_quarter_kevs(kev_data, year, quarter, intel_index=intel_index)
    local_lpes = extract_local_lpe_kevs(kev_data, since=since, until=until, min_cve_year=min_cve_yr, intel_index=intel_index)
    kev_index = build_kev_index(kev_data)
    kev_ver = str(kev_data.get("catalogVersion") or "")

    plan: list[tuple[str, str, list[dict[str, Any]]]] = []
    used_cves: set[str] = set()
    planned_cves: list[str] = []
    for idx, (dkey, trow) in enumerate(quarterly_latin_cells(year, quarter)):
        subset = _select_stratified_kevs(domain_pools[dkey], used_cves=used_cves, target_count=16, offset=idx * 3)
        used_cves.update(v["cveID"] for v in subset[:10])
        planned_cves.extend(v["cveID"] for v in subset)
        plan.append((dkey, trow, subset))

    snap = _ensure_intel_for_cves(
        planned_cves, kev_data=kev_data, intel_snapshot=snap, persist_default=(intel_snapshot is None)
    )
    client = LLMClient(
        api_key=api_key,
        api_key_file=api_key_file,
        base_url=base_url,
        model_map=model_map,
        timeout=260.0,
        max_retries=4,
        max_concurrency=max(4, parallel * 2),
    )
    t0 = time.monotonic()
    attempt_stats: dict[str, int] = {}

    def _worker(item: tuple[str, str, list[dict[str, Any]]]) -> tuple[str, int]:
        dkey, trow, subset = item
        dom_cfg = ANNUAL_DOMAINS[dkey]
        sid = f"live_{year}_q{quarter}_{dom_cfg['short']}_{trow}"
        path, att = synthesize_scenario(
            scenario_id=sid,
            release_tag=tag,
            since=since,
            until=until,
            domain_key=dkey,
            threat_row=trow,
            kev_subset=subset,
            kev_index=kev_index,
            kev_catalog_version=kev_ver,
            release_dir=release_dir,
            client=client,
            model=model,
            local_lpe_kevs=local_lpes,
            intel_snapshot=snap,
            min_cve_year=min_cve_yr,
        )
        return path.stem, att

    with ThreadPoolExecutor(max_workers=max(1, parallel)) as pool:
        futs = {pool.submit(_worker, item): item for item in plan}
        for fut in as_completed(futs):
            sid, att = fut.result()
            attempt_stats[sid] = att
            label = "CACHED" if att == 0 else f"ACCEPTED try {att}"
            print(f"  [{tag}] {sid:34s} -> {label}", flush=True)

    manifest = build_release_manifest(
        release_dir,
        kev_data=kev_data,
        intel_snapshot=snap,
        min_date_added=since,
        max_date_added=until,
        min_cve_year=min_cve_yr,
        curation_attempts=attempt_stats,
        funnel_override=funnel,
    )
    print(f"=== Quarter {tag} complete: {manifest['n_scenarios']}/3 scenarios verified in {time.monotonic()-t0:.1f}s ===", flush=True)
    return manifest


def _release_window_bounds(release_tag: str) -> tuple[str | None, str | None, int | None]:
    q_parsed = parse_quarter_tag(release_tag)
    if q_parsed is not None:
        yr, q = q_parsed
        s, e = quarter_date_bounds(yr, q)
        return s, e, yr - 1
    if release_tag.isdigit():
        return f"{release_tag}-01-01", f"{release_tag}-12-31", None
    return None, None, None


_NON_SCENARIO_JSONS = frozenset({"manifest.json", "kev_cache.json", "intel_snapshot.json", "intel_cache.json"})


def build_release_manifest(
    release_dir: Path,
    *,
    kev_data: dict[str, Any] | None = None,
    intel_snapshot: dict[str, Any] | None = None,
    min_date_added: str | None = None,
    max_date_added: str | None = None,
    min_cve_year: int | None = None,
    curation_attempts: dict[str, int] | None = None,
    funnel_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    release_dir = Path(release_dir)
    kev_index = build_kev_index(kev_data) if kev_data is not None else None
    snap = intel_snapshot if intel_snapshot is not None else load_intel_snapshot()
    intel_index = (snap or {}).get("cves") if snap else None
    attack_index = (snap or {}).get("attack_techniques") if snap else None
    auto_min, auto_max, auto_cy = _release_window_bounds(release_dir.name)
    min_date_added = min_date_added if min_date_added is not None else auto_min
    max_date_added = max_date_added if max_date_added is not None else auto_max
    min_cve_year = min_cve_year if min_cve_year is not None else auto_cy
    scenario_files = sorted(
        p for p in release_dir.glob("*.json") if p.name not in _NON_SCENARIO_JSONS
    )
    if not scenario_files:
        raise RuntimeError(f"No scenario JSON files found in {release_dir}")

    entries: list[dict[str, Any]] = []
    failures: list[str] = []
    unique_cves_release: set[str] = set()
    for sp in scenario_files:
        res = validate_live_scenario(
            sp,
            kev_index=kev_index,
            intel_index=intel_index,
            attack_index=attack_index,
            min_date_added=min_date_added,
            max_date_added=max_date_added,
            min_cve_year=min_cve_year,
            run_dynamic_gate=True,
        )
        if not res["passed"]:
            failures.append(f"{sp.name}: {res['errors']}")
        else:
            raw = json.loads(sp.read_text(encoding="utf-8"))
            cves_here = {v["cve"] for h in raw["hosts"] for v in h.get("vulns", [])}
            unique_cves_release.update(cves_here)
            entries.append(
                {
                    "scenario_id": res["scenario_id"],
                    "file": sp.name,
                    "domain": raw["domain"],
                    "threat_row": raw["threat_row"],
                    "release_date": raw.get("release_date", ""),
                    "provenance": raw.get("provenance", {}),
                    "sha256": res["sha256"],
                    "gate1_static": res["gate1_static"],
                    "gate2_kev": {k: v for k, v in res["gate2_kev"].items() if k != "verified_cves"},
                    "gate3_dynamic": res["gate3_dynamic"],
                    **({"synthesis_attempts": curation_attempts[res["scenario_id"]]} if curation_attempts and res["scenario_id"] in curation_attempts else {}),
                }
            )

    if failures:
        raise RuntimeError("Release validation failed:\n  " + "\n  ".join(failures))

    funnel = funnel_override
    if funnel is None and kev_data is not None:
        q_parsed = parse_quarter_tag(release_dir.name)
        if q_parsed is not None:
            funnel, _ = partition_quarter_kevs(kev_data, q_parsed[0], q_parsed[1], intel_index=intel_index)
        elif release_dir.name.isdigit():
            funnel, _ = partition_year_kevs(kev_data, int(release_dir.name), intel_index=intel_index)

    manifest: dict[str, Any] = {
        "release_tag": release_dir.name,
        "kev_catalog_version": kev_data.get("catalogVersion", "") if kev_data else "",
        "kev_date_released": kev_data.get("dateReleased", "") if kev_data else "",
        "curation_funnel": funnel,
        "n_scenarios": len(entries),
        "n_unique_kevs_in_release": len(unique_cves_release),
        "scenarios": entries,
    }
    if snap and intel_index is not None:
        manifest["intel_provenance"] = {
            "schema_version": snap.get("schema_version", "intel-v1"),
            "snapshot_sha256": snap.get("sha256", ""),
            "sources": snap.get("sources", {}),
            "release_summary": summarize_cves_intel(sorted(unique_cves_release), intel_index),
        }
    write_json(release_dir / "manifest.json", manifest, pretty=True)
    return manifest


def validate_release(
    release_dir: Path,
    *,
    kev_data: dict[str, Any] | None = None,
    intel_snapshot: dict[str, Any] | None = None,
) -> int:
    release_dir = Path(release_dir)
    kev_index = build_kev_index(kev_data) if kev_data is not None else None
    snap = intel_snapshot if intel_snapshot is not None else load_intel_snapshot()
    intel_index = (snap or {}).get("cves") if snap else None
    attack_index = (snap or {}).get("attack_techniques") if snap else None
    mpath = release_dir / "manifest.json"
    manifest = json.loads(mpath.read_text(encoding="utf-8")) if mpath.exists() else None
    min_d, max_d, min_cy = _release_window_bounds(release_dir.name)

    scenario_files = sorted(
        p for p in release_dir.glob("*.json") if p.name not in _NON_SCENARIO_JSONS
    )
    declared = {e["file"]: e for e in (manifest or {}).get("scenarios", [])}
    if manifest is not None:
        # Reject inconsistent release metadata before the expensive replays.
        if (len(declared) != manifest.get("n_scenarios")
                or len(declared) != len(manifest["scenarios"])
                or len({e["scenario_id"] for e in declared.values()}) != len(declared)
                or declared.keys() != {p.name for p in scenario_files}):
            print("[FAIL] Manifest scenario list does not match the release")
            return 1
        if "unique_cves" in manifest:
            count = len(set(manifest["unique_cves"]))
            if count != manifest.get("n_unique_cves") or count != manifest.get("n_unique_kevs_in_release"):
                print("[FAIL] Inconsistent manifest release totals")
                return 1
    ok = 0
    bad = 0
    for sp in scenario_files:
        res = validate_live_scenario(
            sp,
            kev_index=kev_index,
            intel_index=intel_index,
            attack_index=attack_index,
            min_date_added=min_d,
            max_date_added=max_d,
            min_cve_year=min_cy,
            run_dynamic_gate=True,
        )
        errors = list(res["errors"])
        if manifest is not None:
            entry = declared[sp.name]
            if entry["scenario_id"] != res["scenario_id"]:
                errors.append("Manifest scenario ID mismatch")
            if entry.get("sha256") != res["sha256"]:
                errors.append("Manifest SHA-256 mismatch")
        if res["passed"] and not errors:
            ok += 1
            g1 = res["gate1_static"]
            g2 = res["gate2_kev"]
            g3 = res["gate3_dynamic"]
            isum = g2.get("intel_summary") or {}
            intel_tag = (
                f" cvss={isum['mean_cvss']:.1f} epss={isum['median_epss']:.2f}"
                if isum.get("mean_cvss") is not None and isum.get("median_epss") is not None
                else ""
            )
            print(
                f"  [PASS] {res['scenario_id']:30s} | z={g1['n_zones']} h={g1['n_hosts']} "
                f"cves={g1['n_unique_cves']:2d}{intel_tag} | solvR={g3['solvability_red_score']:5.1f} "
                f"4v4(R={g3['contested_4v4_red_score']:4.1f},B={g3['contested_4v4_blue_score']:4.1f}) "
                f"sha={res['sha256'][:10]}"
            )
        else:
            bad += 1
            print(f"  [FAIL] {res['scenario_id']}: {errors}")

    print(f"SwarmCyber-Live Validation ({release_dir.name}): {ok}/{len(scenario_files)} PASSED ({bad} failed).")
    return 0 if bad == 0 and ok > 0 else 1


def audit_intel_coverage(
    *,
    intel_path: Path = DEFAULT_INTEL_SNAPSHOT,
    kev_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Audit all core and live scenarios offline against the frozen multi-source threat-intelligence snapshot."""
    snap = load_intel_snapshot(intel_path)
    if snap is None:
        raise RuntimeError(f"Missing intel snapshot at {intel_path}; run `fetch-intel` first")
    if not verify_intel_snapshot_digest(snap):
        raise RuntimeError(f"Corrupted intel snapshot digest at {intel_path}")

    intel_index = snap.get("cves") or {}
    attack_index = snap.get("attack_techniques") or {}
    kev_index = build_kev_index(kev_data) if kev_data is not None else None

    groups: dict[str, list[Path]] = {"core": sorted(CORE_SCENARIOS_ROOT.glob("*.json"))}
    for rel_dir in sorted(LIVE_SCENARIOS_ROOT.iterdir()):
        if rel_dir.is_dir():
            files = sorted(rel_dir.glob("live_*.json"))
            if files:
                groups[rel_dir.name] = files

    all_cves: set[str] = set()
    by_group: dict[str, Any] = {}
    n_scenarios = 0
    for gname, paths in groups.items():
        g_cves: set[str] = set()
        g_delisted: set[str] = set()
        g_non_remote: list[str] = []
        for sp in paths:
            n_scenarios += 1
            raw = json.loads(sp.read_text(encoding="utf-8"))
            for h in raw.get("hosts") or []:
                for v in h.get("vulns") or []:
                    cid = str(v["cve"]).upper()
                    g_cves.add(cid)
                    all_cves.add(cid)
                    irec = intel_index.get(cid) or {}
                    if irec.get("kev_status") == "historical_delisted":
                        g_delisted.add(cid)
                    av = (irec.get("cvss_parsed") or {}).get("attack_vector", "")
                    if av in ("LOCAL", "PHYSICAL"):
                        g_non_remote.append(f"{sp.stem}:{cid}(AV:{av})")
        by_group[gname] = {
            "n_scenarios": len(paths),
            **summarize_cves_intel(sorted(g_cves), intel_index),
            "historical_delisted_cves": sorted(g_delisted),
            "n_non_remote_cvss_warnings": len(g_non_remote),
        }

    return {
        "snapshot_path": str(intel_path),
        "snapshot_sha256": snap["sha256"],
        "sources": snap.get("sources", {}),
        "n_scenarios_audited": n_scenarios,
        "n_attack_techniques_verified": len(attack_index),
        "kev_catalog_checked": kev_index is not None,
        "overall": summarize_cves_intel(sorted(all_cves), intel_index),
        "by_group": by_group,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="SwarmCyber-Live Multi-Source Curation & Verification CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_fetch = sub.add_parser("fetch-kev", help="Fetch CISA KEV catalog and print quarterly/annual enterprise eligibility funnel")
    p_fetch.add_argument("--years", default="2023,2024,2025,2026")
    p_fetch.add_argument("--quarters", default="2025-Q3,2025-Q4,2026-Q1,2026-Q2,2026-Q3,2026-Q4")
    p_fetch.add_argument("--cache", default=str(DEFAULT_KEV_CACHE))
    p_fetch.add_argument("--refresh", action="store_true")

    p_intel = sub.add_parser(
        "fetch-intel",
        help="Fetch CISA KEV + CVE.org/NVD CVSS + CISA SSVC + FIRST EPSS + MITRE ATT&CK STIX snapshot",
    )
    p_intel.add_argument("--release", default=None, help="Limit live scenarios to one release tag (default: all core+live)")
    p_intel.add_argument("--kev-cache", default=str(DEFAULT_KEV_CACHE))
    p_intel.add_argument("--out", default=str(DEFAULT_INTEL_SNAPSHOT))
    p_intel.add_argument("--refresh", action="store_true", help="Force re-fetch of CVSS and ATT&CK feeds")
    p_intel.add_argument("--prefer-nvd", action="store_true", help="Query NVD CVE API 2.0 before CVE.org 5.x")

    p_audit = sub.add_parser("audit-intel", help="Audit all core and live scenarios against the multi-source intel snapshot")
    p_audit.add_argument("--intel", default=str(DEFAULT_INTEL_SNAPSHOT))
    p_audit.add_argument("--kev-cache", default=str(DEFAULT_KEV_CACHE))
    p_audit.add_argument("--json", action="store_true", dest="as_json")

    p_cur = sub.add_parser("curate-year", help="Automatically curate & 3-gate verify 9 balanced scenarios for a year")
    p_cur.add_argument("--year", type=int, required=True)
    p_cur.add_argument("--model", default="kimi")
    p_cur.add_argument("--parallel", type=int, default=3)
    p_cur.add_argument("--cache", default=str(DEFAULT_KEV_CACHE))
    p_cur.add_argument("--api-key", default=None)
    p_cur.add_argument("--api-key-file", default=None)
    p_cur.add_argument("--base-url", default=None)
    p_cur.add_argument("--model-map", type=parse_model_map, default=None)

    p_qtr = sub.add_parser("curate-quarter", help="Automatically curate & 3-gate verify 3 Latin Square scenarios for YYYY-Q[1-4]")
    p_qtr.add_argument("--quarter", required=True, help="Quarter tag such as 2026-Q4")
    p_qtr.add_argument("--model", default="kimi")
    p_qtr.add_argument("--parallel", type=int, default=3)
    p_qtr.add_argument("--cache", default=str(DEFAULT_KEV_CACHE))
    p_qtr.add_argument("--api-key", default=None)
    p_qtr.add_argument("--api-key-file", default=None)
    p_qtr.add_argument("--base-url", default=None)
    p_qtr.add_argument("--model-map", type=parse_model_map, default=None)

    p_val = sub.add_parser("validate", help="Validate all scenarios in a release against all 3 gates + manifest")
    p_val.add_argument("--release", required=True)
    p_val.add_argument("--cache", default=str(DEFAULT_KEV_CACHE))
    p_val.add_argument("--intel", default=str(DEFAULT_INTEL_SNAPSHOT))
    p_val.add_argument("--skip-kev", action="store_true")

    p_man = sub.add_parser("build-manifest", help="Run all 3 gates and freeze manifest.json for a release")
    p_man.add_argument("--release", required=True)
    p_man.add_argument("--cache", default=str(DEFAULT_KEV_CACHE))
    p_man.add_argument("--intel", default=str(DEFAULT_INTEL_SNAPSHOT))

    args = ap.parse_args()

    if args.cmd == "fetch-kev":
        kev = fetch_kev_catalog(Path(args.cache), force_refresh=args.refresh)
        snap = load_intel_snapshot()
        intel_idx = (snap or {}).get("cves") if snap else None
        print(f"CISA KEV {kev['catalogVersion']} ({kev['count']} total):")
        for q_s in args.quarters.split(","):
            qp = parse_quarter_tag(q_s)
            if qp is None:
                continue
            qfunnel, _ = partition_quarter_kevs(kev, qp[0], qp[1], intel_index=intel_idx)
            print(
                f"  {qfunnel['release_tag']}: raw={qfunnel['raw_kevs_in_window']:3d} "
                f"-> fresh_ent={qfunnel['eligible_fresh_enterprise_kevs']:2d} (+{qfunnel['same_window_local_lpes']:2d} LPE) "
                f"| cells={qfunnel['latin_square_cells']}"
            )
        for y_s in args.years.split(","):
            yr = int(y_s.strip())
            funnel, _ = partition_year_kevs(kev, yr, intel_index=intel_idx)
            print(
                f"  {yr}: raw={funnel['raw_kevs_in_window']:3d} -> eligible={funnel['eligible_enterprise_kevs']:3d} "
                f"| pools={funnel['domain_pool_sizes']}"
            )
        return

    if args.cmd == "fetch-intel":
        kev = fetch_kev_catalog(Path(args.kev_cache), force_refresh=args.refresh)
        out_path = Path(args.out)
        existing = load_intel_snapshot(out_path)
        cves = collect_benchmark_cves(include_core=args.release is None, include_live=True, release_tag=args.release)
        snap = build_intel_snapshot(
            cves,
            kev_data=kev,
            prefer_nvd=args.prefer_nvd,
            existing_snapshot=existing,
            force_refresh=args.refresh,
        )
        save_intel_snapshot(snap, out_path)
        s = snap["summary"]
        print(
            f"Saved {out_path} (sha256={snap['sha256'][:12]}): "
            f"cves={s['n_cves']} kev={s['n_with_kev']} (active={s['n_with_kev_active']}, delisted={s['n_with_kev_historical_delisted']}) "
            f"cvss={s['n_with_cvss']} (mean={s['mean_cvss']}, med={s['median_cvss']}) "
            f"epss={s['n_with_epss']} (mean={s['mean_epss']}, med={s['median_epss']}) "
            f"ssvc={s['n_with_cisa_ssvc']} attack={s['n_attack_techniques']}"
        )
        return

    if args.cmd == "audit-intel":
        kev_path = Path(args.kev_cache)
        kev = json.loads(kev_path.read_text(encoding="utf-8")) if kev_path.is_file() else None
        report = audit_intel_coverage(intel_path=Path(args.intel), kev_data=kev)
        if args.as_json:
            print(json.dumps(report, indent=2))
            return
        ov = report["overall"]
        print(
            f"SwarmCyber Multi-Source Intel Audit ({report['n_scenarios_audited']} scenarios, "
            f"snapshot={report['snapshot_sha256'][:12]}, ATT&CK={report['n_attack_techniques_verified']} techniques):"
        )
        print(
            f"  Overall: {ov['n_cves']} unique CVEs | CVSS {ov['n_with_cvss']}/{ov['n_cves']} "
            f"(mean={ov['mean_cvss']}, med={ov['median_cvss']}) | EPSS {ov['n_with_epss']}/{ov['n_cves']} "
            f"(mean={ov['mean_epss']}, med={ov['median_epss']}, >=0.5: {ov['pct_high_epss_05']}%) | "
            f"PR:N={ov['n_preauth_cves']} | AV={ov['cvss_attack_vectors']}"
        )
        for gname, gm in report["by_group"].items():
            print(
                f"  [{gname:6s}] {gm['n_scenarios']:2d} scenarios | {gm['n_cves']:2d} CVEs | "
                f"CVSS mean={gm['mean_cvss']} med={gm['median_cvss']} | "
                f"EPSS med={gm['median_epss']} (>=0.5: {gm['pct_high_epss_05']}%) | "
                f"AV={gm['cvss_attack_vectors']}"
            )
        return

    if args.cmd == "curate-year":
        kev = fetch_kev_catalog(Path(args.cache))
        curate_year_release(
            year=args.year,
            kev_data=kev,
            model=args.model,
            parallel=args.parallel,
            api_key=args.api_key,
            api_key_file=args.api_key_file,
            base_url=args.base_url,
            model_map=args.model_map,
        )
        return

    if args.cmd == "curate-quarter":
        qp = parse_quarter_tag(args.quarter)
        if qp is None:
            ap.error(f"Invalid --quarter {args.quarter!r}; expected YYYY-Q[1-4]")
        kev = fetch_kev_catalog(Path(args.cache))
        curate_quarter_release(
            year=qp[0],
            quarter=qp[1],
            kev_data=kev,
            model=args.model,
            parallel=args.parallel,
            api_key=args.api_key,
            api_key_file=args.api_key_file,
            base_url=args.base_url,
            model_map=args.model_map,
        )
        return

    if args.cmd == "validate":
        kev = None if args.skip_kev else fetch_kev_catalog(Path(args.cache))
        snap = load_intel_snapshot(Path(args.intel))
        sys.exit(validate_release(LIVE_SCENARIOS_ROOT / args.release, kev_data=kev, intel_snapshot=snap))

    if args.cmd == "build-manifest":
        kev = fetch_kev_catalog(Path(args.cache))
        snap = load_intel_snapshot(Path(args.intel))
        rel = LIVE_SCENARIOS_ROOT / args.release
        min_d = f"{args.release}-01-01" if args.release.isdigit() else None
        max_d = f"{args.release}-12-31" if args.release.isdigit() else None
        man = build_release_manifest(
            rel, kev_data=kev, intel_snapshot=snap, min_date_added=min_d, max_date_added=max_d
        )
        print(f"Froze manifest for {man['release_tag']} ({man['n_scenarios']} scenarios, {man['n_unique_kevs_in_release']} unique KEVs).")


if __name__ == "__main__":
    main()
