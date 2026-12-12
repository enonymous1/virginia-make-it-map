"""Probe upstream data sources for new editions; never auto-commit.

Compares live source signals against the baselines recorded in
data/source_metadata.json. Every probe diffs against its recorded
baseline and any diff is an actionable finding: the EPI workbook
hash plus the next edition's file, the ALICE and HUD CKAN package
metadata (metadata_modified and resource id/name pairs), the next
ACS 5-year vintage's summary file, and the Virginia DOLI minimum
wage rate schedule parsed from its payment-of-wage page (plus
whether the rate the site displays is still the rate in force).
Current vintages and values are read from the metadata, never
hardcoded here, so a refresh only edits source_metadata.json.
Writes a markdown report; exit 0 = nothing changed, 2 = changes
found (workflow opens one tracking issue), 3 = probe failure.
Refresh steps are in docs/updating-data.md; figures are never
updated automatically.

Usage (single line, PowerShell-safe):
    python tools/check_updates.py [--output-md findings.md] [--offline]
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER_AGENT = "virginia-make-it-map data checker (github.com/enonymous1/virginia-make-it-map)"
CKAN_API = "https://data.virginia.gov/api/3/action/package_show?id="
MONTHS = {name: number for number, name in enumerate(
    ["January", "February", "March", "April", "May", "June", "July",
     "August", "September", "October", "November", "December"], start=1)}


@dataclass(frozen=True)
class Finding:
    text: str
    actionable: bool = False


def actionable_findings(findings: list[Finding]) -> list[Finding]:
    return [finding for finding in findings if finding.actionable]


def fetch(url: str, timeout: int = 60,
          headers: dict[str, str] | None = None) -> tuple[int, bytes]:
    """GET url, returning (status, body) even for HTTP errors.

    Probes need the status and body of error responses to tell
    "not published yet" (404, 401, or a WAF rejection page served
    with a success status) apart from a real file, so HTTP errors
    are data here, not exceptions. Transport failures still raise.
    """
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(65536)


def next_vintage_url(url: str, current_year: int) -> str:
    """The same source URL one vintage later (year appears in path
    and usually in the filename too; replace every occurrence)."""
    return url.replace(str(current_year), str(current_year + 1))


# --- EPI -------------------------------------------------------------

def probe_epi(metadata: dict, findings: list[Finding], fetcher=fetch) -> None:
    recorded = metadata.get("epi", {})
    url = recorded["url"]
    status, data = fetcher(url, timeout=180)
    if status != 200:
        raise RuntimeError(f"EPI workbook fetch returned HTTP {status}: {url}")
    digest = hashlib.sha256(data).hexdigest()
    if digest != recorded.get("upstream_sha256"):
        findings.append(Finding(
            f"EPI workbook changed: {len(data)} bytes, sha256 {digest[:12]}... "
            f"(recorded {recorded.get('upstream_bytes')} bytes, "
            f"{str(recorded.get('upstream_sha256'))[:12]}...). A new edition "
            "may be out; re-run the extract and review year-over-year moves "
            "over 15% before accepting (docs/updating-data.md).",
            actionable=True))
    else:
        findings.append(Finding(
            f"EPI workbook unchanged (sha256 {digest[:12]}..., "
            f"{len(data)} bytes)."))
    edition_year = recorded.get("edition_year")
    if not edition_year:
        findings.append(Finding(
            "EPI: no edition_year recorded in source_metadata.json, so the "
            "next edition cannot be probed; record the baseline.",
            actionable=True))
        return
    next_url = next_vintage_url(url, edition_year)
    status, head = fetcher(next_url, timeout=60,
                           headers={"Range": "bytes=0-3"})
    # Require the xlsx zip magic: a soft-404 or WAF page served with
    # a success status must not read as a published edition.
    if status in (200, 206) and head.startswith(b"PK"):
        findings.append(Finding(
            f"EPI {edition_year + 1} edition appears published at {next_url}; "
            "refresh epi_budgets.csv per docs/updating-data.md.",
            actionable=True))
    else:
        findings.append(Finding(
            f"EPI {edition_year + 1} edition not published yet "
            f"(probe of {next_url} returned HTTP {status})."))


# --- CKAN (ALICE, HUD) ----------------------------------------------

def ckan_baseline(result: dict) -> dict:
    return {
        "metadata_modified": result.get("metadata_modified"),
        "resources": [{"id": resource.get("id"), "name": resource.get("name")}
                      for resource in result.get("resources", [])],
    }


def diff_ckan(label: str, recorded: dict | None, live: dict) -> list[Finding]:
    if not recorded:
        return [Finding(
            f"{label}: no CKAN baseline recorded in source_metadata.json, "
            "so changes cannot be detected; record metadata_modified and "
            "resource id/name pairs.", actionable=True)]
    diffs = []
    if live["metadata_modified"] != recorded.get("metadata_modified"):
        diffs.append(
            f"metadata_modified {recorded.get('metadata_modified')} -> "
            f"{live['metadata_modified']}")
    recorded_resources = {r["id"]: r["name"]
                          for r in recorded.get("resources", [])}
    live_resources = {r["id"]: r["name"] for r in live["resources"]}
    for resource_id in sorted(live_resources.keys() - recorded_resources.keys()):
        diffs.append(f"resource added: {live_resources[resource_id]} "
                     f"({resource_id})")
    for resource_id in sorted(recorded_resources.keys() - live_resources.keys()):
        diffs.append(f"resource removed: {recorded_resources[resource_id]} "
                     f"({resource_id})")
    for resource_id in sorted(recorded_resources.keys() & live_resources.keys()):
        if recorded_resources[resource_id] != live_resources[resource_id]:
            diffs.append(f"resource renamed: {recorded_resources[resource_id]} "
                         f"-> {live_resources[resource_id]} ({resource_id})")
    if diffs:
        return [Finding(
            f"{label} CKAN package changed: " + "; ".join(diffs) +
            ". Verify whether the vintage advanced and refresh per "
            "docs/updating-data.md, then update the recorded baseline.",
            actionable=True)]
    return [Finding(
        f"{label} CKAN package unchanged (metadata_modified="
        f"{live['metadata_modified']}, {len(live['resources'])} resources).")]


def probe_ckan(entry: dict, label: str, findings: list[Finding],
               fetcher=fetch) -> None:
    baseline = entry.get("ckan") or {}
    dataset_id = baseline.get("dataset_id")
    if not dataset_id:
        findings.extend(diff_ckan(label, None, ckan_baseline({})))
        return
    status, body = fetcher(CKAN_API + dataset_id)
    if status != 200:
        raise RuntimeError(f"{label} CKAN fetch returned HTTP {status}")
    live = ckan_baseline(json.loads(body).get("result", {}))
    findings.extend(diff_ckan(label, baseline, live))


# --- ACS -------------------------------------------------------------

def classify_acs(listing_body: bytes, file_status: int,
                 file_body: bytes) -> str:
    """'published', 'staged', or 'not_published' for the next vintage.

    Status codes alone lie here: the Census WAF answers a request
    for a not-yet-published 5-year file with HTTP 206 and a
    "Request Rejected" HTML page (it does the same for vintages
    years away), and the missing 5YRData directory answers 401
    rather than 404. A real summary file starts with its pipe
    header, so that header is the publication signal; the data/
    directory listing naming 5YRData/ is the staging signal.
    """
    if file_status in (200, 206) and file_body.startswith(b"GEO_ID|"):
        return "published"
    if b"5YRData/" in listing_body:
        return "staged"
    return "not_published"


def probe_acs(metadata: dict, findings: list[Finding], fetcher=fetch) -> None:
    recorded = metadata.get("acs", {})
    vintage_year = recorded.get("vintage_year")
    if not vintage_year:
        findings.append(Finding(
            "ACS: no vintage_year recorded in source_metadata.json, so the "
            "next vintage cannot be probed; record the baseline.",
            actionable=True))
        return
    next_year = vintage_year + 1
    file_url = next_vintage_url(recorded["url"], vintage_year)
    listing_url = file_url.split("/5YRData/")[0] + "/"
    listing_status, listing_body = fetcher(listing_url, timeout=30)
    file_status, file_body = fetcher(
        file_url, timeout=30, headers={"Range": "bytes=0-99"})
    state = classify_acs(listing_body, file_status, file_body)
    if state == "published":
        findings.append(Finding(
            f"ACS {next_year} 5-year summary files are published at "
            f"{file_url}; refresh acs_context.csv per docs/updating-data.md.",
            actionable=True))
    elif state == "staged":
        findings.append(Finding(
            f"ACS {next_year} 5-year directory is listed at {listing_url} "
            f"but {file_url} is not readable yet (HTTP {file_status}); "
            "verify by hand whether the release has landed.",
            actionable=True))
    else:
        rejected = b"Request Rejected" in file_body
        findings.append(Finding(
            f"ACS {next_year} 5-year not published yet (data/ listing "
            f"HTTP {listing_status} with no 5YRData/ entry; summary file "
            f"HTTP {file_status}"
            + (", WAF rejection page, which is not a publication signal"
               if rejected else "")
            + ")."))


# --- Virginia minimum wage (DOLI) ------------------------------------

_WAGE_PATTERNS = [
    # "For the period of January 1, YYYY, until January 1, YYYY, the
    # established adjusted state hourly minimum wage is $X per hour."
    re.compile(r"period of ([A-Za-z]+) ([0-9]+), ([0-9]{4}), until "
               r"[A-Za-z]+ [0-9]+, [0-9]{4}, the established adjusted "
               r"state hourly minimum wage is [$]([0-9]+[.][0-9]{2}) "
               r"per hour"),
    # "Beginning January 1, YYYY, the Virginia minimum wage rate
    # shall increase to $X per hour." The full phrase matters: the
    # page also has "Beginning January 1, YYYY, farm laborers must
    # be paid..." followed later by the $2.13 tip-credit figure,
    # which a looser pattern captures as that year's rate.
    re.compile(r"Beginning ([A-Za-z]+) ([0-9]+), ([0-9]{4}), the "
               r"Virginia minimum wage rate shall increase to "
               r"[$]([0-9]+[.][0-9]{2}) per hour"),
]


def parse_wage_schedule(page: bytes) -> list[dict]:
    """Rate schedule [{effective_from, hourly}] from the DOLI page."""
    text = page.decode("utf-8", "replace")
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", text,
                  flags=re.S | re.I)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = " ".join(text.split())
    schedule = {}
    for pattern in _WAGE_PATTERNS:
        for month, day, year, rate in pattern.findall(text):
            if month in MONTHS:
                effective = date(int(year), MONTHS[month], int(day))
                schedule[effective.isoformat()] = float(rate)
    return [{"effective_from": effective, "hourly": schedule[effective]}
            for effective in sorted(schedule)]


def wage_findings(recorded: dict, live_schedule: list[dict],
                  today: date) -> list[Finding]:
    recorded_schedule = [
        {"effective_from": entry["effective_from"],
         "hourly": float(entry["hourly"])}
        for entry in recorded.get("schedule", [])]
    if not recorded_schedule:
        return [Finding(
            "Virginia minimum wage: no rate schedule recorded in "
            "source_metadata.json, so changes cannot be detected; "
            "record the baseline.", actionable=True)]
    findings = []
    if live_schedule != recorded_schedule:
        findings.append(Finding(
            "Virginia minimum wage schedule changed: recorded "
            + ", ".join(f"${e['hourly']:.2f} from {e['effective_from']}"
                        for e in recorded_schedule)
            + "; DOLI page now says "
            + ", ".join(f"${e['hourly']:.2f} from {e['effective_from']}"
                        for e in live_schedule)
            + ". Update the site and the recorded schedule per "
              "docs/updating-data.md.", actionable=True))
    in_force = [entry for entry in live_schedule
                if entry["effective_from"] <= today.isoformat()]
    displayed = recorded.get("displayed_hourly")
    if in_force and displayed is not None \
            and float(displayed) != in_force[-1]["hourly"]:
        findings.append(Finding(
            f"Virginia minimum wage in force is ${in_force[-1]['hourly']:.2f}"
            f"/hour (from {in_force[-1]['effective_from']}) but the site "
            f"displays ${float(displayed):.2f}/hour; update the headline "
            "rate and displayed_hourly per docs/updating-data.md.",
            actionable=True))
    if not findings:
        current = in_force[-1] if in_force else live_schedule[0]
        findings.append(Finding(
            f"Virginia minimum wage unchanged (${current['hourly']:.2f}/hour "
            f"from {current['effective_from']}; schedule matches the "
            "recorded baseline)."))
    return findings


def probe_doli(metadata: dict, findings: list[Finding], fetcher=fetch,
               today: date | None = None) -> None:
    recorded = metadata.get("minimum_wage", {})
    status, body = fetcher(recorded["url"], timeout=30)
    if status != 200:
        raise RuntimeError(
            f"DOLI payment-of-wage page returned HTTP {status}: "
            f"{recorded['url']}")
    live_schedule = parse_wage_schedule(body)
    if not live_schedule:
        raise RuntimeError(
            "no minimum-wage rates parsed from the DOLI page; its "
            "wording may have changed, verify the rate by hand")
    findings.extend(wage_findings(recorded, live_schedule,
                                  today or date.today()))


# --- driver ----------------------------------------------------------

CKAN_PROBES = [("alice_state", "ALICE state budgets"),
               ("alice_county_hardship", "ALICE county data"),
               ("hud", "HUD FMR")]


def probe_plan(metadata: dict) -> list[str]:
    epi_year = metadata.get("epi", {}).get("edition_year", "?")
    acs_year = metadata.get("acs", {}).get("vintage_year", "?")
    plan = [f"EPI workbook hash + {epi_year + 1 if isinstance(epi_year, int) else '?'}"
            " edition file"]
    plan += [f"{label} CKAN baseline diff" for _, label in CKAN_PROBES]
    plan += [f"ACS {acs_year + 1 if isinstance(acs_year, int) else '?'}"
             " 5-year summary file",
             "DOLI minimum-wage schedule + displayed rate"]
    return plan


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-md", type=Path, default=None)
    parser.add_argument("--offline", action="store_true",
                        help="print the probe plan without network access")
    args = parser.parse_args(argv)
    metadata = json.loads(
        (ROOT / "data" / "source_metadata.json").read_text(encoding="utf-8"))
    if args.offline:
        print("probes: " + "; ".join(probe_plan(metadata)))
        return 0
    findings: list[Finding] = []
    failures: list[str] = []
    probes = [("EPI", lambda: probe_epi(metadata, findings))]
    probes += [(label, lambda key=key, label=label: probe_ckan(
        metadata.get(key, {}), label, findings))
        for key, label in CKAN_PROBES]
    probes += [("ACS", lambda: probe_acs(metadata, findings)),
               ("DOLI", lambda: probe_doli(metadata, findings))]
    for name, probe in probes:
        try:
            probe()
        except Exception as exc:  # noqa: BLE001 - report, never crash silent
            failures.append(f"{name} probe failed: {exc}")
    actionable = actionable_findings(findings)
    lines = ["# Data update check", ""]
    if actionable:
        lines += ["## Changes detected", ""] + \
            [f"- {finding.text}" for finding in actionable] + [""]
    lines += ["## Probe results", ""] + \
        [f"- {finding.text}" for finding in findings]
    if failures:
        lines += ["", "## Probe failures (verify by hand)", ""] + \
            [f"- {failure}" for failure in failures]
    lines += ["", "Refresh runbook: docs/updating-data.md. "
              "This checker never edits data."]
    report = "\n".join(lines) + "\n"
    if args.output_md:
        args.output_md.write_text(report, encoding="utf-8")
    print(report)
    if actionable:
        return 2
    if failures:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
