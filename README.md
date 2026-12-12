# What It Takes to Make It in Virginia

[![CI](https://github.com/enonymous1/virginia-make-it-map/actions/workflows/ci.yml/badge.svg)](https://github.com/enonymous1/virginia-make-it-map/actions/workflows/ci.yml)
[![Pages](https://github.com/enonymous1/virginia-make-it-map/actions/workflows/pages.yml/badge.svg)](https://github.com/enonymous1/virginia-make-it-map/actions/workflows/pages.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Data: CC BY-NC-SA 4.0](https://img.shields.io/badge/Data-CC%20BY--NC--SA%204.0-lightgrey.svg)](data/LICENSE)

Interactive choropleth map of the income a household needs to cover the basics in all 133 Virginia counties and independent cities, by household type, with component breakdowns and downloadable data. Downloadable is not the same as unrestricted: reuse terms vary by layer (the EPI-derived data is non-commercial CC BY-NC-SA 4.0, and the ALICE layers carry attribution with no CKAN license specified), so check the licensing split below before reusing anything.

Live site: https://enonymous1.github.io/virginia-make-it-map/

Companion to the [Virginia sales tax map](https://enonymous1.github.io/virginia-sales-tax-map/).

**Licensing split:** the code is MIT licensed. The EPI-derived data is
**CC BY-NC-SA 4.0** — Economic Policy Institute. 2026. Family Budget Calculator
(Virginia subset; hourly and gap fields derived). This is a
non-commercial site: no ads, paywall, or sponsor solicitation. See
[data/NOTICE](data/NOTICE) and [docs/data-sources.md](docs/data-sources.md).
Acknowledgment: the locality boundaries are U.S. Census Bureau
county-equivalent boundaries (public domain), reused via the
companion [Virginia sales tax map](https://enonymous1.github.io/virginia-sales-tax-map/)
project.

## What it looks like

| <img src="screenshots/desktop-dark.png" width="480" alt="The map on desktop, dark mode"> | <img src="screenshots/desktop-light.png" width="480" alt="The same map, light mode"> |
| --- | --- |

| <img src="screenshots/mobile-dark.png" width="300" alt="The map on a phone, dark mode"> | <img src="screenshots/mobile-light.png" width="300" alt="The same map, light mode"> |
| --- | --- |

Four screenshots — desktop and mobile, each in dark and light —
captured from the real site by `tools/capture_screenshots.py`;
`screenshots/manifest.json` records the commit they were taken at,
so a stale shot is detectable.

## What the map shows

- **Required income** — the EPI Family Budget Calculator 2026
  "modest yet adequate" budget (2025 dollars) for 10 household
  types (1–2 adults, 0–4 children at fixed ages; no infant care;
  both adults working; no savings). For 1 adult it runs from
  about $36,200 (Danville City) to $82,800 (Loudoun County), with
  a median locality near $48,600.
- **Gap vs median household income** — the budget minus the ACS
  2024 5-year median, with margins of error in the detail panel.
- **Share below the ALICE Threshold** — United For ALICE 2024
  hardship shares by locality, with history for 2010, 2012, 2014,
  2016, 2018, 2019, and 2021–2024 (not annual).

The page follows the companion sales-tax map's layout: a sticky
section nav (only the nav row pins on mobile) with scrollspy, a
full-width map card, and a locality card underneath it. Before a
selection the card shows the statewide picture (lowest/median/
highest locality, required income by household type, and the
distribution across all 133 localities); selecting a locality
fills it with the stacked seven-component budget, hourly
equivalent, income-scale and gap-vs-median charts against the ACS
median (with margin of error), the $12.77/hour Virginia minimum
wage for 2026 ($13.75/hour from 2027-01-01), and ALICE
state-average Survival/Stability anchors where ALICE publishes a
matching type — only 4 of the 10 household types have anchors
(1 adult, 2 adults, and 2 adults + 2 children have both Survival
and Stability; 1 adult + 1 child has Survival only; the other six
types have none) — plus what-another-child-costs and
below-ALICE-Threshold charts, HUD Fair Market Rent context, and a
citation line (source + vintage) under each heavy figure. Search
(with a clear button returning to the statewide summary; the map
legend outlines the range the selected locality — and each compare
locality — falls in), an A–Z index, compare-two with bar chart, deep links
(`?locality=spotsylvania-county&household=2p2c`), and folded
explainers covering why ALICE, EPI, and MIT disagree (MIT shown
for four spot-check localities within its citation allowance)
complete the page.

Methodology, assumptions, and caveats: [docs/methodology.md](docs/methodology.md).
Sources and provenance: [docs/data-sources.md](docs/data-sources.md) and
`data/source_metadata.json`. Refresh runbook: [docs/updating-data.md](docs/updating-data.md).

## Data

Canonical CSVs in `data/` (downloadable from the site):
`epi_budgets.csv` (133 × 10), `alice_county.csv`,
`alice_state_budgets.csv`, `acs_context.csv`, `hud_fmr.csv`,
`localities.csv`, plus boundaries
(`virginia-localities.geojson`, `map_paths.json`) and provenance
(`source_metadata.json`). `data/site_data.json` is
generated by `tools/build_data.py`; `tools/validate_data.py`
enforces build-failing guards (133/133 FIPS joins, component
sums, monotonicity, attribution). Monthly checkers probe upstream
sources and open one tracking issue — they never auto-commit
figures.

## Themes

The header picker has two groups: **Mode** (Light / Dark / Auto)
and **Palette** — five palettes, each with a light and a dark
variant, previewable live from the picker (swatches show the
palette's background, surface, and accent for the current mode).
Every palette's text, muted, and accent-text colors meet WCAG AA
contrast (at least 4.5:1) on its background, surface, and accent
in both modes; a test computes the ratios from the CSS tokens.
Ocean is this site's default palette.

| Palette | Light accent | Dark accent |
| --- | --- | --- |
| Slate | `#0b5cad` | `#4da3e8` |
| Ocean (default) | `#0e7490` | `#38bdf8` |
| Forest | `#2f7d32` | `#7bc96f` |
| Ember | `#b45309` | `#f59e0b` |
| Plum | `#7e22ce` | `#c084fc` |

## Local development

Serve the repo root (next-available-port rule; the printed URL is
the one to open):

```powershell
python tools/serve.py
```

## Checks

Install the dev tools first (pytest and the pinned ruff; the site
and tools themselves have no runtime dependencies), then run the
same gates CI runs. The JavaScript syntax checks need Node.

```powershell
pip install -r requirements-dev.txt
```

```powershell
python tools/validate_data.py
```

```powershell
python tools/build_data.py --check
```

```powershell
python tools/check_site.py
```

```powershell
python tools/build_site.py
```

```powershell
node --check assets/js/theme-picker.js
```

```powershell
node --check assets/js/app.js
```

```powershell
python -m pytest
```

```powershell
ruff check --no-cache tools/ tests/
```

## Deployment

Pushing to `main` runs CI and the Pages workflow (validate →
build → deploy as separate jobs; only staged site files are
published). See [docs/workflows.md](docs/workflows.md) for every
workflow and action used, with vendor, link, and typical usage.

First-push / deployment checklist:

1. Create the GitHub repository and push `main`. Until the repo
   exists, the CI/Pages badges at the top of this README do not
   resolve.
2. In the GitHub repo settings, set the Pages source to
   **GitHub Actions**. Until Pages is enabled and the first
   deploy finishes, the live-site link above does not resolve.
3. Enable **private vulnerability reporting** (repo **Security**
   tab → **Report a vulnerability** setup), so the reporting
   route in [SECURITY.md](SECURITY.md) actually works.
4. Confirm the badges and the live link resolve after the first
   CI and Pages runs complete.

## Project layout

```text
index.html                 map page
404.html                   not-found page
assets/css/site.css        styles, theming, scrollbars, ramp
assets/js/app.js           map application
assets/js/theme-picker.js  mode + palette picker
data/                      canonical CSVs, generated JSON, licenses
tools/                     stdlib-only Python tools
tests/                     pytest guards
docs/                      methodology, sources, updating, workflows
screenshots/               README shots + manifest
.github/                   workflows + Dependabot config
pyproject.toml             ruff/pytest configuration
requirements-dev.txt       dev-only tools (pytest, pinned ruff)
CHANGELOG.md               release history
CONTRIBUTING.md            contribution gates and ground rules
SECURITY.md                vulnerability reporting
LICENSE                    MIT license for the code
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Security reports:
[SECURITY.md](SECURITY.md).

## License

Code: [MIT](LICENSE). EPI-derived data:
[CC BY-NC-SA 4.0](data/LICENSE) with attribution in
[data/NOTICE](data/NOTICE). Other data keeps its sources' terms.
