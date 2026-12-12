# Updating the data

Checkers open **one tracking issue** and never auto-commit
figures. A human reviews every refresh; year-over-year locality
moves over 15% get eyeballed before accepting.

## Cadence and probes

| Source | Cadence | Probe (`tools/check_updates.py`) | Refresh |
| --- | --- | --- | --- |
| EPI Family Budget Calculator | Annual, March | Workbook download, size + SHA-256 vs `source_metadata.json` | Re-extract Virginia rows (below) |
| ALICE Virginia | Annual, data year lags ~2 years | CKAN package metadata for both datasets | Re-download XLSX files, re-extract |
| HUD Fair Market Rents | Annual, fall (FY starts Oct 1) | CKAN package metadata | Re-download FY file, re-extract; area count must stay explained (64 in FY2026) |
| ACS 5-year | Annual, December | Summary-file directory for the new year | Re-download B19013/B25064 `.dat` files |
| Virginia minimum wage | January / General Assembly | DOLI page hash | Verify rate by hand; edit `MIN_WAGE_HOURLY` in `tools/build_data.py` + methodology |
| MIT spot-checks | Annual, end of Q1 | Manual (4 county pages) | Update `MIT_SPOTCHECKS` in `tools/build_data.py`, dated |

`check-data-updates.yml` runs monthly on the 3rd;
`check-links.yml` runs monthly on the 17th. Some hosts
(data.virginia.gov, www.epi.org, unitedforalice.org) bot-block
datacenter probes with HTTP 403; the link checker reports those
as "blocked — verify by hand," not breakage.

## Refresh procedure (any layer)

1. Download the new upstream file. Record URL, vintage, byte
   size, and SHA-256 in `data/source_metadata.json`. **Do not
   commit the 8 MB national EPI workbook** — Virginia extract
   only.
2. Regenerate the canonical CSV with the same columns (FIPS
   first, sorted by FIPS; locality names canonical from
   `data/localities.csv`). EPI column mapping: Housing→housing,
   Childcare→childcare, Food→food, Transportation→transportation,
   Healthcare→health_care, "Other Necessities "→other_necessities,
   Taxes→taxes, Total→total (annual block).
3. Run the gates, unpiped:
   `python tools/validate_data.py`,
   `python tools/build_data.py`,
   `python -m pytest`,
   `ruff check --no-cache tools/ tests/`,
   `python tools/check_site.py`.
4. Eyeball the diff: any locality total moving more than 15%
   year-over-year, any guard whitelist change, and the four
   spot-check localities (Spotsylvania, Arlington, Tazewell,
   Danville City) against the source.
5. Update vintages in `index.html` copy, `docs/methodology.md`,
   and `docs/data-sources.md` in the same commit. Bump the
   cache-bust query (`?v=YYYYMMDD-NN`) on CSS/JS if they changed.
6. Re-capture screenshots if the page changed
   (`python tools/capture_screenshots.py`) and update
   `screenshots/manifest.json` via the tool.
7. Close the tracking issue from the commit message.

## Permission-pending layers

ALICE county budgets and a full MIT layer are **not** scraped.
If United Ways of Virginia grants data access or MIT grants a
license, add them as new canonical CSVs with their own
`source_metadata.json` entries, guards, and tier labels — and
update `data/NOTICE` in the same commit.
