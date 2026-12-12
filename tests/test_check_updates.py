"""Regression guards for tools/check_updates.py (offline; no network).

The watcher this guards could never fire for ALICE/HUD/minimum
wage: those probes appended informational lines and the actionable
filter matched only EPI/ACS prefixes, with no baselines recorded to
diff against. It also missed ACS releases by probing a directory
that answers 401 when missing, while the Census WAF answers the
missing summary file itself with HTTP 206 and a rejection page --
so neither status code is a publication signal. These tests pin
the diff-based actionable findings, the header-based ACS
detection, the recorded baselines, and the absence of hardcoded
current-vintage literals that would rot after the first refresh.
"""

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import check_updates  # noqa: E402

METADATA = json.loads(
    (ROOT / "data" / "source_metadata.json").read_text(encoding="utf-8"))


def fake_fetcher(responses):
    """Fetcher stub: responses maps a URL substring to (status, body)."""
    def fetch(url, timeout=60, headers=None):
        for needle, response in responses.items():
            if needle in url:
                return response
        raise AssertionError(f"unexpected fetch: {url}")
    return fetch


# --- baselines recorded in metadata ---------------------------------

def test_ckan_baselines_recorded_for_alice_and_hud():
    for key in ("alice_state", "alice_county_hardship", "hud"):
        baseline = METADATA[key]["ckan"]
        assert baseline["dataset_id"]
        assert baseline["metadata_modified"]
        assert baseline["resources"]
        for resource in baseline["resources"]:
            assert resource["id"] and resource["name"]
    # The HUD baseline must identify the fiscal-year file in use.
    hud_names = [r["name"] for r in METADATA["hud"]["ckan"]["resources"]]
    assert any(str(METADATA["hud"]["fiscal_year"]) in name
               for name in hud_names)


def test_minimum_wage_baseline_recorded():
    wage = METADATA["minimum_wage"]
    assert wage["vintage"] and wage["retrieved_at"]
    assert wage["url"].endswith("/programs/labor-law/payment-of-wage/")
    assert "virginia-minimum-wage-act" not in wage["url"]  # dead URL
    assert wage["schedule"] == [
        {"effective_from": "2026-01-01", "hourly": 12.77},
        {"effective_from": "2027-01-01", "hourly": 13.75},
        {"effective_from": "2028-01-01", "hourly": 15.0},
    ]
    assert wage["displayed_hourly"] == wage["schedule"][0]["hourly"]


def test_boundaries_baseline_recorded():
    boundaries = METADATA["boundaries"]
    assert boundaries["vintage"] and boundaries["url"]
    assert "Census" in boundaries["name"]
    files = {entry["file"]: entry for entry in boundaries["files"]}
    assert files["virginia-localities.geojson"]["features"] == 133
    for entry in files.values():
        assert entry["bytes"] > 0 and len(entry["sha256"]) == 64
        on_disk = ROOT / "data" / entry["file"]
        assert on_disk.stat().st_size == entry["bytes"]
        digest = hashlib.sha256(on_disk.read_bytes()).hexdigest()
        assert digest == entry["sha256"], entry["file"]


def test_current_vintages_recorded_for_generic_probes():
    assert isinstance(METADATA["epi"]["edition_year"], int)
    assert isinstance(METADATA["acs"]["vintage_year"], int)
    assert str(METADATA["epi"]["edition_year"]) in METADATA["epi"]["url"]
    assert str(METADATA["acs"]["vintage_year"]) in METADATA["acs"]["url"]


def test_checker_has_no_hardcoded_current_vintage_literals():
    source = (ROOT / "tools" / "check_updates.py").read_text(encoding="utf-8")
    epi_year = METADATA["epi"]["edition_year"]
    acs_year = METADATA["acs"]["vintage_year"]
    rotting = [str(epi_year), str(epi_year + 1),
               str(acs_year), str(acs_year + 1),
               f"{METADATA['minimum_wage']['displayed_hourly']:.2f}",
               "virginia-minimum-wage-act"]
    for literal in rotting:
        assert literal not in source, (
            f"{literal!r} hardcoded in check_updates.py; derive it from "
            "source_metadata.json so the probe survives a refresh")


