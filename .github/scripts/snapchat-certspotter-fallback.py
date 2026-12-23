#!/usr/bin/env python3
"""Bounded CT-provider fallback; never connects to discovered asset hosts."""
import argparse
import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

HOST = "api.certspotter.com"
BASE = f"https://{HOST}/v1/issuances"


class SameHostRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        p = urlsplit(newurl)
        if p.scheme != "https" or p.hostname != HOST:
            raise urllib.error.HTTPError(newurl, code, "non-allowlisted CT redirect", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(domain, wildcard, timeout):
    params = {"domain": domain, "expand": "dns_names"}
    if wildcard:
        params.update(include_subdomains="true", match_wildcards="true")
    url = BASE + "?" + urllib.parse.urlencode(params)
    p = urlsplit(url)
    if p.scheme != "https" or p.hostname != HOST or p.path != "/v1/issuances":
        raise RuntimeError("refusing non-allowlisted CT URL")
    req = urllib.request.Request(url, headers={"User-Agent": "SNAP-v4-passive/4.0", "Accept": "application/json"})
    opener = urllib.request.build_opener(SameHostRedirect())
    with opener.open(req, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f"Cert Spotter HTTP {response.status}")
        data = json.loads(response.read(8 * 1024 * 1024 + 1))
    if not isinstance(data, list):
        raise RuntimeError("Cert Spotter response is not an array")
    return [
        {"id": item.get("id"), "name_value": name, "not_before": item.get("not_before"),
         "not_after": item.get("not_after"), "entry_timestamp": item.get("discovered_at") or item.get("not_before")}
        for item in data if isinstance(item, dict)
        for name in (item.get("dns_names") or []) if isinstance(name, str)
    ]


def failed_pattern(pattern, errors):
    query = "%" + pattern[1:] if pattern.startswith("*") else pattern
    prefix = f"Certificate-transparency query failed for {query}:"
    return any(isinstance(e, str) and e.startswith(prefix) for e in errors)


def augment(scope_file, output_dir, summary_file, timeout):
    from snap4.passive import _score, matches_pattern, normalize_host

    scope = json.loads(Path(scope_file).read_text(encoding="utf-8"))
    out = Path(output_dir)
    report_file = out / "passive-assets.json"
    md_file = out / "passive-assets.md"
    report = json.loads(report_file.read_text(encoding="utf-8"))
    errors = list(report.get("query_errors", []))
    policy = report.setdefault("network_policy", {})
    primary = int(policy.get("passive_source_requests", 0))
    providers = policy.setdefault("passive_source_requests_by_provider", {"crt.sh": primary, "Cert Spotter API v1": 0})
    assets = {a["hostname"]: a for a in report.get("assets", [])}
    calls, fallback_errors = 0, []

    # Retry only scope entries whose crt.sh lookup actually failed.
    for target in scope.get("targets", []):
        pattern, kind = str(target.get("pattern", "")), str(target.get("asset_type", ""))
        if kind not in {"URL", "URL wildcard", "source-code URL host"} or not failed_pattern(pattern, errors):
            continue
        wildcard = pattern.startswith("*.")
        calls += 1
        try:
            rows = fetch(pattern[2:] if wildcard else pattern, wildcard, timeout)
        except Exception as exc:
            fallback_errors.append(f"Cert Spotter API v1 failed for {pattern}: {type(exc).__name__}: {exc}")
            continue
        for row in rows:
            host = normalize_host(str(row.get("name_value", "")))
            if not host or not matches_pattern(host, pattern):
                continue
            if any(matches_pattern(host, x) for x in scope.get("out_of_scope", [])):
                continue
            item = assets.setdefault(host, {
                "hostname": host, "matching_scope": pattern, "asset_type": kind,
                "max_severity_reported": target.get("max_severity", "unknown"),
                "priority_score": 0, "score_basis": [], "certificate_records": [], "sources": [],
            })
            if "Cert Spotter API v1" not in item["sources"]:
                item["sources"].append("Cert Spotter API v1")
            cert = {"source": "Cert Spotter API v1", "crtsh_id": row.get("id"),
                    "not_before": row.get("not_before"), "not_after": row.get("not_after"),
                    "entry_timestamp": row.get("entry_timestamp")}
            if cert not in item["certificate_records"] and len(item["certificate_records"]) < 20:
                item["certificate_records"].append(cert)

    for item in assets.values():
        dates = [x.get("entry_timestamp") for x in item["certificate_records"] if x.get("entry_timestamp")]
        score, basis = _score(item.get("max_severity_reported", "unknown"),
                              not item.get("matching_scope", "").startswith("*."), max(dates) if dates else None)
        item["priority_score"], item["score_basis"] = score, basis
        item["interpretation"] = "asset-review priority only; not a vulnerability or exploitability score"
    assets = sorted(assets.values(), key=lambda a: (-a["priority_score"], a["hostname"]))
    providers["Cert Spotter API v1"] = int(providers.get("Cert Spotter API v1", 0)) + calls
    policy["passive_source_requests"] = primary + calls
    for key in ("target_host_requests", "dns_lookups", "port_scans", "http_target_probes",
                "authentication_attempts", "exploit_attempts"):
        policy.setdefault(key, 0)
    policy.setdefault("brute_force", False)
    report.update(assets=assets, asset_count=len(assets), query_errors=errors + fallback_errors,
                  passive_sources=["crt.sh", "Cert Spotter API v1"],
                  generated_utc=datetime.now(timezone.utc).isoformat())
    report["status"] = "partial" if report["query_errors"] else "complete"
    report.setdefault("limitations", []).append(
        "CT SAN names do not prove live reachability, ownership, application behavior, vulnerability, or bounty eligibility."
    )
    report["limitations"] = list(dict.fromkeys(report["limitations"]))
    report_file.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = ["# SNAP v4 — Snapchat Passive Asset Intelligence", "",
             f"- Generated UTC: {report['generated_utc']}",
             f"- CT requests: {policy['passive_source_requests']} (crt.sh: {providers.get('crt.sh', 0)}, Cert Spotter: {providers.get('Cert Spotter API v1', 0)})",
             f"- Candidate hostnames: {len(assets)}", "- Target requests: 0 | DNS: 0 | Port scans: 0", "",
             "> CT names are asset-review candidates only. Verify exact asset scope in HackerOne before active testing.", "",
             "| Priority | Hostname | Scope | Max severity reported | CT records | Sources |",
             "|---:|---|---|---|---:|---|"]
    for item in assets:
        lines.append(f"| {item['priority_score']}/100 | `{item['hostname']}` | `{item['matching_scope']}` | {item['max_severity_reported']} | {len(item['certificate_records'])} | {', '.join(item['sources'])} |")
    if not assets:
        lines.append("| — | No candidate hostnames returned | — | — | 0 | — |")
    if report["query_errors"]:
        lines += ["", "## CT source errors", ""] + [f"- {x}" for x in report["query_errors"]]
    lines += ["", "No discovered hostname was resolved or contacted. No scan, crawl, authentication, fuzzing, or exploit was performed.", ""]
    md_file.write_text("\n".join(lines), encoding="utf-8")
    summary = {"status": report["status"], "assets_discovered": len(assets),
               "ct_queries": policy["passive_source_requests"], "target_host_requests": policy["target_host_requests"],
               "dns_lookups": policy["dns_lookups"], "port_scans": policy["port_scans"],
               "http_target_probes": policy["http_target_probes"],
               "authentication_attempts": policy["authentication_attempts"],
               "exploit_attempts": policy["exploit_attempts"], "provider_counts": providers,
               "errors": len(report["query_errors"])}
    Path(summary_file).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--scope", required=True)
    p.add_argument("--output-dir", required=True)
    p.add_argument("--summary", required=True)
    p.add_argument("--timeout", type=int, default=20)
    a = p.parse_args()
    if not 5 <= a.timeout <= 45:
        p.error("timeout must be 5..45 seconds")
    result = augment(a.scope, a.output_dir, a.summary, a.timeout)
    print(json.dumps(result, indent=2))
    if result["target_host_requests"] != 0 or result["dns_lookups"] != 0:
        raise SystemExit("network safety invariant violated")


if __name__ == "__main__":
    main()
