"""Build data/site_data.json from the canonical CSVs.

The CSVs in data/ are canonical; site_data.json is generated and
must never be hand-edited. Run with --check in CI to fail when the
committed JSON drifts from the CSVs.

Derived fields computed here (formulas in docs/methodology.md):
ALICE below-threshold share, HUD shared-area counts, choropleth
breaks (fixed across household types, decision D4), and the
disagreement-explainer table (EPI cells from data; MIT spot-check
constants below, dated and cited, within the Living Wage
Institute's 10-location citation allowance).

Usage (single line, PowerShell-safe):
    python tools/build_data.py [--check]
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

HOUSEHOLDS = [
    ("1p0c", "1 adult", 1, 0),
    ("1p1c", "1 adult + 1 child (age 4)", 1, 1),
    ("1p2c", "1 adult + 2 children (ages 4, 8)", 1, 2),
    ("1p3c", "1 adult + 3 children (ages 4, 8, 12)", 1, 3),
    ("1p4c", "1 adult + 4 children (ages 4, 8, 12, 16)", 1, 4),
    ("2p0c", "2 adults, both working", 2, 0),
    ("2p1c", "2 adults + 1 child (age 4)", 2, 1),
    ("2p2c", "2 adults + 2 children (ages 4, 8)", 2, 2),
    ("2p3c", "2 adults + 3 children (ages 4, 8, 12)", 2, 3),
    ("2p4c", "2 adults + 4 children (ages 4, 8, 12, 16)", 2, 4),
]
COMPONENTS = ["housing", "childcare", "food", "transportation",
              "health_care", "other_necessities", "taxes"]
# Fixed breaks across household types (D4): switching households
# re-colors honestly instead of rescaling.
BREAKS = {
    "required": [40000, 55000, 70000, 90000, 115000, 150000],
    "gap": [-50000, -25000, -10000, 0, 15000, 40000],
    "alice": [25, 30, 35, 40, 45, 50],
}
MIN_WAGE_HOURLY = 12.77  # Virginia, 2026, Va. Code 40.1-28.10
# MIT Living Wage spot-checks (hourly x 2080; 2p2c = both-working
# wage x 2 earners), collected 2026-12-11 from livingwage.mit.edu
# county pages (updated 2026-02-15). Four localities, within the
# Institute's <=10-location citation allowance. Do not extend this
# table without a license.
MIT_SPOTCHECKS = {
    "1p0c": {"spotsylvania-county": 57869, "arlington-county": 62933,
             "tazewell-county": 39155, "danville-city": 36009},
    "1p1c": {"spotsylvania-county": 89471, "arlington-county": 124775,
             "tazewell-county": 61613, "danville-city": 62350},
    "2p2c": {"spotsylvania-county": 122429, "arlington-county": 184163,
             "tazewell-county": 83824, "danville-city": 86195},
}
SPOT_SLUGS = ["spotsylvania-county", "arlington-county",
              "tazewell-county", "danville-city"]
SOURCES = [
    {"name": "EPI Family Budget Calculator 2026 (2025 dollars)",
     "detail": "Primary layer: budgets for 133 localities x 10 household "
               "types. CC BY-NC-SA 4.0; Virginia subset, derived fields added.",
     "url": "https://www.epi.org/resources/budget/"},
    {"name": "United For ALICE, Virginia (2024 data)",
     "detail": "State Survival/Stability budget anchors and county "
               "hardship counts, via Virginia Open Data.",
     "url": "https://www.unitedforalice.org/the-cost-of-basics/virginia"},
    {"name": "U.S. Census Bureau, ACS 2024 5-year",
     "detail": "Median household income (B19013) and median gross rent "
               "(B25064) with margins of error. Public domain.",
     "url": "https://www.census.gov/programs-surveys/acs"},
    {"name": "HUD FY2026 Fair Market Rents",
     "detail": "Area-level gross rents via Virginia Open Data; 64 distinct "
               "areas cover 133 localities. Public domain.",
     "url": "https://www.huduser.gov/portal/datasets/fmr.html"},
    {"name": "Virginia minimum wage",
     "detail": "$12.77/hour in 2026 (Va. Code 40.1-28.10).",
     "url": "https://doli.virginia.gov/programs/labor-law/payment-of-wage/"},
    {"name": "MIT Living Wage Calculator (spot-checks)",
     "detail": "Four named localities in the disagreement explainer only, "
               "within the citation allowance.",
     "url": "https://livingwage.mit.edu"},
]


def read_csv(name: str) -> list[dict[str, str]]:
    with (DATA / name).open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def num(value: str) -> float:
    return float(str(value).replace(",", "").replace("$", "").strip())


def alice_anchors(state_rows: list[dict[str, str]]) -> dict[str, dict]:
    """Map EPI household codes to ALICE state budget anchors.

    Only 4 of the 10 household types have anchors: the ones where
    ALICE publishes a matching state-average type (1p1c has Survival
    only; ALICE publishes no matching Stability type). For the child
    types the anchor is the school-age variant ("One Adult One
    Child" / "Two Adults Two Children"), matching EPI's fixed child
    ages (4; 4 and 8), not the infant/preschool childcare variants
    ("... Childcare"), which stay in the CSV as published. See
    docs/methodology.md. Matching is exact-label so a childcare row
    can never satisfy a school-age lookup (or vice versa).
    """
    def find(budget: str, label: str) -> float | None:
        for row in state_rows:
            if row["budget_type"].lower() != budget:
                continue
            if row["household_type"].lower() == label:
                return num(row["annual_total"])
        return None

    anchors: dict[str, dict] = {}
    mapping = {
        "1p0c": ("single adult", "single adult"),
        "1p1c": ("one adult one child", None),
        "2p0c": ("two adults", "two adults"),
        "2p2c": ("two adults two children", "two adults two children"),
    }
    for code, (surv_label, stab_label) in mapping.items():
        entry: dict[str, float] = {}
        surv = find("survival", surv_label)
        if surv is not None:
            entry["survival"] = surv
        if stab_label:
            stab = find("stability", stab_label)
            if stab is not None:
                entry["stability"] = stab
        if entry:
            anchors[code] = entry
    return anchors


def build() -> dict:
    localities = read_csv("localities.csv")
    epi_rows = read_csv("epi_budgets.csv")
    acs = {r["fips"]: r for r in read_csv("acs_context.csv")}
    hud_rows = read_csv("hud_fmr.csv")
    hud = {r["fips"]: r for r in hud_rows}
    area_counts = Counter(r["hud_area_code"] for r in hud_rows)
    alice_rows = read_csv("alice_county.csv")
    alice_by_fips: dict[str, list[dict[str, str]]] = {}
    for row in alice_rows:
        alice_by_fips.setdefault(row["fips"], []).append(row)
    epi_by_fips: dict[str, dict[str, list[float]]] = {}
    for row in epi_rows:
        epi_by_fips.setdefault(row["fips"], {})[row["family_type"]] = (
            [num(row[c]) for c in COMPONENTS] + [num(row["total"])]
        )
    state_rows = read_csv("alice_state_budgets.csv")
    anchors = alice_anchors(state_rows)

    out_localities = []
    for loc in localities:
        fips = loc["fips"]
        history = []
        latest = None
        for row in sorted(alice_by_fips[fips], key=lambda r: int(r["year"])):
            households = num(row["households"])
            below = num(row["poverty_households"]) + num(row["alice_households"])
            share = below / households * 100 if households else 0.0
            history.append([int(row["year"]), round(share, 2)])
            latest = (row, households, below, share)
        assert latest is not None
        row, households, below, share = latest
        hud_row = hud[fips]
        out_localities.append({
            "fips": fips,
            "slug": loc["slug"],
            "name": loc["locality"],
            "type": loc["locality_type"],
            "epi": epi_by_fips[fips],
            "acs": {
                "income": num(acs[fips]["median_household_income"]),
                "income_moe": num(acs[fips]["median_household_income_moe"]),
                "rent": num(acs[fips]["median_gross_rent"]),
                "rent_moe": num(acs[fips]["median_gross_rent_moe"]),
            },
            "alice": {
                "year": int(row["year"]),
                "households": households,
                "below": below,
                "share": round(share, 2),
                "history": history,
            },
            "hud": {
                "area": hud_row["hud_area_name"],
                "shared": area_counts[hud_row["hud_area_code"]],
                "fmr": [num(hud_row[f"fmr_{i}br"]) for i in range(5)],
            },
        })

    by_slug = {loc["slug"]: loc for loc in out_localities}

    def state_total(budget: str, code: str) -> float | None:
        entry = anchors.get(code, {})
        return entry.get(budget)

    disagreement_rows = []
    for code, label in [("1p0c", "1 adult"),
                        ("1p1c", "1 adult + 1 child"),
                        ("2p2c", "2 adults + 2 children")]:
        cells: list[float | None] = [state_total("survival", code),
                                     state_total("stability", code)]
        for slug in SPOT_SLUGS:
            cells.append(by_slug[slug]["epi"][code][7])
            cells.append(MIT_SPOTCHECKS[code][slug])
        disagreement_rows.append({"household": label, "cells": cells})

    return {
        "meta": {
            "households": [
                {"code": c, "label": label, "adults": a, "children": k}
                for c, label, a, k in HOUSEHOLDS
            ],
            "components": COMPONENTS,
            "breaks": BREAKS,
            "min_wage_hourly": MIN_WAGE_HOURLY,
            "min_wage_annual": round(MIN_WAGE_HOURLY * 2080),
            "alice_anchors": anchors,
            "mit_spotchecks": {"rows": disagreement_rows},
            "sources": SOURCES,
        },
        "localities": out_localities,
    }


def render(payload: dict) -> str:
    return json.dumps(payload, separators=(",", ":"), sort_keys=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="fail if committed site_data.json is stale")
    args = parser.parse_args(argv)
    text = render(build())
    target = DATA / "site_data.json"
    if args.check:
        if not target.exists() or target.read_text(encoding="utf-8") != text:
            print("build_data: data/site_data.json is stale; "
                  "run python tools/build_data.py", file=sys.stderr)
            return 1
        print("build_data: site_data.json in sync")
        return 0
    target.write_text(text, encoding="utf-8")
    print(f"build_data: wrote {target} ({len(text)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