# --- actionable diffs (ALICE / HUD / minimum wage) -------------------

def test_ckan_diff_is_actionable_and_unchanged_is_not():
    recorded = {"metadata_modified": "2030-01-01T00:00:00",
                "resources": [{"id": "a", "name": "Budgets 2030"}]}
    unchanged = check_updates.diff_ckan("ALICE state budgets", recorded,
                                        dict(recorded))
    assert [f.actionable for f in unchanged] == [False]

    moved = {"metadata_modified": "2031-01-01T00:00:00",
             "resources": [{"id": "a", "name": "Budgets 2030"},
                           {"id": "b", "name": "Budgets 2031"}]}
    changed = check_updates.diff_ckan("HUD FMR", recorded, moved)
    assert [f.actionable for f in changed] == [True]
    assert "metadata_modified" in changed[0].text
    assert "resource added: Budgets 2031" in changed[0].text

    renamed = {"metadata_modified": "2030-01-01T00:00:00",
               "resources": [{"id": "a", "name": "Budgets revised"}]}
    assert check_updates.diff_ckan("ALICE county data", recorded,
                                   renamed)[0].actionable

    # A missing baseline must fire, never silently never-fire.
    assert check_updates.diff_ckan("HUD FMR", None, recorded)[0].actionable


def test_actionable_filter_includes_alice_hud_and_wage_diffs():
    recorded = {"metadata_modified": "2030-01-01T00:00:00", "resources": []}
    live = {"metadata_modified": "2031-01-01T00:00:00", "resources": []}
    findings = []
    findings += check_updates.diff_ckan("ALICE state budgets", recorded, live)
    findings += check_updates.diff_ckan("HUD FMR", recorded, live)
    findings += check_updates.wage_findings(
        {"schedule": [{"effective_from": "2030-01-01", "hourly": 10.0}],
         "displayed_hourly": 11.0},
        [{"effective_from": "2030-01-01", "hourly": 11.0}],
        today=date(2030, 6, 1))
    findings.append(check_updates.Finding("informational only"))
    actionable = check_updates.actionable_findings(findings)
    assert len(actionable) == 3
    assert all(f.actionable for f in actionable)


WAGE_PAGE = b"""<html><body>
<p>What is the minimum wage in Virginia? For the period of
January 1, 2030, until January 1, 2031, the established adjusted
state hourly minimum wage is $10.00 per hour.</p>
<p>Beginning January 1, 2031, the Virginia minimum wage rate
shall increase to $11.00 per hour. Beginning January 1, 2032,
the Virginia minimum wage rate shall increase to $12.00 per
hour.</p>
<p>Beginning January 1, 2031, farm laborers must be paid at a rate
not less than the Virginia minimum wage. The tip credit allows an
employer to pay $2.13 per hour.</p></body></html>"""


def test_wage_schedule_parsing_and_diffs():
    schedule = check_updates.parse_wage_schedule(WAGE_PAGE)
    assert schedule == [
        {"effective_from": "2030-01-01", "hourly": 10.0},
        {"effective_from": "2031-01-01", "hourly": 11.0},
        {"effective_from": "2032-01-01", "hourly": 12.0},
    ]
    recorded = {"schedule": schedule, "displayed_hourly": 10.0}
    # Same schedule, displayed rate still in force: informational.
    findings = check_updates.wage_findings(recorded, schedule,
                                           today=date(2030, 6, 1))
    assert [f.actionable for f in findings] == [False]
    # January after a legislated rise: headline rate is stale even
    # though the schedule itself did not change.
    findings = check_updates.wage_findings(recorded, schedule,
                                           today=date(2031, 1, 2))
    assert [f.actionable for f in findings] == [True]
    assert "displays $10.00" in findings[0].text
    # No recorded schedule must fire, never silently never-fire.
    findings = check_updates.wage_findings({}, schedule,
                                           today=date(2030, 6, 1))
    assert findings[0].actionable


