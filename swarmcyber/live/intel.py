"""Multi-source grounded threat intelligence for SwarmCyber-Live curation and verification.

Integrates four official public threat-intelligence sources with zero third-party dependencies:
1. CISA KEV catalog (in-the-wild exploitation + temporal windowing)
2. MITRE CVE.org 5.x CNA/ADP records & NVD CVE API 2.0 (official CVSS v3.0/v3.1/v4.0 vectors & CWEs)
3. FIRST EPSS API v1 (empirically measured real-world exploitation probability & percentile)
4. MITRE ATT&CK STIX 2.1 Enterprise & ICS corpora (verified technique IDs, tactics & matrix provenance)

Provides deterministic CVSS parsing, evidence-calibrated vulnerability parameter derivation
(`access_level`, `noise`, `requires_auth`, `attack_techniques`), and canonical offline snapshot
persistence (`scenarios/live/intel_snapshot.json`) so validation and CI remain fully reproducible.
"""

from __future__ import annotations

import json
import os
import statistics
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from swarmcyber.battle.scenarios import CORE_SCENARIOS_ROOT, LIVE_SCENARIOS_ROOT
from swarmcyber.serialization import canonical_sha256
from swarmcyber.storage import write_json

DEFAULT_INTEL_SNAPSHOT = LIVE_SCENARIOS_ROOT / "intel_snapshot.json"

CVE_ORG_API_URL = "https://cveawg.mitre.org/api/cve/{cve_id}"
NVD_API_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0?cveId={cve_id}"
FIRST_EPSS_API_URL = "https://api.first.org/data/v1/epss?cve={cves}"
ATTACK_ENTERPRISE_STIX_URL = (
    "https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/enterprise-attack/enterprise-attack.json"
)
ATTACK_ICS_STIX_URL = (
    "https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/ics-attack/ics-attack.json"
)

USER_AGENT = "swarmcyber-live-intel/1.0"

# Canonical mapping from SwarmCyber operational Red actions to verified MITRE ATT&CK Enterprise & ICS technique IDs.
ACTION_TO_ATTACK_TECHNIQUES: dict[str, tuple[str, ...]] = {
    "recon_scan": ("T1595", "T1046", "T0846"),
    "exploit_vuln": ("T1190", "T1210", "T0866"),
    "harvest_credentials": ("T1003", "T1552"),
    "lateral_move": ("T1021", "T1078", "T1550", "T0886"),
    "escalate_priv": ("T1068", "T1548", "T0890"),
    "install_persistence": ("T1505.003", "T1053", "T1098", "T1098.004", "T0873"),
    "impair_defense": ("T1685", "T1692.002"),
    "poison_pipeline": ("T1195.002", "T1693.002"),
    "generate_decoy_noise": ("T1498", "T1036"),
    "inject_false_alert": ("T1070", "T1036", "T1692.002"),
    "stage_and_exfil": ("T1074", "T1041", "T0882"),
    "tamper_or_disrupt": ("T1485", "T1490", "T1565", "T1692.001", "T0813"),
}

# Verified technique pool extracted from the official MITRE ATT&CK Enterprise & ICS STIX 2.1 bundles.
BENCHMARK_ATTACK_IDS: tuple[str, ...] = tuple(
    sorted(
        {
            tid
            for tids in ACTION_TO_ATTACK_TECHNIQUES.values()
            for tid in tids
        }
        | {
            "T1133",  # External Remote Services (VPN / Gateway)
            "T1189",  # Drive-by Compromise
            "T1195",  # Supply Chain Compromise
            "T1199",  # Trusted Relationship
            "T1059",  # Command and Scripting Interpreter
            "T1078.002",  # Domain Accounts
            "T1078.004",  # Cloud Accounts
            "T1110",  # Brute Force
            "T1528",  # Steal Application Access Token
            "T1530",  # Data from Cloud Storage
            "T1556",  # Modify Authentication Process
            "T1557",  # Adversary-in-the-Middle
            "T1567",  # Exfiltration Over Web Service
            "T1606",  # Forge Web Credentials (Golden SAML)
            "T1610",  # Deploy Container
            "T1611",  # Escape to Host
            "T0814",  # Denial of Service (ICS)
            "T0822",  # External Remote Services (ICS)
            "T0831",  # Manipulation of Control (ICS)
            "T0836",  # Modify Parameter (ICS)
            "T0859",  # Valid Accounts (ICS)
            "T0883",  # Internet Accessible Device (ICS)
            "T0889",  # Modify Program (ICS)
        }
    )
)

