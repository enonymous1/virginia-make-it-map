# Changelog

All notable changes to What It Takes to Make It in Virginia are documented here.
The format follows Keep a Changelog, and versions follow
Semantic Versioning where the project is versioned.

## [Unreleased]

### Fixed

- Pre-push review fixes: ALICE state anchors now use the
  school-age budget variants matching EPI child ages, with the
  4-of-10 household-type anchor coverage disclosed; the
  `alice_county.csv` threshold columns are documented as
  household-mix-weighted download-only fields; data licensing
  files name `data/site_data.json` (not a nonexistent
  `epi_budgets.json`); the DOLI minimum-wage link and the
  $13.75/hour rate from 2027-01-01 are documented; checker
  years derive from `data/source_metadata.json`; and the
  contributor/CI gate list, deployment checklist, and data
  refresh runbook (prior-vintage archiving, README headline
  figures) were completed.

## 1.0.0 - 2026-12-11

### Added

- Choropleth of all 133 Virginia localities colored by required
  gross income (EPI Family Budget Calculator 2026, 2025 dollars)
  for 10 household types, with fixed color breaks across types.
- Gap-vs-median-income and ALICE below-threshold-share layers.
- Locality detail panel: stacked seven-component budget, hourly
  equivalent, income-scale strip (ACS median with MOE, minimum
  wage, ALICE state anchors), child delta, rank, HUD FMR context.
- Search combobox, A-Z index, compare-two, deep links.
- Explainers: how to read, why ALICE/EPI/MIT disagree (four MIT
  spot-check localities), definitions, methodology, provenance,
  data downloads.
- Canonical CSVs with build-failing validation guards, generated
  site payload with an enforced gzip budget, monthly data/link
  checkers that open one tracking issue and never auto-commit.
- Light/Dark/Auto theme picker with five palettes (Ocean
  default), themed scrollbars, split validate/build/deploy Pages
  workflow, standard four-screenshot set.
- Licensing split: code MIT, EPI-derived data CC BY-NC-SA 4.0.
