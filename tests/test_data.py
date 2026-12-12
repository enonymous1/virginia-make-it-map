"""Data guards and derived-field recomputation from canonical CSVs."""

import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT / "tools"))

import build_data  # noqa: E402


def read_csv(name):
    with (DATA / name).open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_validate_data_passes():
    result = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "validate_data.py")],
        capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "133 localities" in result.stdout
    assert "1330 EPI rows" in result.stdout


def test_site_data_in_sync():
    result = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "build_data.py"), "--check"],
        capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_epi_coverage_and_sums():
    rows = read_csv("epi_budgets.csv")
    assert len(rows) == 1330
    assert len({r["fips"] for r in rows}) == 133
    assert len({r["family_type"] for r in rows}) == 10
    for row in rows:
        parts = sum(float(row[c]) for c in build_data.COMPONENTS)
        assert abs(parts - float(row["total"])) <= 2, row


def test_derived_fields_recomputed():
    payload = build_data.build()
    by_slug = {loc["slug"]: loc for loc in payload["localities"]}
    epi = {(r["fips"], r["family_type"]): float(r["total"])
           for r in read_csv("epi_budgets.csv")}
    spot = by_slug["spotsylvania-county"]
    assert spot["epi"]["1p0c"][7] == epi[("51177", "1p0c")] == 68678
    assert spot["epi"]["2p2c"][7] == epi[("51177", "2p2c")] == 127649
    # ALICE share recomputed from counts.
    alice = [r for r in read_csv("alice_county.csv")
             if r["fips"] == "51177" and r["year"] == "2024"][0]
    share = (float(alice["poverty_households"])
             + float(alice["alice_households"])) \
        / float(alice["households"]) * 100
    assert abs(spot["alice"]["share"] - round(share, 2)) < 0.01
    # HUD shared-area count recomputed.
    hud = read_csv("hud_fmr.csv")
    area = [r for r in hud if r["fips"] == "51177"][0]["hud_area_code"]
    assert spot["hud"]["shared"] == sum(
        1 for r in hud if r["hud_area_code"] == area) == 14
    # Anchors come from the state table, not constants.
    assert payload["meta"]["alice_anchors"]["1p0c"] == {
        "survival": 35796.0, "stability": 59076.0}
    assert payload["meta"]["min_wage_annual"] == 26562


def test_disagreement_table_within_mit_allowance():
    payload = build_data.build()
    rows = payload["meta"]["mit_spotchecks"]["rows"]
    assert len(rows) == 3
    assert len(build_data.SPOT_SLUGS) <= 10
    # EPI cells in the table match the canonical CSV.
    by_slug = {loc["slug"]: loc for loc in payload["localities"]}
    first = rows[0]["cells"]
    assert first[2] == by_slug["spotsylvania-county"]["epi"]["1p0c"][7]
    assert first[3] == 57869  # MIT spot-check constant, dated in build_data


def test_license_split_files():
    assert (DATA / "LICENSE").is_file()
    assert "Attribution-NonCommercial-ShareAlike 4.0" in \
        (DATA / "LICENSE").read_text(encoding="utf-8")
    notice = (DATA / "NOTICE").read_text(encoding="utf-8")
    assert "Economic Policy Institute. 2026. Family Budget Calculator" in notice
    metadata = json.loads((DATA / "source_metadata.json").read_text(
        encoding="utf-8"))
    assert metadata["epi"]["upstream_sha256"].startswith("eda46303")
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    assert "CC BY-NC-SA 4.0" in index
    # No monetization hooks.
    assert "sponsors" not in index.lower()


def test_alice_anchors_school_age_variant_match_csv():
    # Anchors are the school-age ALICE rows (matching EPI child ages
    # 4; 4 and 8), never the infant/preschool childcare variants,
    # and cover only the 4 of 10 types ALICE publishes a match for.
    state = {(r["budget_type"], r["household_type"]):
             float(r["annual_total"])
             for r in read_csv("alice_state_budgets.csv")}
    payload = build_data.build()
    anchors = payload["meta"]["alice_anchors"]
    assert anchors == {
        "1p0c": {"survival": state[("survival", "Single Adult")],
                 "stability": state[("stability", "Single Adult")]},
        "1p1c": {"survival": state[("survival", "One Adult One Child")]},
        "2p0c": {"survival": state[("survival", "Two Adults")],
                 "stability": state[("stability", "Two Adults")]},
        "2p2c": {
            "survival": state[("survival", "Two Adults Two Children")],
            "stability": state[("stability",
                                "Two Adults Two Children")]},
    }
    childcare = {state[("survival", "One Adult One Childcare")],
                 state[("survival", "Two Adults Two Childcare")],
                 state[("stability", "Two Adults Two Childcare")]}
    used = {value for entry in anchors.values() for value in entry.values()}
    assert not used & childcare
    # The disagreement explainer's ALICE cells are the same anchors.
    rows = payload["meta"]["mit_spotchecks"]["rows"]
    assert rows[1]["cells"][:2] == [anchors["1p1c"]["survival"], None]
    assert rows[2]["cells"][:2] == [anchors["2p2c"]["survival"],
                                    anchors["2p2c"]["stability"]]
    # Committed JSON carries the same anchors (not just a fresh build).
    committed = json.loads((DATA / "site_data.json").read_text(
        encoding="utf-8"))
    assert committed["meta"]["alice_anchors"] == anchors
    # The DOLI source link is the live payment-of-wage page named in
    # the docs, not the dead minimum-wage-act URL.
    urls = [s["url"] for s in committed["meta"]["sources"]]
    assert ("https://doli.virginia.gov/programs/labor-law/"
            "payment-of-wage/") in urls
    assert not any("virginia-minimum-wage-act" in url for url in urls)
