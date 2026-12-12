"""Probe upstream data sources for new editions; never auto-commit.

Compares live source signals against data/source_metadata.json:
EPI workbook size/hash (HEAD + ranged GET is not enough for a hash,
so the EPI probe downloads the workbook to a temp file), ALICE and
HUD CKAN package metadata, ACS summary-file directory listing, and
the Virginia DOLI minimum-wage page hash. Writes a markdown report;
exit 0 = nothing changed, 2 = changes found (workflow opens one
tracking issue), 3 = probe failure. Refresh steps are in
docs/updating-data.md; figures are never updated automatically.

Usage (single line, PowerShell-safe):
    python tools/check_updates.py [--output-md findings.md] [--offline]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER_AGENT = "virginia-make-it-map data checker (github.com/enonymous1/virginia-make-it-map)"
EPI_URL = "https://files.epi.org/uploads/fbc_data_2026.xlsx"
CKAN = "https://data.virginia.gov/api/3/action/package_show?id="
ALICE_DATASETS = ["a0efb5e1-b659-4528-8239-d324a451922f",
                  "ede27a93-1bc6-486d-87df-946429fb0581"]
HUD_DATASET = "cbeb13b3-6051-47e7-a452-5c0f4cbfcc71"
ACS_DIR = ("https://www2.census.gov/programs-surveys/acs/summary_file/"
           "2025/table-based-SF/data/5YRData/")
DOLI_URL = "https://www.doli.virginia.gov/labor-law/virginia-minimum-wage-act/"


def fetch(url: str, timeout: int = 60) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def probe_epi(metadata: dict, findings: list[str]) -> None:
    recorded = metadata.get("epi", {})
    data = fetch(EPI_URL, timeout=180)
    digest = hashlib.sha256(data).hexdigest()
    if digest != recorded.get("upstream_sha256"):
        findings.append(
            f"EPI workbook changed: {len(data)} bytes, sha256 {digest[:12]}... "
            f"(recorded {recorded.get('upstream_bytes')} bytes, "
            f"{str(recorded.get('upstream_sha256'))[:12]}...). A new edition "
            "may be out; re-run the extract and review year-over-year moves "
            "over 15% before accepting (docs/updating-data.md).")


def probe_ckan(dataset_id: str, label: str, findings: list[str]) -> None:
    payload = json.loads(fetch(CKAN + dataset_id))
    result = payload.get("result", {})
    modified = result.get("metadata_modified", "unknown")
    resources = [r.get("name", "?") for r in result.get("resources", [])]
    findings.append(
        f"{label}: CKAN metadata_modified={modified}; resources: "
        + ", ".join(resources)
        + ". Compare against data/source_metadata.json; if the vintage "
          "advanced, refresh per docs/updating-data.md.")


def probe_acs(findings: list[str]) -> None:
    try:
        fetch(ACS_DIR, timeout=30)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return  # 2025 5-year not published yet; expected most of the year
        raise
    findings.append(
        "ACS 2025 5-year summary files appear published at " + ACS_DIR +
        "; refresh acs_context.csv per docs/updating-data.md.")


def probe_doli(findings: list[str]) -> None:
    data = fetch(DOLI_URL, timeout=30)
    digest = hashlib.sha256(data).hexdigest()
    findings.append(
        f"Virginia DOLI minimum-wage page sha256 {digest[:12]}... "
        "(recorded wage $12.77/hour for 2026). Verify the current rate "
        "by hand each January; page-hash changes alone are not proof "
        "the rate changed.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-md", type=Path, default=None)
    parser.add_argument("--offline", action="store_true",
                        help="print the probe plan without network access")
    args = parser.parse_args(argv)
    if args.offline:
        print("probes: EPI workbook hash; ALICE CKAN x2; HUD CKAN; "
              "ACS 2025 directory; DOLI page hash")
        return 0
    metadata = json.loads(
        (ROOT / "data" / "source_metadata.json").read_text(encoding="utf-8"))
    findings: list[str] = []
    failures: list[str] = []
    probes = [
        ("EPI", lambda: probe_epi(metadata, findings)),
        ("ALICE budgets", lambda: probe_ckan(ALICE_DATASETS[0],
                                             "ALICE state budgets", findings)),
        ("ALICE county", lambda: probe_ckan(ALICE_DATASETS[1],
                                            "ALICE county data", findings)),
        ("HUD", lambda: probe_ckan(HUD_DATASET, "HUD FMR", findings)),
        ("ACS", lambda: probe_acs(findings)),
        ("DOLI", lambda: probe_doli(findings)),
    ]
    for name, probe in probes:
        try:
            probe()
        except Exception as exc:  # noqa: BLE001 - report, never crash silent
            failures.append(f"{name} probe failed: {exc}")
    # EPI/ACS findings are actionable changes; CKAN/DOLI lines are
    # informational unless their vintage moved, which needs a human.
    actionable = [f for f in findings
                  if f.startswith(("EPI workbook changed", "ACS 2025"))]
    lines = ["# Data update check", ""]
    if actionable:
        lines += ["## Changes detected", ""] + [f"- {f}" for f in actionable] + [""]
    lines += ["## Probe results", ""] + [f"- {f}" for f in findings]
    if failures:
        lines += ["", "## Probe failures (verify by hand)", ""] + \
            [f"- {f}" for f in failures]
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
