# What It Takes to Make It in Virginia

[![CI](https://github.com/enonymous1/virginia-make-it-map/actions/workflows/ci.yml/badge.svg)](https://github.com/enonymous1/virginia-make-it-map/actions/workflows/ci.yml)
[![Pages](https://github.com/enonymous1/virginia-make-it-map/actions/workflows/pages.yml/badge.svg)](https://github.com/enonymous1/virginia-make-it-map/actions/workflows/pages.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Interactive choropleth map of the income a household needs to cover the basics in all 133 Virginia counties and independent cities, by household type, with component breakdowns and open data.

Live site: https://enonymous1.github.io/virginia-make-it-map/

## What it looks like

| <img src="screenshots/desktop-dark.png" width="480" alt="The template home page on desktop, dark mode"> | <img src="screenshots/desktop-light.png" width="480" alt="The same page, light mode"> |
| --- | --- |

| <img src="screenshots/mobile-dark.png" width="300" alt="The template home page on a phone, dark mode"> | <img src="screenshots/mobile-light.png" width="300" alt="The template home page on a phone, light mode"> |
| --- | --- |

Four screenshots — desktop and mobile, each in dark and light —
captured from the real site by `tools/capture_screenshots.py`;
`screenshots/manifest.json` records the commit they were taken at,
so a stale shot is detectable.

## Features

- Light / Dark / Auto theme picker with five color palettes
  (Auto follows the OS live, an explicit pick is remembered, no
  flash on load). See [Themes](#themes).
- Plain HTML, CSS, and JavaScript — no framework, no build step,
  no external requests.
- Python tools are standard-library only: build, check, init, and
  screenshot capture need nothing installed.
- GitHub Pages deployment with validate / build / deploy as
  separate workflow jobs; only staged site files are published.

## Themes

The header picker has two groups: **Mode** (Light / Dark / Auto)
and **Palette** — five palettes, each with a light and a dark
variant, previewable live from the picker (swatches show the
palette's background, surface, and accent for the current mode).
Every palette's text, muted, and accent-text colors meet WCAG AA
contrast (at least 4.5:1) on its background, surface, and accent
in both modes; a test computes the ratios from the CSS tokens.

| Palette | Light accent | Dark accent |
| --- | --- | --- |
| Slate (default) | `#0b5cad` | `#4da3e8` |
| Ocean | `#0e7490` | `#38bdf8` |
| Forest | `#2f7d32` | `#7bc96f` |
| Ember | `#b45309` | `#f59e0b` |
| Plum | `#7e22ce` | `#c084fc` |

A generated project picks its defaults at init time, for example
`--mode dark --palette ocean` on `tools/init_project.py`; a
visitor's own picker choice still wins over the project default.

## Local development

Serve the repo root with any static server. One option, single
line and PowerShell-safe:

```powershell
python -m http.server 8000
```

Then open http://127.0.0.1:8000/ in a browser. If port 8000 is
taken, pick another number; nothing here depends on the port.

## Checks

```powershell
python tools/check_site.py
```

```powershell
python tools/build_site.py
```

```powershell
python -m pytest
```

`check_site.py` validates required files, internal links/assets,
the theme picker markup on both pages, the Pages split-jobs rule,
and that no page loads an external asset. `build_site.py` stages
only the publishable files into `_site/`.

## Deployment

Pushing to `main` runs CI and the Pages workflow. In the GitHub
repo settings, Pages source must be set to **GitHub Actions**.
See [docs/workflows.md](docs/workflows.md) for every workflow and
action used, with vendor, link, and typical usage.

## Project layout

```text
index.html               home page
404.html                 not-found page
assets/css/site.css      styles, theming, scrollbars
assets/js/theme-picker.js  mode + palette picker
tools/                   stdlib-only Python tools
tests/                   pytest guards
docs/workflows.md        workflow/action reference
screenshots/             README shots + manifest
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Security reports:
[SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
