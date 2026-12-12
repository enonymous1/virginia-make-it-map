"""Build-failing data guards (spec section 8).

Every layer must join 133/133 on FIPS; EPI rows must sum and be
monotonic; ALICE counts must add up; ACS/HUD sanity bands; license
and attribution files must exist. Failures name the localities.

Usage (single line, PowerShell-safe):
    python tools/validate_data.py
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
COMPONENTS = ["housing", "childcare", "food", "transportation",
              "health_care", "other_necessities", "taxes"]
FAMILY_TYPES = [f"{a}p{k}c" for a in (1, 2) for k in range(5)]


def read_csv(name: str) -> list[dict[str, str]]:
    with (DATA / name).open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def num(value: str) -> float:
    return float(str(value).replace(",", "").replace("$", "").strip())


def main() -> int:
    errors: list[str] = []
    localities = read_csv("localities.csv")
    canonical = {r["fips"]: r["locality"] for r in localities}
    if len(localities) != 133 or len(canonical) != 133:
        errors.append(f"localities.csv: {len(localities)} rows, "
                      f"{len(canonical)} unique FIPS (want 133/133)")

    def check_join(name: str, fips_set: set[str]) -> None:
        missing = sorted(set(canonical) - fips_set)
        extra = sorted(fips_set - set(canonical))
        if missing:
            errors.append(f"{name}: missing " +
                          ", ".join(canonical[f] for f in missing))
        if extra:
            errors.append(f"{name}: unexpected FIPS {extra}")

    # EPI: 1,330 rows, sums, monotonicity.
    epi = read_csv("epi_budgets.csv")
    if len(epi) != 1330:
        errors.append(f"epi_budgets.csv: {len(epi)} rows (want 1330)")
    check_join("epi_budgets.csv", {r["fips"] for r in epi})
    totals: dict[tuple[str, str], float] = {}
    for row in epi:
        if row["family_type"] not in FAMILY_TYPES:
            errors.append(f"epi: bad family_type {row['family_type']}")
            continue
        parts = [num(row[c]) for c in COMPONENTS]
        total = num(row["total"])
        if abs(sum(parts) - total) > 2:
            errors.append(
                f"epi sum: {canonical.get(row['fips'], row['fips'])} "
                f"{row['family_type']} components {sum(parts):.0f} "
                f"vs total {total:.0f}")
        if any(p < 0 for p in parts) or total <= 0:
            errors.append(f"epi range: {row['fips']} {row['family_type']}")
        totals[(row["fips"], row["family_type"])] = total
    for fips, name in canonical.items():
        for adults in (1, 2):
            seq = [totals.get((fips, f"{adults}p{k}c")) for k in range(5)]
            if None in seq:
                errors.append(f"epi missing family types: {name}")
                continue
            for k in range(4):
                if seq[k + 1] <= seq[k]:  # type: ignore[operator]
                    errors.append(
                        f"epi monotonicity: {name} {adults}p{k}c "
                        f"{seq[k]:.0f} >= {adults}p{k + 1}c {seq[k + 1]:.0f}")
        for k in range(5):
            one, two = totals.get((fips, f"1p{k}c")), totals.get((fips, f"2p{k}c"))
            if one is not None and two is not None and two <= one:
                errors.append(f"epi monotonicity: {name} 2p{k}c {two:.0f} "
                              f"<= 1p{k}c {one:.0f}")

    # ALICE county hardship.
    alice = read_csv("alice_county.csv")
    years = sorted({int(r["year"]) for r in alice})
    latest = [r for r in alice if int(r["year"]) == years[-1]]
    check_join("alice_county.csv (latest year)", {r["fips"] for r in latest})
    for row in alice:
        households = num(row["households"])
        parts = (num(row["poverty_households"]) + num(row["alice_households"])
                 + num(row["above_households"]))
        if households <= 0 or abs(parts - households) > max(2, households * 0.01):
            errors.append(f"alice counts: {row['fips']} {row['year']} "
                          f"{parts:.0f} vs {households:.0f}")

    # ALICE state anchors.
    state = read_csv("alice_state_budgets.csv")
    kinds = Counter(r["budget_type"].lower() for r in state)
    if not any("survival" in k for k in kinds):
        errors.append("alice_state_budgets.csv: no Survival rows")
    if not any("stability" in k for k in kinds):
        errors.append("alice_state_budgets.csv: no Stability rows")

    # ACS context.
    acs = read_csv("acs_context.csv")
    check_join("acs_context.csv", {r["fips"] for r in acs})
    for row in acs:
        income, income_moe = num(row["median_household_income"]), \
            num(row["median_household_income_moe"])
        rent, rent_moe = num(row["median_gross_rent"]), \
            num(row["median_gross_rent_moe"])
        if not (20000 <= income <= 250000):
            errors.append(f"acs income band: {row['fips']} {income:.0f}")
        if not (300 <= rent <= 4000):
            errors.append(f"acs rent band: {row['fips']} {rent:.0f}")
        if income_moe <= 0 or rent_moe <= 0:
            errors.append(f"acs MOE not positive: {row['fips']}")

    # HUD FMRs.
    hud = read_csv("hud_fmr.csv")
    check_join("hud_fmr.csv", {r["fips"] for r in hud})
    areas = {r["hud_area_code"] for r in hud}
    if len(areas) != 64:
        errors.append(f"hud_fmr.csv: {len(areas)} distinct areas "
                      "(FY2026 expects 64; explain any change)")

    # License / attribution guards.
    for name in ("LICENSE", "NOTICE", "source_metadata.json"):
        if not (DATA / name).is_file():
            errors.append(f"data/{name} missing")
    notice = (DATA / "NOTICE").read_text(encoding="utf-8") \
        if (DATA / "NOTICE").is_file() else ""
    if "Economic Policy Institute. 2026. Family Budget Calculator" not in notice:
        errors.append("data/NOTICE: EPI attribution string missing")
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    if "Economic Policy Institute. 2026" not in index:
        errors.append("index.html: EPI attribution missing from footer")
    if "CC BY-NC-SA 4.0" not in index:
        errors.append("index.html: CC BY-NC-SA license mention missing")
    metadata = json.loads((DATA / "source_metadata.json").read_text(
        encoding="utf-8")) if (DATA / "source_metadata.json").is_file() else {}
    for key in ("epi", "alice", "acs", "hud"):
        if key not in metadata:
            errors.append(f"source_metadata.json: no '{key}' entry")

    if errors:
        print("validate_data: FAILED", file=sys.stderr)
        for err in errors[:50]:
            print(f"  - {err}", file=sys.stderr)
        if len(errors) > 50:
            print(f"  ... and {len(errors) - 50} more", file=sys.stderr)
        return 1
    print(f"validate_data: all guards passed "
          f"(133 localities, {len(epi)} EPI rows, ALICE {years[0]}-{years[-1]}, "
          f"{len(areas)} HUD areas)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