# --- ACS next-vintage detection --------------------------------------

ACS_METADATA = {"acs": {
    "vintage_year": 2030,
    "url": "https://example.test/acs/summary_file/2030/table-based-SF/"
           "data/5YRData/acsdt5y2030-b19013.dat",
}}
REJECTED = b"<html><head><title>Request Rejected</title></head></html>"


def run_acs_probe(listing, file_response):
    findings = []
    check_updates.probe_acs(ACS_METADATA, findings, fetcher=fake_fetcher({
        "/data/5YRData/": file_response,
        "/data/": listing,
    }))
    return findings


def test_acs_published_next_vintage_is_actionable():
    findings = run_acs_probe(
        (200, b'<a href="5YRData/">5YRData/</a>'),
        (206, b"GEO_ID|B19013_E001|B19013_M001\n"))
    assert [f.actionable for f in findings] == [True]
    assert "ACS 2031 5-year" in findings[0].text
    assert "acsdt5y2031-b19013.dat" in findings[0].text


def test_acs_waf_rejection_is_not_publication():
    # Measured live: the missing next-vintage file answers HTTP 206
    # with a WAF rejection page and its directory answers 401, while
    # the data/ listing holds only 1YRData/. None of that may fire.
    findings = run_acs_probe(
        (200, b'<a href="1YRData/">1YRData/</a>'),
        (206, REJECTED))
    assert [f.actionable for f in findings] == [False]
    assert "not published yet" in findings[0].text


def test_acs_missing_vintage_404_is_not_actionable():
    findings = run_acs_probe((404, b"not found"), (404, b"not found"))
    assert [f.actionable for f in findings] == [False]


def test_acs_staged_directory_is_actionable():
    # Directory listed but file unreadable (401): verify by hand.
    findings = run_acs_probe(
        (200, b'<a href="5YRData/">5YRData/</a>'),
        (401, b"unauthorized"))
    assert [f.actionable for f in findings] == [True]
    assert "verify by hand" in findings[0].text


def test_classify_acs_signals():
    classify = check_updates.classify_acs
    assert classify(b"", 200, b"GEO_ID|B19013_E001") == "published"
    assert classify(b"5YRData/", 401, b"") == "staged"
    assert classify(b"1YRData/", 206, REJECTED) == "not_published"
    assert classify(b"", 404, b"") == "not_published"


# --- EPI next-edition detection --------------------------------------

def test_epi_next_edition_probe_is_generic():
    workbook = b"PK\x03\x04 fake workbook"
    metadata = {"epi": {
        "edition_year": 2030,
        "url": "https://example.test/uploads/fbc_data_2030.xlsx",
        "upstream_bytes": len(workbook),
        "upstream_sha256": hashlib.sha256(workbook).hexdigest(),
    }}
    findings = []
    check_updates.probe_epi(metadata, findings, fetcher=fake_fetcher({
        "fbc_data_2031": (404, b"not found"),
        "fbc_data_2030": (200, workbook),
    }))
    assert [f.actionable for f in findings] == [False, False]

    findings = []
    check_updates.probe_epi(metadata, findings, fetcher=fake_fetcher({
        "fbc_data_2031": (206, b"PK\x03\x04"),
        "fbc_data_2030": (200, workbook),
    }))
    assert [f.actionable for f in findings] == [False, True]
    assert "2031 edition" in findings[1].text


def test_next_vintage_url_replaces_every_year_occurrence():
    url = "https://example.test/2030/data/acsdt5y2030-b19013.dat"
    assert check_updates.next_vintage_url(url, 2030) == \
        "https://example.test/2031/data/acsdt5y2031-b19013.dat"


def test_offline_plan_derives_next_vintages(capsys):
    assert check_updates.main(["--offline"]) == 0
    plan = capsys.readouterr().out
    assert str(METADATA["epi"]["edition_year"] + 1) in plan
    assert str(METADATA["acs"]["vintage_year"] + 1) in plan
