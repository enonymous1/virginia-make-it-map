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
| Virginia minimum wage | January / General Assembly | [DOLI payment-of-wage page](https://doli.virginia.gov/programs/labor-law/payment-of-wage/) hash | Verify rate by hand ($12.77/hour for 2026; $13.75/hour from 2027-01-01); edit `MIN_WAGE_HOURLY` in `tools/build_data.py` and every place the rate is stated: `index.html`, `README.md`, `docs/methodology.md`, `docs/data-sources.md`, plus a `CHANGELOG.md` entry under Unreleased |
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
2. **Archive the prior vintage before overwriting anything.**
   Copy the outgoing canonical CSV(s) for that source, plus
   `data/source_metadata.json` as it stood, into
   `data/history/<source>-<vintage>/` (for example
   `data/history/epi-2026/`, `data/history/alice-county-2024/`).
   The snapshot is the extracted canonical data and its
   provenance record, not the raw upstream file (the national
   EPI workbook stays uncommitted). History policy: every
   vintage this project has published gets a snapshot before it
   is replaced, so any figure ever shown stays reproducible
   from the repo; vintages from before this policy that were
   never held are not backfilled or reconstructed — the first
   snapshot for a source is simply the vintage current when
   its first refresh happens. Note that `tools/build_site.py`
   stages all of `data/`, so a snapshot is published with the
   site unless the staging allowlist is changed in the same
   commit — decide that explicitly rather than by accident.
3. Regenerate the canonical CSV with the same columns (FIPS
   first, sorted by FIPS; locality names canonical from
   `data/localities.csv`). EPI column mapping: Housing→housing,
   Childcare→childcare, Food→food, Transportation→transportation,
   Healthcare→health_care, "Other Necessities "→other_necessities,
   Taxes→taxes, Total→total (annual block).
4. Update the checker constants in the same commit.
   `tools/check_updates.py` derives its probe years, URLs, and
   recorded figures (next EPI edition, next ACS year, recorded
   minimum wage) from `data/source_metadata.json`, so the step
   is: make sure the metadata vintage fields you just updated
   are the ones the checker reads, then grep the checker for
   the old year/rate to catch anything still hardcoded, and run
   `python tools/check_updates.py --offline` to confirm the
   probe plan names the new vintage. A checker still probing
   the old edition reports "no change" forever. Also update the
   recorded baselines the checker diffs against (CKAN
   `metadata_modified` + resource lists for ALICE/HUD, and
   `displayed_hourly` for the minimum wage) in the same commit,
   or the checker will correctly keep firing after the refresh.
5. Run the gates, unpiped (install dev tools first with
   `pip install -r requirements-dev.txt`):
   `python tools/validate_data.py`,
   `python tools/build_data.py`,
   `python tools/build_data.py --check`,
   `python tools/check_site.py`,
   `python tools/build_site.py`,
   `node --check assets/js/theme-picker.js`,
   `node --check assets/js/app.js`,
   `python -m pytest`,
   `ruff check --no-cache tools/ tests/`.
6. Eyeball the diff: any locality total moving more than 15%
   year-over-year, any guard whitelist change, and the four
   spot-check localities (Spotsylvania, Arlington, Tazewell,
   Danville City) against the source.
7. Update vintages in `index.html` copy, `docs/methodology.md`,
   and `docs/data-sources.md` in the same commit — and the
   **README headline figures** (the 1-adult range and median
   locality, the minimum-wage rate, the ALICE history years),
   recomputed from the new CSV rather than carried over. A
   minimum-wage refresh additionally touches `index.html`,
   `README.md`, and `CHANGELOG.md` (see the cadence table).
   Add a `CHANGELOG.md` entry under Unreleased for any refresh.
   Bump the cache-bust query (`?v=YYYYMMDD-NN`) on CSS/JS if
   they changed.
8. Re-capture screenshots if the page changed
   (`python tools/capture_screenshots.py`) and update
   `screenshots/manifest.json` via the tool.
9. Close the tracking issue from the commit message.

## Permission-pending layers

ALICE county budgets and a full MIT layer are **not** scraped.
If United Ways of Virginia grants data access or MIT grants a
license, add them as new canonical CSVs with their own
`source_metadata.json` entries, guards, and tier labels — and
update `data/NOTICE` in the same commit.