_HIGH_NOISE_CWES: frozenset[str] = frozenset(
    {
        "CWE-77",
        "CWE-78",
        "CWE-94",
        "CWE-95",
        "CWE-119",
        "CWE-120",
        "CWE-121",
        "CWE-122",
        "CWE-125",
        "CWE-416",
        "CWE-434",
        "CWE-502",
        "CWE-787",
        "CWE-843",
    }
)
_LOW_NOISE_CWES: frozenset[str] = frozenset(
    {
        "CWE-22",
        "CWE-23",
        "CWE-200",
        "CWE-269",
        "CWE-284",
        "CWE-287",
        "CWE-288",
        "CWE-290",
        "CWE-306",
        "CWE-347",
        "CWE-522",
        "CWE-639",
        "CWE-798",
        "CWE-862",
        "CWE-863",
        "CWE-918",
    }
)
_ROOT_CAPABLE_CWES: frozenset[str] = frozenset(
    {
        "CWE-77",
        "CWE-78",
        "CWE-94",
        "CWE-95",
        "CWE-119",
        "CWE-121",
        "CWE-122",
        "CWE-269",
        "CWE-287",
        "CWE-288",
        "CWE-306",
        "CWE-416",
        "CWE-434",
        "CWE-502",
        "CWE-787",
        "CWE-798",
        "CWE-863",
    }
)
_APPLIANCE_OR_INFRA_LAYERS: frozenset[str] = frozenset(
    {"perimeter_edge", "virtualization_compute", "ot_bms_control", "identity_iam", "backup_storage"}
)

_AV_MAP = {"N": "NETWORK", "A": "ADJACENT", "L": "LOCAL", "P": "PHYSICAL"}
_AC_MAP = {"L": "LOW", "H": "HIGH"}
_PR_MAP = {"N": "NONE", "L": "LOW", "H": "HIGH"}
_UI_MAP = {"N": "NONE", "R": "REQUIRED", "P": "PASSIVE", "A": "ACTIVE"}
_IMPACT_MAP = {"N": "NONE", "L": "LOW", "H": "HIGH"}


