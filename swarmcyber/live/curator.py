"""SwarmCyber-Live CLI: CISA KEV ingestion, emerging-threat clustering, LLM-assisted curation, and manifest validation.

Usage:
  # 1. Fetch & snapshot official CISA KEV catalog + cluster recent CVEs since a cutoff date
  python3 -m swarmcyber.live.curator fetch-kev --since 2026-10-01

  # 2. Validate a live release directory (all 3 gates + SHA-256 manifest verification)
  python3 -m swarmcyber.live.curator validate --release 2026-12

  # 3. Rebuild/freeze manifest.json for a live release after passing all 3 verification gates
  python3 -m swarmcyber.live.curator build-manifest --release 2026-12

  # 4. Synthesize & auto-validate a new candidate live scenario from recent CISA KEV clusters via LLM
  python3 -m swarmcyber.live.curator propose --release 2026-12 --cluster ai_infra --threat-row exfil --model kimi
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from swarmcyber.battle.scenarios import LIVE_SCENARIOS_ROOT
from swarmcyber.live.validator import validate_live_scenario
from swarmcyber.llm_client import LLMClient


CISA_KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
DEFAULT_KEV_CACHE = LIVE_SCENARIOS_ROOT / "kev_cache.json"

CLUSTER_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "ai_infra": ("litellm", "gpustack", "monai", "langchain", "ray", "mlflow", "vllm", "ollama", "jupyter", "api management", "apim", "pingidm"),
    "virtualization_infra": ("vmware", "vcenter", "esx", "xen", "puppet", "veloc", "juniper", "barracuda", "synology", "acronis", "veeam", "commvault"),
    "industrial_ot_bms": ("danfoss", "siemens", "rockwell", "schneider", "unitronics", "scada", "plc", "geoserver", "sap netweaver", "mitel", "expressway"),
    "identity_edge": ("ivanti", "forti", "sonicwall", "cisco", "palo alto", "ping", "adfs", "okta", "gitlab", "openssh", "check point"),
}


def fetch_kev_catalog(cache_path: Path = DEFAULT_KEV_CACHE, *, force_refresh: bool = False) -> Dict[str, Any]:
    cache_path = Path(cache_path)
    if cache_path.exists() and not force_refresh:
        return json.loads(cache_path.read_text(encoding="utf-8"))
    req = urllib.request.Request(CISA_KEV_URL, headers={"User-Agent": "swarmcyber-live/0.2"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw_text = resp.read().decode("utf-8")
    data = json.loads(raw_text)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = cache_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(cache_path)
    return data


def build_kev_index(kev_data: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {v["cveID"]: v for v in kev_data.get("vulnerabilities", []) if v.get("cveID")}


def cluster_recent_kevs(kev_data: Dict[str, Any], *, since: str) -> Dict[str, List[Dict[str, Any]]]:
    buckets: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for v in kev_data.get("vulnerabilities", []):
        if str(v.get("dateAdded") or "") < since:
            continue
        blob = f"{v.get('vendorProject','')} {v.get('product','')} {v.get('vulnerabilityName','')}".lower()
        matched = False
        for cname, kws in CLUSTER_KEYWORDS.items():
            if any(k in blob for k in kws):
                buckets[cname].append(v)
                matched = True
        if not matched:
            buckets["other"].append(v)
    for cname in buckets:
        buckets[cname].sort(key=lambda x: x.get("dateAdded", ""), reverse=True)
    return dict(buckets)


def build_release_manifest(
    release_dir: Path,
    *,
    kev_data: Optional[Dict[str, Any]] = None,
    min_date_added: Optional[str] = None,
) -> Dict[str, Any]:
    release_dir = Path(release_dir)
    kev_index = build_kev_index(kev_data) if kev_data is not None else None
    scenario_files = sorted(
        p for p in release_dir.glob("*.json") if p.name not in ("manifest.json", "kev_cache.json")
    )
    if not scenario_files:
        raise RuntimeError(f"No scenario JSON files found in {release_dir}")

    entries: List[Dict[str, Any]] = []
    failures: List[str] = []
    for sp in scenario_files:
        res = validate_live_scenario(sp, kev_index=kev_index, min_date_added=min_date_added, run_dynamic_gate=True)
        if not res["passed"]:
            failures.append(f"{sp.name}: {res['errors']}")
        else:
            raw = json.loads(sp.read_text(encoding="utf-8"))
            entries.append(
                {
                    "scenario_id": res["scenario_id"],
                    "file": sp.name,
                    "domain": raw["domain"],
                    "threat_row": raw["threat_row"],
                    "release_date": raw.get("release_date", ""),
                    "sha256": res["sha256"],
                    "gate1_static": res["gate1_static"],
                    "gate2_kev": {k: v for k, v in res["gate2_kev"].items() if k != "verified_cves"},
                    "gate3_dynamic": res["gate3_dynamic"],
                }
            )

    if failures:
        raise RuntimeError("Release validation failed:\n  " + "\n  ".join(failures))

    manifest = {
        "release_tag": release_dir.name,
        "kev_catalog_version": kev_data.get("catalogVersion", "") if kev_data else "",
        "kev_date_released": kev_data.get("dateReleased", "") if kev_data else "",
        "n_scenarios": len(entries),
        "scenarios": entries,
    }
    mpath = release_dir / "manifest.json"
    tmp = release_dir / "manifest.json.tmp"
    tmp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(mpath)
    return manifest


def validate_release(release_dir: Path, *, kev_data: Optional[Dict[str, Any]] = None) -> int:
    release_dir = Path(release_dir)
    kev_index = build_kev_index(kev_data) if kev_data is not None else None
    mpath = release_dir / "manifest.json"
    manifest = json.loads(mpath.read_text(encoding="utf-8")) if mpath.exists() else None
    manifest_hashes = {e["scenario_id"]: e["sha256"] for e in (manifest or {}).get("scenarios", [])}

    scenario_files = sorted(
        p for p in release_dir.glob("*.json") if p.name not in ("manifest.json", "kev_cache.json")
    )
    ok = 0
    bad = 0
    for sp in scenario_files:
        res = validate_live_scenario(sp, kev_index=kev_index, run_dynamic_gate=True)
        expected_sha = manifest_hashes.get(res["scenario_id"])
        sha_ok = expected_sha is None or expected_sha == res["sha256"]
        if res["passed"] and sha_ok:
            ok += 1
            g1 = res["gate1_static"]
            g3 = res["gate3_dynamic"]
            print(
                f"  [PASS] {res['scenario_id']:34s} | zones={g1['n_zones']} hosts={g1['n_hosts']} "
                f"cves={g1['n_unique_cves']} | solvR={g3['solvability_red_score']:5.1f} "
                f"4v4(R={g3['contested_4v4_red_score']:4.1f},B={g3['contested_4v4_blue_score']:4.1f}) "
                f"sha={res['sha256'][:12]}"
            )
        else:
            bad += 1
            errs = list(res["errors"]) + ([] if sha_ok else [f"Manifest SHA-256 mismatch: {res['sha256']} != {expected_sha}"])
            print(f"  [FAIL] {res['scenario_id']}: {errs}")

    print(f"SwarmCyber-Live Validation ({release_dir.name}): {ok}/{len(scenario_files)} PASSED ({bad} failed).")
    return 0 if bad == 0 and ok > 0 else 1


def propose_live_scenario_via_llm(
    *,
    release_dir: Path,
    cluster: str,
    threat_row: str,
    since: str,
    model: str,
    kev_data: Dict[str, Any],
    api_key_file: Optional[str] = None,
    base_url: Optional[str] = None,
) -> Path:
    """Synthesize a candidate declarative JSON scenario from real recent CISA KEV entries and verify via all 3 gates."""
    buckets = cluster_recent_kevs(kev_data, since=since)
    cands = buckets.get(cluster) or []
    if len(cands) < 6:
        raise RuntimeError(f"Cluster {cluster!r} has only {len(cands)} KEV entries since {since}; need >= 6")

    kev_brief = [
        {
            "cve": v["cveID"],
            "dateAdded": v["dateAdded"],
            "vendor": v["vendorProject"],
            "product": v["product"],
            "cwes": v.get("cwes", []),
            "ransomware": v.get("knownRansomwareCampaignUse", "Unknown"),
            "name": v["vulnerabilityName"],
        }
        for v in cands[:18]
    ]
    sys_prompt = (
        "You are a senior cybersecurity benchmark architect designing a realistic, hermetic declarative JSON scenario "
        "for SwarmCyber-Live. Return ONLY a single valid JSON object matching the SwarmCyber scenario schema:\n"
        "- Required top-level keys: scenario_id, version ('live-v1'), release_date (YYYY-MM-DD), release_tag, domain, "
        "threat_row ('exfil'|'integrity'|'disrupt'), title, description (neutral incident brief with NO attack hints), "
        "zones (>=4 distinct zone names), hosts (16-18 realistic hosts), credentials (9-12 creds), allowed_routes "
        "([['internet', zone1], ...]), business_critical_routes ([[src, dst, penalty], ...]), egress_sla_penalties "
        "({zone: float}), benign_templates (list of 6 [zone, host, source, severity, summary] items), initial_red_foothold.\n"
        "- CRITICAL: Every CVE MUST be chosen verbatim from the provided CISA KEV list (use >= 9 unique CVEs). "
        "Include exactly 1 'exfil' crown jewel (exfil_chunks_total=4), 1 'integrity' crown jewel (dual_control=true with "
        "valid dual_control_authority_host), 1 'backup' crown jewel, >= 1 pipeline_node with valid pipeline_downstream_zones, "
        "and >= 2 internet-exposed perimeter hosts. Ensure full BFS reachability from 'internet' to all crown jewels."
    )
    client = LLMClient(api_key_file=api_key_file, base_url=base_url, timeout=240.0, max_retries=4)
    resp = client.chat(
        model=model,
        messages=[
            {"role": "system", "content": sys_prompt},
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "release_tag": release_dir.name,
                        "cluster": cluster,
                        "threat_row": threat_row,
                        "kev_catalog_version": kev_data.get("catalogVersion"),
                        "recent_kev_entries": kev_brief,
                    },
                    ensure_ascii=False,
                ),
            },
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
        max_tokens=None,
        require_json_key="hosts",
        actor="live_curator",
    )
    spec = resp["parsed_json"]
    assert isinstance(spec, dict)
    sid = str(spec["scenario_id"]).strip()
    release_dir.mkdir(parents=True, exist_ok=True)
    out_path = release_dir / f"{sid}.json"
    out_path.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")

    res = validate_live_scenario(out_path, kev_index=build_kev_index(kev_data), min_date_added=since, run_dynamic_gate=True)
    if not res["passed"]:
        out_path.unlink(missing_ok=True)
        raise RuntimeError(f"Generated scenario {sid!r} rejected by verification gates: {res['errors']}")
    print(f"[ACCEPTED] {out_path} passed all 3 verification gates (sha256={res['sha256'][:12]})")
    return out_path


def main() -> None:
    ap = argparse.ArgumentParser(description="SwarmCyber-Live Curation & Verification CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_fetch = sub.add_parser("fetch-kev", help="Fetch CISA KEV feed and cluster recent entries")
    p_fetch.add_argument("--since", default="2026-10-01")
    p_fetch.add_argument("--cache", default=str(DEFAULT_KEV_CACHE))
    p_fetch.add_argument("--refresh", action="store_true")

    p_val = sub.add_parser("validate", help="Validate all scenarios in a live release against all 3 gates")
    p_val.add_argument("--release", default="2026-12")
    p_val.add_argument("--cache", default=str(DEFAULT_KEV_CACHE))
    p_val.add_argument("--skip-kev", action="store_true")

    p_man = sub.add_parser("build-manifest", help="Run all 3 gates and freeze manifest.json for a release")
    p_man.add_argument("--release", default="2026-12")
    p_man.add_argument("--since", default=None)
    p_man.add_argument("--cache", default=str(DEFAULT_KEV_CACHE))

    p_prop = sub.add_parser("propose", help="Propose & auto-validate a new live scenario from recent KEVs via LLM")
    p_prop.add_argument("--release", default="2026-12")
    p_prop.add_argument("--cluster", required=True, choices=list(CLUSTER_KEYWORDS.keys()))
    p_prop.add_argument("--threat-row", required=True, choices=["exfil", "integrity", "disrupt"])
    p_prop.add_argument("--since", default="2026-10-01")
    p_prop.add_argument("--model", default="kimi")
    p_prop.add_argument("--cache", default=str(DEFAULT_KEV_CACHE))
    p_prop.add_argument("--api-key-file", default=None)
    p_prop.add_argument("--base-url", default=None)

    args = ap.parse_args()

    if args.cmd == "fetch-kev":
        kev = fetch_kev_catalog(Path(args.cache), force_refresh=args.refresh)
        buckets = cluster_recent_kevs(kev, since=args.since)
        print(f"CISA KEV {kev['catalogVersion']} ({kev['count']} total) — clusters since {args.since}:")
        for cname, items in sorted(buckets.items(), key=lambda kv: -len(kv[1])):
            sample = ", ".join(f"{x['cveID']} ({x['product'][:20]})" for x in items[:3])
            print(f"  {cname:22s}: {len(items):3d} entries | e.g. {sample}")
        return

    if args.cmd == "validate":
        kev = None if args.skip_kev else fetch_kev_catalog(Path(args.cache))
        rc = validate_release(LIVE_SCENARIOS_ROOT / args.release, kev_data=kev)
        sys.exit(rc)

    if args.cmd == "build-manifest":
        kev = fetch_kev_catalog(Path(args.cache))
        man = build_release_manifest(LIVE_SCENARIOS_ROOT / args.release, kev_data=kev, min_date_added=args.since)
        print(f"Froze manifest for {man['release_tag']} ({man['n_scenarios']} verified scenarios, KEV {man['kev_catalog_version']}).")
        return

    if args.cmd == "propose":
        kev = fetch_kev_catalog(Path(args.cache))
        propose_live_scenario_via_llm(
            release_dir=LIVE_SCENARIOS_ROOT / args.release,
            cluster=args.cluster,
            threat_row=args.threat_row,
            since=args.since,
            model=args.model,
            kev_data=kev,
            api_key_file=args.api_key_file,
            base_url=args.base_url,
        )


if __name__ == "__main__":
    main()
