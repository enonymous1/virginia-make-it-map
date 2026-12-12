# Data sources

Canonical CSVs live in `data/`; `data/site_data.json` is generated
by `tools/build_data.py` and never hand-edited. Exact URLs,
vintages, retrieval dates, upstream sizes, and SHA-256 hashes are
in `data/source_metadata.json`. Attribution and license terms are
in `data/NOTICE` and `data/LICENSE`.

| Layer | Source | Vintage | Geography | License |
| --- | --- | --- | --- | --- |
| Required income (primary) | EPI Family Budget Calculator, county file, Virginia extract (`epi_budgets.csv`, 1,330 rows) | 2026 edition, 2025 dollars | 133/133 localities × 10 household types | CC BY-NC-SA 4.0 |
| ALICE state anchors | United For ALICE Virginia Survival/Stability budget tables via Virginia Open Data (`alice_state_budgets.csv`) | 2024 | State average, 8 + 4 household types | Attribution; CKAN license not specified |
| ALICE hardship | United For ALICE county counts via Virginia Open Data (`alice_county.csv`) | 2010–2024 | 133/133 (134 in 2010/2012, pre-merger Bedford City) | Attribution; CKAN license not specified |
| Median income / rent | Census ACS 5-year summary files, B19013 + B25064 (`acs_context.csv`) | 2024 5-year | 133/133 with margins of error | Public domain |
| Fair Market Rents | HUD via Virginia Open Data (`hud_fmr.csv`) | FY2026 | 133/133 rows, 64 distinct rent areas | Public domain |
| Minimum wage | Virginia DOLI / Va. Code § 40.1-28.10 | 2026: $12.77/hour | State | Public |
| MIT spot-checks | MIT Living Wage Calculator county pages | Updated 2026-02-15 | 4 named localities only | ≤10-location citation allowance |
| Boundaries | Census county-equivalent boundaries via the companion virginia-sales-tax-map (`virginia-localities.geojson`, `map_paths.json`, `localities.csv`) | — | 133 localities | Same author |

Join key everywhere: 5-digit FIPS. `tools/validate_data.py`
enforces the guards (133/133 joins, 1,330 EPI rows, component
sums within $2, monotonicity, ALICE count sums, ACS/HUD sanity
bands, attribution present) and fails the build on violation.

## Licensing split (read before reusing)

- **Code: MIT** (`LICENSE`).
- **EPI-derived data: CC BY-NC-SA 4.0** (`data/LICENSE`) with
  attribution "Economic Policy Institute. 2026. Family Budget
  Calculator" and a changes note (Virginia subset; hourly and gap
  fields derived). Non-commercial only; ShareAlike applies to
  adaptations of the data. This site carries no ads, paywall, or
  sponsor solicitation for that reason.
- Other layers keep their sources' terms (see `data/NOTICE`).