def _http_get_json(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    timeout: float = 25.0,
    retries: int = 3,
) -> dict[str, Any]:
    req_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    last_err: Exception | None = None
    for attempt in range(retries):
        req = urllib.request.Request(url, headers=req_headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            last_err = exc
            if exc.code == 404:
                raise
            if exc.code in (429, 500, 502, 503, 504) and attempt + 1 < retries:
                time.sleep(1.5 * (2**attempt))
                continue
            raise
        except Exception as exc:
            last_err = exc
            if attempt + 1 < retries:
                time.sleep(1.0 * (2**attempt))
                continue
            raise
    assert last_err is not None
    raise last_err


def parse_cvss_vector(vector_string: str | None) -> dict[str, Any]:
    """Deterministically parse a CVSS v3.0, v3.1, or v4.0 vector string into normalized fields."""
    vec = str(vector_string or "").strip()
    if not vec:
        return {}
    parts = vec.split("/")
    version = ""
    kv: dict[str, str] = {}
    for p in parts:
        if ":" not in p:
            continue
        k, v = p.split(":", 1)
        k = k.strip().upper()
        v = v.strip().upper()
        if k == "CVSS":
            version = v
        else:
            kv[k] = v
    if not version and "AV" not in kv:
        return {}

    av = _AV_MAP.get(kv.get("AV", ""), kv.get("AV", ""))
    ac = _AC_MAP.get(kv.get("AC", ""), kv.get("AC", ""))
    pr = _PR_MAP.get(kv.get("PR", ""), kv.get("PR", ""))
    ui_raw = kv.get("UI", "")
    ui = _UI_MAP.get(ui_raw, ui_raw)
    ui_required = ui in ("REQUIRED", "PASSIVE", "ACTIVE")

    if version.startswith("4."):
        vc = _IMPACT_MAP.get(kv.get("VC", ""), kv.get("VC", ""))
        vi = _IMPACT_MAP.get(kv.get("VI", ""), kv.get("VI", ""))
        va = _IMPACT_MAP.get(kv.get("VA", ""), kv.get("VA", ""))
        sc = _IMPACT_MAP.get(kv.get("SC", ""), kv.get("SC", ""))
        si = _IMPACT_MAP.get(kv.get("SI", ""), kv.get("SI", ""))
        sa = _IMPACT_MAP.get(kv.get("SA", ""), kv.get("SA", ""))
        scope_changed = any(x in ("LOW", "HIGH") for x in (sc, si, sa))
        conf, integ, avail = vc, vi, va
    else:
        scope_changed = kv.get("S") == "C"
        conf = _IMPACT_MAP.get(kv.get("C", ""), kv.get("C", ""))
        integ = _IMPACT_MAP.get(kv.get("I", ""), kv.get("I", ""))
        avail = _IMPACT_MAP.get(kv.get("A", ""), kv.get("A", ""))

    return {
        "version": version,
        "attack_vector": av,
        "attack_complexity": ac,
        "privileges_required": pr,
        "user_interaction": "REQUIRED" if ui_required else ("NONE" if ui == "NONE" else ui),
        "scope_changed": scope_changed,
        "confidentiality": conf,
        "integrity": integ,
        "availability": avail,
    }


def annotate_privileges_required(spec: dict[str, Any], intel_index: dict[str, dict[str, Any]] | None) -> list[str]:
    """Set every remote vuln's `privileges_required` from its official CVSS vector, in place.

    CVEs without a usable vector get "none" and are returned so the caller can report them.
    """
    unresolved: set[str] = set()
    for h in spec.get("hosts") or []:
        for v in h.get("vulns") or []:
            cve = str(v.get("cve") or "").upper()
            vector = ((intel_index or {}).get(cve) or {}).get("cvss_vector")
            level = str(parse_cvss_vector(vector).get("privileges_required") or "").lower()
            if level not in ("none", "low", "high"):
                unresolved.add(cve)
                level = "none"
            v["privileges_required"] = level
    return sorted(unresolved)


def _severity_from_score(score: float | None) -> str:
    if score is None:
        return ""
    if score >= 9.0:
        return "CRITICAL"
    if score >= 7.0:
        return "HIGH"
    if score >= 4.0:
        return "MEDIUM"
    if score > 0.0:
        return "LOW"
    return "NONE"


def _extract_cvss_from_cve_org(record: dict[str, Any]) -> dict[str, Any]:
    containers = record.get("containers") or {}
    cna = containers.get("cna") or {}
    adp_list = containers.get("adp") or []
    all_metrics = list(cna.get("metrics") or [])
    for adp in adp_list:
        all_metrics.extend(adp.get("metrics") or [])

    # Prefer CVSS v3.1 > v3.0 > v4.0 so scores remain comparable across 2014..2026 CVEs.
    chosen: dict[str, Any] = {}
    chosen_v4: dict[str, Any] = {}
    for metric_key in ("cvssV3_1", "cvssV3_0", "cvssV4_0"):
        for m in all_metrics:
            block = m.get(metric_key)
            if isinstance(block, dict) and block.get("vectorString") and block.get("baseScore") is not None:
                parsed = {
                    "cvss_version": str(block.get("version") or metric_key.replace("cvssV", "").replace("_", ".")),
                    "cvss_score": round(float(block["baseScore"]), 1),
                    "cvss_severity": str(block.get("baseSeverity") or _severity_from_score(float(block["baseScore"]))).upper(),
                    "cvss_vector": str(block["vectorString"]).strip(),
                    "cvss_source": "cve.org",
                }
                if metric_key == "cvssV4_0" and not chosen_v4:
                    chosen_v4 = parsed
                if not chosen:
                    chosen = parsed
                break
        if chosen and chosen_v4:
            break

    cwes: list[str] = []
    ssvc: dict[str, str] = {}
    for block in [cna, *adp_list]:
        for pt in block.get("problemTypes") or []:
            for desc in pt.get("descriptions") or []:
                cwe_id = str(desc.get("cweId") or "").strip()
                if cwe_id.startswith("CWE-") and cwe_id not in cwes:
                    cwes.append(cwe_id)
        for m in block.get("metrics") or []:
            other = m.get("other")
            if isinstance(other, dict) and str(other.get("type") or "").lower() == "ssvc":
                content = other.get("content") or {}
                for opt in content.get("options") or []:
                    if isinstance(opt, dict):
                        for ok, ov in opt.items():
                            kl = str(ok).strip().lower()
                            if kl == "exploitation":
                                ssvc["ssvc_exploitation"] = str(ov).strip().lower()
                            elif kl == "automatable":
                                ssvc["ssvc_automatable"] = str(ov).strip().lower()
                            elif kl == "technical impact":
                                ssvc["ssvc_technical_impact"] = str(ov).strip().lower()

    meta = record.get("cveMetadata") or {}
    out = dict(chosen)
    if chosen_v4 and chosen_v4.get("cvss_version") != chosen.get("cvss_version"):
        out["cvss_v4_score"] = chosen_v4["cvss_score"]
        out["cvss_v4_vector"] = chosen_v4["cvss_vector"]
    out["date_published"] = str(meta.get("datePublished") or "")[:10]
    out["cwes_advisory"] = cwes
    if ssvc:
        out.update(ssvc)
    return out


def _extract_cvss_from_nvd(payload: dict[str, Any]) -> dict[str, Any]:
    vulns = payload.get("vulnerabilities") or []
    if not vulns:
        return {}
    cve_obj = vulns[0].get("cve") or {}
    metrics = cve_obj.get("metrics") or {}
    chosen: dict[str, Any] = {}
    for metric_key in ("cvssMetricV31", "cvssMetricV30", "cvssMetricV40"):
        entries = metrics.get(metric_key) or []
        if not entries:
            continue
        # Prefer Primary (NVD) entry over Secondary when present.
        entries_sorted = sorted(entries, key=lambda e: 0 if e.get("type") == "Primary" else 1)
        data = entries_sorted[0].get("cvssData") or {}
        if data.get("vectorString") and data.get("baseScore") is not None:
            chosen = {
                "cvss_version": str(data.get("version") or ""),
                "cvss_score": round(float(data["baseScore"]), 1),
                "cvss_severity": str(data.get("baseSeverity") or _severity_from_score(float(data["baseScore"]))).upper(),
                "cvss_vector": str(data["vectorString"]).strip(),
                "cvss_source": "nvd",
            }
            break

    cwes: list[str] = []
    for w in cve_obj.get("weaknesses") or []:
        for desc in w.get("description") or []:
            val = str(desc.get("value") or "").strip()
            if val.startswith("CWE-") and val not in cwes:
                cwes.append(val)

    out = dict(chosen)
    out["date_published"] = str(cve_obj.get("published") or "")[:10]
    out["cwes_advisory"] = cwes
    if cve_obj.get("cisaExploitAdd"):
        out["nvd_cisa_exploit_add"] = str(cve_obj["cisaExploitAdd"])[:10]
    if cve_obj.get("cisaVulnerabilityName"):
        out["nvd_cisa_vuln_name"] = str(cve_obj["cisaVulnerabilityName"])
    return out


def fetch_epss_batch(cve_ids: list[str], *, chunk_size: int = 80) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
    """Fetch official FIRST EPSS probability and percentile scores in batches."""
    results: dict[str, dict[str, Any]] = {}
    meta: dict[str, str] = {"source": "https://api.first.org/data/v1/epss", "version": "", "date": ""}
    unique = sorted({c.strip().upper() for c in cve_ids if c and c.strip()})
    for i in range(0, len(unique), chunk_size):
        chunk = unique[i : i + chunk_size]
        url = FIRST_EPSS_API_URL.format(cves=",".join(chunk))
        payload = _http_get_json(url, timeout=25.0)
        if payload.get("version"):
            meta["version"] = str(payload["version"])
        for row in payload.get("data") or []:
            cid = str(row.get("cve") or "").upper()
            if not cid:
                continue
            row_date = str(row.get("date") or "")
            if row_date > meta["date"]:
                meta["date"] = row_date
            results[cid] = {
                "epss": round(float(row["epss"]), 5),
                "epss_percentile": round(float(row["percentile"]), 5),
                "epss_date": row_date,
            }
    return results, meta


def fetch_cve_cvss_records(
    cve_ids: list[str],
    *,
    nvd_api_key: str | None = None,
    prefer_nvd: bool = False,
    max_workers: int = 8,
) -> dict[str, dict[str, Any]]:
    """Fetch official CVSS v3.x/v4.0 records from CVE.org 5.x and NVD CVE API 2.0."""
    unique = sorted({c.strip().upper() for c in cve_ids if c and c.strip()})
    api_key = nvd_api_key or os.environ.get("NVD_API_KEY")
    nvd_headers = {"apiKey": api_key} if api_key else None
    nvd_delay = 0.7 if api_key else 6.2
    records: dict[str, dict[str, Any]] = {}

    if not prefer_nvd:
        def _fetch_cve_org(cid: str) -> tuple[str, dict[str, Any]]:
            try:
                rec = _http_get_json(CVE_ORG_API_URL.format(cve_id=cid), timeout=20.0)
                return cid, _extract_cvss_from_cve_org(rec)
            except Exception:
                return cid, {}

        with ThreadPoolExecutor(max_workers=max(1, max_workers)) as pool:
            futs = [pool.submit(_fetch_cve_org, cid) for cid in unique]
            for fut in as_completed(futs):
                cid, info = fut.result()
                records[cid] = info

    missing_cvss = [cid for cid in unique if not records.get(cid, {}).get("cvss_vector")]
    for idx, cid in enumerate(missing_cvss):
        if idx > 0:
            time.sleep(nvd_delay)
        try:
            payload = _http_get_json(NVD_API_URL.format(cve_id=cid), headers=nvd_headers, timeout=25.0)
            nvd_info = _extract_cvss_from_nvd(payload)
            if nvd_info:
                merged = dict(records.get(cid) or {})
                merged.update({k: v for k, v in nvd_info.items() if v or k not in merged})
                records[cid] = merged
        except Exception:
            continue

    # Ensure every record has parsed vector fields attached.
    for cid in unique:
        rec = records.setdefault(cid, {})
        parsed = parse_cvss_vector(rec.get("cvss_vector"))
        if parsed:
            rec["cvss_parsed"] = parsed
    return records


def _extract_attack_techniques_from_stix(
    bundle: dict[str, Any],
    *,
    matrix: str,
    keep_ids: set[str] | None = None,
) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
    version = ""
    modified = ""
    techniques: dict[str, dict[str, Any]] = {}
    for obj in bundle.get("objects") or []:
        otype = obj.get("type")
        if otype == "x-mitre-collection" and not version:
            version = str(obj.get("x_mitre_version") or "")
            modified = str(obj.get("modified") or "")[:10]
        if otype != "attack-pattern":
            continue
        ext_id = ""
        url = ""
        for ref in obj.get("external_references") or []:
            if ref.get("source_name") in ("mitre-attack", "mitre-ics-attack"):
                ext_id = str(ref.get("external_id") or "").strip()
                url = str(ref.get("url") or "").strip()
                break
        if not ext_id:
            continue
        if keep_ids is not None and ext_id not in keep_ids:
            continue
        tactics = [
            str(kp.get("phase_name") or "")
            for kp in (obj.get("kill_chain_phases") or [])
            if kp.get("phase_name")
        ]
        techniques[ext_id] = {
            "id": ext_id,
            "name": str(obj.get("name") or ""),
            "matrix": matrix,
            "tactics": tactics,
            "revoked": bool(obj.get("revoked", False)),
            "deprecated": bool(obj.get("x_mitre_deprecated", False)),
            "url": url,
        }
    return techniques, {"matrix": matrix, "version": version, "modified": modified}


def fetch_mitre_attack_catalog(
    *,
    keep_ids: set[str] | None = None,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Fetch official MITRE ATT&CK Enterprise & ICS STIX 2.1 bundles and return verified technique metadata."""
    ent_bundle = _http_get_json(ATTACK_ENTERPRISE_STIX_URL, timeout=60.0)
    ics_bundle = _http_get_json(ATTACK_ICS_STIX_URL, timeout=60.0)
    ent_techs, ent_meta = _extract_attack_techniques_from_stix(ent_bundle, matrix="enterprise", keep_ids=keep_ids)
    ics_techs, ics_meta = _extract_attack_techniques_from_stix(ics_bundle, matrix="ics", keep_ids=keep_ids)
    merged = {**ent_techs, **ics_techs}
    meta = {
        "enterprise": {**ent_meta, "source": ATTACK_ENTERPRISE_STIX_URL},
        "ics": {**ics_meta, "source": ATTACK_ICS_STIX_URL},
    }
    return merged, meta


def map_cve_to_attack_techniques(
    *,
    domain: str,
    arch_layer: str = "",
    cwe: str = "",
    kev_text: str = "",
    cvss_parsed: dict[str, Any] | None = None,
    attack_index: dict[str, dict[str, Any]] | None = None,
) -> list[str]:
    """Deterministically map a CVE's domain, architectural layer, CWE, and CVSS vector to verified ATT&CK IDs."""
    text = kev_text.lower()
    is_ot = domain in ("edge_ot_infra", "ot_ics") or arch_layer == "ot_bms_control"
    av = str((cvss_parsed or {}).get("attack_vector") or "")

    tids: list[str] = []
    if av == "LOCAL" or any(k in text for k in ("privilege escalation", "elevation of privilege")):
        tids.append("T0890" if is_ot else "T1068")
    elif arch_layer == "perimeter_edge":
        tids.append("T0883" if is_ot else "T1190")
        if any(k in text for k in ("vpn", "gateway", "ssh", "remote", "ssl")):
            tids.append("T0822" if is_ot else "T1133")
    elif arch_layer == "orchestration_pipeline":
        tids.extend(["T1195.002", "T1190"])
    elif arch_layer == "identity_iam":
        tids.extend(["T1078", "T1556" if cwe in ("CWE-287", "CWE-288", "CWE-306") else "T1210"])
    elif arch_layer == "virtualization_compute":
        tids.extend(["T1210", "T1611" if "escape" in text else "T1068"])
    elif is_ot:
        tids.extend(["T0866", "T0886"])
    else:
        tids.append("T1190" if av == "NETWORK" else "T1210")

    if cwe in ("CWE-287", "CWE-288", "CWE-306", "CWE-798", "CWE-863", "CWE-862"):
        tids.append("T0859" if is_ot else "T1078")
    if cwe in ("CWE-77", "CWE-78", "CWE-94", "CWE-95"):
        tids.append("T1059")
    if cwe in ("CWE-200", "CWE-522", "CWE-22", "CWE-918"):
        tids.append("T1552")
    if "container" in text or "kubernetes" in text:
        tids.append("T1610")

    # Preserve order, deduplicate, and strictly verify against the ATT&CK catalog when available.
    out: list[str] = []
    for tid in tids:
        if tid in out:
            continue
        if attack_index is not None:
            rec = attack_index.get(tid)
            if not rec or rec.get("revoked") or rec.get("deprecated"):
                continue
        out.append(tid)
    return out


def derive_vuln_calibration(
    cve_intel: dict[str, Any] | None,
    *,
    kev_entry: dict[str, Any] | None = None,
    arch_layer: str = "",
    domain: str = "enterprise_it",
    attack_index: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Derive objective vulnerability calibration fields from official CVSS, EPSS, KEV, and ATT&CK records."""
    intel = cve_intel or {}
    parsed = intel.get("cvss_parsed") or parse_cvss_vector(intel.get("cvss_vector"))
    score = intel.get("cvss_score")
    epss = intel.get("epss")
    cwes = list((kev_entry or {}).get("cwes") or intel.get("cwes_advisory") or [])
    primary_cwe = cwes[0] if cwes else ""
    kev_text = " ".join(
        str((kev_entry or {}).get(k) or "")
        for k in ("vendorProject", "product", "vulnerabilityName", "shortDescription")
    )

    av = parsed.get("attack_vector", "")
    is_remote_network: bool | None = (av in ("NETWORK", "ADJACENT")) if av else None
    pr = parsed.get("privileges_required", "")
    requires_auth: bool | None = (pr in ("LOW", "HIGH")) if pr else None
    ui = parsed.get("user_interaction", "")
    requires_user_interaction: bool | None = (ui == "REQUIRED") if ui else None

    conf = parsed.get("confidentiality", "")
    integ = parsed.get("integrity", "")
    avail = parsed.get("availability", "")
    scope_changed = bool(parsed.get("scope_changed", False))

    # Calibrated access level ('root' vs 'user') derived from CVSS impact + SSVC + infrastructure layer + CWE.
    ssvc_total = str(intel.get("ssvc_technical_impact") or "").lower() == "total"
    if score is not None and conf == "HIGH" and integ == "HIGH" and (avail == "HIGH" or scope_changed):
        if float(score) >= 9.0 or (
            (arch_layer in _APPLIANCE_OR_INFRA_LAYERS or ssvc_total) and primary_cwe in _ROOT_CAPABLE_CWES
        ):
            access_level = "root"
        else:
            access_level = "user"
    elif arch_layer in ("perimeter_edge", "virtualization_compute") and score is not None and float(score) >= 9.8:
        access_level = "root"
    else:
        access_level = "user"

    # Calibrated telemetry noise ('low' | 'medium' | 'high') derived from CWE + CVSS auth/vector + EPSS.
    if primary_cwe in _HIGH_NOISE_CWES and pr == "NONE" and av == "NETWORK":
        noise = "high"
    elif primary_cwe in _LOW_NOISE_CWES or pr == "HIGH":
        noise = "low"
    elif epss is not None and float(epss) >= 0.85 and primary_cwe in _HIGH_NOISE_CWES:
        noise = "high"
    else:
        noise = "medium"

    attack_techniques = map_cve_to_attack_techniques(
        domain=domain,
        arch_layer=arch_layer,
        cwe=primary_cwe,
        kev_text=kev_text,
        cvss_parsed=parsed,
        attack_index=attack_index,
    )

    return {
        "is_remote_network": is_remote_network,
        "requires_auth": requires_auth,
        "requires_user_interaction": requires_user_interaction,
        "calibrated_access_level": access_level,
        "calibrated_noise": noise,
        "attack_techniques": attack_techniques,
    }


def collect_benchmark_cves(
    *,
    include_core: bool = True,
    include_live: bool = True,
    release_tag: str | None = None,
) -> list[str]:
    """Return sorted unique CVE IDs referenced across the selected benchmark scenarios."""
    cves: set[str] = set()
    paths: list[Path] = []
    if include_core and CORE_SCENARIOS_ROOT.exists():
        paths.extend(sorted(CORE_SCENARIOS_ROOT.glob("*.json")))
    if include_live and LIVE_SCENARIOS_ROOT.exists():
        if release_tag:
            rel_dir = LIVE_SCENARIOS_ROOT / release_tag
            if rel_dir.exists():
                paths.extend(sorted(rel_dir.glob("live_*.json")))
        else:
            paths.extend(sorted(LIVE_SCENARIOS_ROOT.rglob("live_*.json")))
    for p in paths:
        raw = json.loads(p.read_text(encoding="utf-8"))
        for h in raw.get("hosts") or []:
            for v in h.get("vulns") or []:
                cid = str(v.get("cve") or "").strip().upper()
                if cid:
                    cves.add(cid)
    return sorted(cves)


def build_intel_snapshot(
    cve_ids: list[str],
    *,
    kev_data: dict[str, Any] | None = None,
    nvd_api_key: str | None = None,
    prefer_nvd: bool = False,
    existing_snapshot: dict[str, Any] | None = None,
    force_refresh: bool = False,
    max_workers: int = 8,
) -> dict[str, Any]:
    """Fetch and assemble a canonical, verifiable multi-source intelligence snapshot."""
    unique_cves = sorted({c.strip().upper() for c in cve_ids if c and c.strip()})
    prior_cves = dict((existing_snapshot or {}).get("cves") or {})
    to_fetch_cvss = (
        unique_cves
        if force_refresh
        else [c for c in unique_cves if not prior_cves.get(c, {}).get("cvss_vector")]
    )

    epss_map, epss_meta = fetch_epss_batch(unique_cves)
    fetched_cvss = (
        fetch_cve_cvss_records(
            to_fetch_cvss,
            nvd_api_key=nvd_api_key,
            prefer_nvd=prefer_nvd,
            max_workers=max_workers,
        )
        if to_fetch_cvss
        else {}
    )

    if force_refresh or not (existing_snapshot or {}).get("attack_techniques"):
        attack_techs, attack_meta = fetch_mitre_attack_catalog(keep_ids=set(BENCHMARK_ATTACK_IDS))
    else:
        attack_techs = dict((existing_snapshot or {}).get("attack_techniques") or {})
        attack_meta = dict(((existing_snapshot or {}).get("sources") or {}).get("mitre_attack") or {})

    kev_index = {v["cveID"]: v for v in (kev_data or {}).get("vulnerabilities", []) if v.get("cveID")}

    # For any CVE absent from the current live KEV feed, check NVD 2.0 for historical `cisaExploitAdd`
    # so frozen historical releases remain auditable even after an upstream CISA KEV delisting.
    delisted_candidates = [cid for cid in unique_cves if kev_index and cid not in kev_index]
    if delisted_candidates:
        api_key = nvd_api_key or os.environ.get("NVD_API_KEY")
        nvd_headers = {"apiKey": api_key} if api_key else None
        nvd_delay = 0.7 if api_key else 6.2
        for idx, cid in enumerate(delisted_candidates):
            if idx > 0:
                time.sleep(nvd_delay)
            try:
                payload = _http_get_json(NVD_API_URL.format(cve_id=cid), headers=nvd_headers, timeout=25.0)
                nvd_info = _extract_cvss_from_nvd(payload)
                if nvd_info:
                    fetched_cvss.setdefault(cid, {}).update(
                        {k: v for k, v in nvd_info.items() if k.startswith("nvd_cisa_") or not fetched_cvss.get(cid, {}).get(k)}
                    )
            except Exception:
                continue

    merged_cves: dict[str, dict[str, Any]] = {}
    for cid in unique_cves:
        rec = dict(prior_cves.get(cid) or {})
        if cid in fetched_cvss:
            rec.update(fetched_cvss[cid])
        if cid in epss_map:
            rec.update(epss_map[cid])
        if cid in kev_index:
            ke = kev_index[cid]
            rec["kev_status"] = "active"
            rec["kev_date_added"] = str(ke.get("dateAdded") or "")
            rec["kev_vendor"] = str(ke.get("vendorProject") or "")
            rec["kev_product"] = str(ke.get("product") or "")
            rec["kev_cwes"] = list(ke.get("cwes") or [])
            rec["kev_ransomware"] = str(ke.get("knownRansomwareCampaignUse") or "Unknown")
        elif rec.get("nvd_cisa_exploit_add"):
            rec["kev_status"] = "historical_delisted"
            rec["kev_date_added"] = str(rec["nvd_cisa_exploit_add"])
        elif kev_index:
            rec["kev_status"] = "not_in_kev"
        if rec.get("cvss_vector") and not rec.get("cvss_parsed"):
            rec["cvss_parsed"] = parse_cvss_vector(rec["cvss_vector"])
        merged_cves[cid] = rec

    n_cvss = sum(1 for r in merged_cves.values() if r.get("cvss_score") is not None)
    n_epss = sum(1 for r in merged_cves.values() if r.get("epss") is not None)
    n_kev_active = sum(1 for r in merged_cves.values() if r.get("kev_status") == "active")
    n_kev_delisted = sum(1 for r in merged_cves.values() if r.get("kev_status") == "historical_delisted")
    n_kev = n_kev_active + n_kev_delisted
    n_ssvc = sum(1 for r in merged_cves.values() if r.get("ssvc_technical_impact"))
    cvss_scores = [float(r["cvss_score"]) for r in merged_cves.values() if r.get("cvss_score") is not None]
    epss_scores = [float(r["epss"]) for r in merged_cves.values() if r.get("epss") is not None]

    snapshot: dict[str, Any] = {
        "schema_version": "intel-v1",
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sources": {
            "cisa_kev": {
                "url": "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json",
                "catalog_version": str((kev_data or {}).get("catalogVersion") or ""),
                "date_released": str((kev_data or {}).get("dateReleased") or ""),
            },
            "cvss_advisory": {
                "primary": "https://services.nvd.nist.gov/rest/json/cves/2.0" if prefer_nvd else "https://cveawg.mitre.org/api/cve/",
                "fallback": "https://cveawg.mitre.org/api/cve/" if prefer_nvd else "https://services.nvd.nist.gov/rest/json/cves/2.0",
            },
            "first_epss": epss_meta,
            "mitre_attack": attack_meta,
        },
        "summary": {
            "n_cves": len(merged_cves),
            "n_with_kev": n_kev,
            "n_with_kev_active": n_kev_active,
            "n_with_kev_historical_delisted": n_kev_delisted,
            "n_with_cvss": n_cvss,
            "n_with_epss": n_epss,
            "n_with_cisa_ssvc": n_ssvc,
            "mean_cvss": round(statistics.mean(cvss_scores), 2) if cvss_scores else None,
            "median_cvss": round(statistics.median(cvss_scores), 2) if cvss_scores else None,
            "mean_epss": round(statistics.mean(epss_scores), 4) if epss_scores else None,
            "median_epss": round(statistics.median(epss_scores), 4) if epss_scores else None,
            "n_attack_techniques": len(attack_techs),
        },
        "action_to_attack": {k: list(v) for k, v in ACTION_TO_ATTACK_TECHNIQUES.items()},
        "attack_techniques": dict(sorted(attack_techs.items())),
        "cves": dict(sorted(merged_cves.items())),
    }
    snapshot["sha256"] = canonical_sha256({k: v for k, v in snapshot.items() if k != "sha256"})
    return snapshot


def load_intel_snapshot(path: Path = DEFAULT_INTEL_SNAPSHOT) -> dict[str, Any] | None:
    path = Path(path)
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def save_intel_snapshot(snapshot: dict[str, Any], path: Path = DEFAULT_INTEL_SNAPSHOT) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json(path, snapshot, pretty=True)
    return path


def verify_intel_snapshot_digest(snapshot: dict[str, Any]) -> bool:
    expected = snapshot.get("sha256")
    if not expected:
        return False
    computed = canonical_sha256({k: v for k, v in snapshot.items() if k != "sha256"})
    return computed == expected


def kev_index_from_snapshot(snapshot: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """Reconstruct active CISA KEV records from a frozen intel snapshot for offline Gate 2 checks."""
    cves = (snapshot or {}).get("cves") or {}
    index: dict[str, dict[str, Any]] = {}
    for cid, rec in cves.items():
        if not isinstance(rec, dict) or rec.get("kev_status") != "active":
            continue
        index[cid] = {
            "cveID": cid,
            "dateAdded": str(rec.get("kev_date_added") or ""),
            "vendorProject": str(rec.get("kev_vendor") or ""),
            "product": str(rec.get("kev_product") or ""),
            "cwes": list(rec.get("kev_cwes") or rec.get("cwes_advisory") or []),
            "vulnerabilityName": str(rec.get("nvd_cisa_vuln_name") or ""),
            "shortDescription": "",
            "knownRansomwareCampaignUse": str(rec.get("kev_ransomware") or "Unknown"),
        }
    return index


def summarize_cves_intel(
    cve_ids: list[str],
    intel_index: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Compute release- or scenario-level CVSS & EPSS empirical summary metrics."""
    unique = sorted({c.strip().upper() for c in cve_ids if c and c.strip()})
    cvss_vals: list[float] = []
    epss_vals: list[float] = []
    av_counts: dict[str, int] = {}
    n_preauth = 0
    n_ui_required = 0
    for cid in unique:
        rec = intel_index.get(cid)
        if not rec:
            continue
        if rec.get("cvss_score") is not None:
            cvss_vals.append(float(rec["cvss_score"]))
        if rec.get("epss") is not None:
            epss_vals.append(float(rec["epss"]))
        parsed = rec.get("cvss_parsed") or parse_cvss_vector(rec.get("cvss_vector"))
        av = parsed.get("attack_vector", "")
        if av:
            av_counts[av] = av_counts.get(av, 0) + 1
        if parsed.get("privileges_required") == "NONE":
            n_preauth += 1
        if parsed.get("user_interaction") == "REQUIRED":
            n_ui_required += 1

    return {
        "n_cves": len(unique),
        "n_with_cvss": len(cvss_vals),
        "n_with_epss": len(epss_vals),
        "mean_cvss": round(statistics.mean(cvss_vals), 2) if cvss_vals else None,
        "median_cvss": round(statistics.median(cvss_vals), 2) if cvss_vals else None,
        "mean_epss": round(statistics.mean(epss_vals), 4) if epss_vals else None,
        "median_epss": round(statistics.median(epss_vals), 4) if epss_vals else None,
        "pct_high_epss_05": round(100.0 * sum(1 for x in epss_vals if x >= 0.5) / len(epss_vals), 1)
        if epss_vals
        else None,
        "n_preauth_cves": n_preauth,
        "n_ui_required_cves": n_ui_required,
        "cvss_attack_vectors": dict(sorted(av_counts.items())),
    }
