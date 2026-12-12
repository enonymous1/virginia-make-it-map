# Data sources

Canonical CSVs live in `data/`; `data/site_data.json` is generated
by `tools/build_data.py` and never hand-edited. Exact URLs,
vintages, retrieval dates, upstream sizes, and SHA-256 hashes are
in `data/source_metadata.json`. Attribution and license terms are
in `data/NOTICE` and `data/LICENSE`.

| Layer | Source | Vintage | Geography | License |
| --- | --- | --- | --- | --- |
| Required income (primary) | EPI Family Budget Calculator, county file, Virginia extract (`epi_budgets.csv`, 1,330 rows) | 2026 edition, 2025 dollars | 133/133 localities × 10 household types | CC BY-NC-SA 4.0 |
| ALICE state anchors | United For ALICE Virginia Survival/Stability budget tables via Virginia Open Data (`alice_state_budgets.csv`, 8 Survival + 4 Stability rows as published) | 2024 | State average; anchors shown for only 4 of 10 household types (below) | Attribution; CKAN license not specified |
| ALICE hardship | United For ALICE county counts via Virginia Open Data (`alice_county.csv`) | 2010, 2012, 2014, 2016, 2018, 2019, 2021–2024 (not annual) | 133/133 (134 in 2010/2012, pre-merger Bedford City) | Attribution; CKAN license not specified |
| Median income / rent | Census ACS 5-year summary files, B19013 + B25064 (`acs_context.csv`) | 2024 5-year | 133/133 with margins of error | Public domain |
| Fair Market Rents | HUD via Virginia Open Data (`hud_fmr.csv`) | FY2026 | 133/133 rows, 64 distinct rent areas | Public domain |
| Minimum wage | [Virginia DOLI](https://doli.virginia.gov/programs/labor-law/payment-of-wage/) / Va. Code § 40.1-28.10 | 2026: $12.77/hour; $13.75/hour from 2027-01-01 | State | Public |
| MIT spot-checks | MIT Living Wage Calculator county pages | Updated 2026-02-15 | 4 named localities only | ≤10-location citation allowance |
| Boundaries | U.S. Census Bureau county-equivalent boundaries, reused via the companion virginia-sales-tax-map (`virginia-localities.geojson`, `map_paths.json`, `localities.csv`) | — | 133 localities | Public domain (Census); acknowledgment in README and `data/NOTICE` |

Join key everywhere: 5-digit FIPS. `tools/validate_data.py`
enforces the guards (133/133 joins, 1,330 EPI rows, component
sums within $2, monotonicity, ALICE count sums, ACS/HUD sanity
bands, attribution present) and fails the build on violation.

## ALICE state anchors: coverage and variant

`alice_state_budgets.csv` republishes the published state tables
(8 Survival rows, 4 Stability rows, monthly components plus
`monthly_total`, `annual_total`, and `hourly_wage_as_published`
on ALICE's 2,000-hour basis). The page uses them as reference
anchors for only **4 of the 10** household types, where ALICE
publishes a matching type: 1 adult, 2 adults, and 2 adults +
2 children (Survival and Stability), and 1 adult + 1 child
(Survival only — ALICE publishes no matching Stability type).
The other six types have no anchor. Anchors are Virginia state
averages in 2024 dollars, never locality budgets.

For the child types the anchor row is the school-age variant —
"One Adult One Child" ($51,180 Survival) and "Two Adults Two
Children" ($79,152 Survival / $121,572 Stability) — not the
childcare variants ("One Adult One Childcare" / "Two Adults Two
Childcare"), because the school-age rows match EPI's fixed
child ages (4; 4 and 8) better than rows pricing
infant/preschool childcare. Full table and rationale:
[methodology.md](methodology.md).

## `alice_county.csv` schema, including the threshold columns

One row per locality per data year (2010, 2012, 2014, 2016,
2018, 2019, 2021–2024; 134 rows in 2010/2012 with the former
Bedford City, 133 thereafter):

| Column | Meaning |
| --- | --- |
| `fips` | 5-digit county-equivalent FIPS code (join key) |
| `locality` | Canonical locality name |
| `year` | ALICE data year |
| `households` | Total households in the locality that year |
| `poverty_households` | Households below the federal poverty level |
| `alice_households` | Households above poverty but below the ALICE Threshold |
| `above_households` | Households above the ALICE Threshold |
| `threshold_under65` | ALICE Threshold (annual dollars) for households headed by someone under 65 |
| `threshold_65plus` | ALICE Threshold (annual dollars) for households headed by someone 65 or older |

The two threshold columns need their caveat wherever the file
travels: each is a **household-mix-weighted** locality
threshold — weighted by that locality's actual mix of household
types — not the Survival budget for any one household type, so
neither column is comparable to an EPI household budget or to
the state anchors above. Early-year values are rounded to the
nearest $5,000. The columns ship in the downloadable
`alice_county.csv` for provenance and reuse with that caveat;
they are **not shown as dollar budgets on the page** — the page
shows only the counts and the below-threshold share derived
from them.

## Licensing split (read before reusing)

- **Code: MIT** (`LICENSE`).
- **EPI-derived data: CC BY-NC-SA 4.0** (`data/LICENSE`) with
  attribution "Economic Policy Institute. 2026. Family Budget
  Calculator" and a changes note (Virginia subset; hourly and gap
  fields derived). Non-commercial only; ShareAlike applies to
  adaptations of the data. This site carries no ads, paywall, or
  sponsor solicitation for that reason.
- Other layers keep their sources' terms (see `data/NOTICE`).
  In particular, downloadable does not mean "open data" for
  every layer: the ALICE layers are republished with
  attribution and no CKAN license specified, and the MIT
  spot-checks appear only within the Living Wage Institute's
  citation allowance. The ACS, HUD, and Census boundary layers
  are public domain.
