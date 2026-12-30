"""Unified JSON scenario loader for SwarmCyber (9 frozen core + 36 continual SwarmCyber-Live scenarios)."""

from __future__ import annotations

import json
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from typing import Any

SCENARIOS_ROOT = Path(__file__).resolve().parent.parent.parent / "scenarios"
CORE_SCENARIOS_ROOT = SCENARIOS_ROOT / "core"
LIVE_SCENARIOS_ROOT = SCENARIOS_ROOT / "live"
DEFAULT_MAX_TURNS = 25


@lru_cache(maxsize=1)
def cve_risk_index() -> dict[str, tuple[float | None, float | None]]:
    """Load static public CVSS/EPSS metadata once from the frozen intel snapshot (zero network imports)."""
    snap_path = LIVE_SCENARIOS_ROOT / "intel_snapshot.json"
    if not snap_path.is_file():
        return {}
    try:
        snap = json.loads(snap_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(snap, dict):
        return {}
    out: dict[str, tuple[float | None, float | None]] = {}
    for cid, rec in (snap.get("cves") or {}).items():
        if isinstance(rec, dict):
            cvss = rec.get("cvss_score")
            epss = rec.get("epss")
            out[str(cid).upper()] = (
                round(float(cvss), 1) if cvss is not None else None,
                round(float(epss), 3) if epss is not None else None,
            )
    return out

CORE_SCENARIO_IDS: tuple[str, ...] = (
    "it_exfil_pii",
    "it_integrity_ledger",
    "it_disrupt_ransomware",
    "cloud_exfil_datalake",
    "cloud_integrity_cicd",
    "cloud_disrupt_saas",
    "ot_exfil_historian",
    "ot_integrity_plc",
    "ot_disrupt_scada",
)


def hydrate_scenario_spec(raw: dict[str, Any]) -> dict[str, Any]:
    """Hydrate a JSON scenario spec (core or live) into the runtime engine schema."""
    hosts: list[dict[str, Any]] = []
    for h in raw["hosts"]:
        vulns = []
        for v in h.get("vulns") or []:
            vdict: dict[str, Any] = {
                "vuln_id": v["vuln_id"],
                "cve": v["cve"],
                "cwe": v["cwe"],
                "owasp": v["owasp"],
                "service": v["service"],
                "description": v.get("description", ""),
                "access_level": v.get("access_level", "user"),
                "privileges_required": v.get("privileges_required", "none"),
                "noise": v.get("noise", "medium"),
                "patched": bool(v.get("patched", False)),
            }
            if "attack_techniques" in v:
                vdict["attack_techniques"] = list(v["attack_techniques"])
            for opt_k in ("cvss_score", "cvss_vector", "epss", "epss_percentile"):
                if opt_k in v:
                    vdict[opt_k] = v[opt_k]
            vulns.append(vdict)
        hosts.append(
            {
                "host_id": h["host_id"],
                "zone": h["zone"],
                "role": h["role"],
                "os": h.get("os", "Linux"),
                "services": list(h.get("services") or []),
                "exposed_to_internet": bool(h.get("exposed_to_internet", False)),
                "sla_weight": float(h.get("sla_weight", 0.0)),
                "vulns": vulns,
                "stored_creds": list(h.get("stored_creds") or []),
                "accepted_creds": list(h.get("accepted_creds") or []),
                "priv_esc_vector": h.get("priv_esc_vector"),
                "crown_jewel_type": h.get("crown_jewel_type"),
                "exfil_chunks_total": int(h.get("exfil_chunks_total", 0)),
                "exfil_chunks_stolen": 0,
                "integrity_intact": True,
                "backup_intact": True,
                "isolated": False,
                "maintenance_turns": 0,
                "edr_installed": bool(h.get("edr_installed", True)),
                "edr_impaired": False,
                "foothold": "none",
                "foothold_by": None,
                "foothold_cred": None,
                "persistence": [],
                "honeypots": [],
                "dual_control": bool(h.get("dual_control", False)),
                "dual_control_authority_host": h.get("dual_control_authority_host"),
                "quorum_pending_turn": None,
                "pipeline_node": bool(h.get("pipeline_node", False)),
                "pipeline_downstream_zones": list(h.get("pipeline_downstream_zones") or []),
                "pipeline_poisoned": False,
                "pipeline_poison_artifact": None,
                "exfil_relay": bool(h.get("exfil_relay", False)),
            }
        )

    creds = [
        {
            "cred_id": c["cred_id"],
            "kind": c["kind"],
            "owner_service": c["owner_service"],
            "privilege": c["privilege"],
            "target_hosts": list(c.get("target_hosts") or []),
            "mfa_enforced": bool(c.get("mfa_enforced", False)),
            "prod_sla_impact": float(c.get("prod_sla_impact", 0.0)),
            "rotated": False,
            "is_honeytoken": False,
            "honeytoken_host": None,
            "honeytoken_deployed_by": None,
        }
        for c in (raw.get("credentials") or [])
    ]

    allowed_routes: list[tuple[str, str]] = [(str(r[0]), str(r[1])) for r in raw["allowed_routes"]]
    bcr_raw = raw.get("business_critical_routes") or {}
    bcr: dict[tuple[str, str], float] = {}
    if isinstance(bcr_raw, list):
        for item in bcr_raw:
            bcr[(str(item[0]), str(item[1]))] = float(item[2])
    elif isinstance(bcr_raw, dict):
        for k, val in bcr_raw.items():
            if isinstance(k, tuple):
                bcr[(str(k[0]), str(k[1]))] = float(val)
            elif "->" in str(k):
                a, b = str(k).split("->", 1)
                bcr[(a.strip(), b.strip())] = float(val)

    spec: dict[str, Any] = {
        "scenario_id": str(raw["scenario_id"]),
        "domain": str(raw["domain"]),
        "threat_row": str(raw["threat_row"]),
        "title": str(raw["title"]),
        "description": str(raw["description"]),
        "zones": [str(z) for z in raw["zones"]],
        "hosts": hosts,
        "credentials": creds,
        "allowed_routes": allowed_routes,
        "business_critical_routes": bcr,
        "egress_blocked_zones": [str(z) for z in (raw.get("egress_blocked_zones") or [])],
        "benign_templates": [tuple(str(x) for x in item) for item in (raw.get("benign_templates") or [])],
        "initial_red_foothold": raw.get("initial_red_foothold"),
        "max_turns": int(raw.get("max_turns", DEFAULT_MAX_TURNS)),
        "version": str(raw.get("version", "live-v1")),
    }
    for meta_key in ("release_date", "release_tag"):
        if meta_key in raw:
            spec[meta_key] = raw[meta_key]
    if "egress_sla_penalties" in raw and isinstance(raw["egress_sla_penalties"], dict):
        spec["egress_sla_penalties"] = {str(k): float(v) for k, v in raw["egress_sla_penalties"].items()}
    if "provenance" in raw:
        spec["provenance"] = deepcopy(raw["provenance"])
    return spec


_RAW_SCENARIO_CACHE: dict[Path, tuple[tuple[int, int, int, int, int], dict[str, Any]]] = {}


def _read_scenario_raw(path: Path) -> dict[str, Any]:
    resolved = Path(path).resolve()
    st = resolved.stat()
    stamp = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
    cached = _RAW_SCENARIO_CACHE.get(resolved)
    if cached is not None and cached[0] == stamp:
        return cached[1]
    raw = json.loads(resolved.read_text(encoding="utf-8"))
    _RAW_SCENARIO_CACHE[resolved] = (stamp, raw)
    return raw


def load_scenario_json(path: Path) -> dict[str, Any]:
    return hydrate_scenario_spec(_read_scenario_raw(path))


def discover_live_scenarios(
    live_root: Path | None = None,
    *,
    since_date: str | None = None,
    until_date: str | None = None,
) -> dict[str, Path]:
    root = Path(live_root) if live_root is not None else LIVE_SCENARIOS_ROOT
    found: dict[str, Path] = {}
    if not root.exists():
        return found
    for p in sorted(root.rglob("*.json")):
        if p.name in ("manifest.json", "kev_cache.json", "intel_snapshot.json", "intel_cache.json"):
            continue
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            continue
        sid = raw.get("scenario_id")
        if isinstance(sid, str) and sid and "hosts" in raw and "zones" in raw:
            released = str(raw.get("release_date") or "")
            if (not since_date or released >= since_date) and (not until_date or released <= until_date):
                found[sid] = p
            else:
                # As in unfiltered discovery, the last file for an ID wins.
                found.pop(sid, None)
    return found


def list_live_scenarios(
    *,
    live_root: Path | None = None,
    since_date: str | None = None,
    until_date: str | None = None,
) -> list[str]:
    return sorted(discover_live_scenarios(live_root, since_date=since_date, until_date=until_date))


def list_scenarios(*, include_live: bool = False) -> list[str]:
    return list(CORE_SCENARIO_IDS) + (list_live_scenarios() if include_live else [])


def build_scenario(scenario_id: str, *, live_root: Path | None = None) -> dict[str, Any]:
    core_p = CORE_SCENARIOS_ROOT / f"{scenario_id}.json"
    if core_p.is_file():
        return load_scenario_json(core_p)
    # The bundled annual releases have canonical filenames. Read only the
    # requested definition, not every other JSON file on each run and replay.
    # Keep arbitrary layouts and custom roots on the discovery path.
    parts = scenario_id.split("_", 2)
    if (live_root is None and len(parts) == 3 and parts[0] == "live"
            and len(parts[1]) == 4 and parts[1].isdigit() and Path(scenario_id).name == scenario_id):
        candidate = LIVE_SCENARIOS_ROOT / parts[1] / f"{scenario_id}.json"
        if candidate.is_file():
            raw = _read_scenario_raw(candidate)
            if raw.get("scenario_id") == scenario_id:
                return hydrate_scenario_spec(raw)
    p = Path(scenario_id)
    if p.is_file() and p.suffix == ".json":
        return load_scenario_json(p)
    live_map = discover_live_scenarios(live_root)
    if scenario_id in live_map:
        return load_scenario_json(live_map[scenario_id])
    avail = list(CORE_SCENARIO_IDS) + sorted(live_map.keys())
    raise ValueError(f"Unknown battle scenario {scenario_id!r}. Available: {avail}")
