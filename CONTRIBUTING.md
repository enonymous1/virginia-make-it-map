# Contributing

Thanks for helping improve What It Takes to Make It in Virginia.

## Before you open a pull request

Install the dev tools first (pytest and the pinned ruff; the site
and tools themselves have no runtime dependencies), then run the
same gates CI runs (`.github/workflows/check.yml`; single-line
commands, PowerShell-safe). The JavaScript syntax checks need
Node.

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

## Ground rules

- The site stays dependency-free: plain HTML/CSS/JS, no external
  assets, Python tools standard-library only. A change that adds
  a dependency needs to argue for itself in the PR description.
- Keep the theme picker behavior intact: Light/Dark/Auto, Auto
  follows the OS live, the stored value is the mode, no flash on
  load. The tests guard the markup; behavior changes need test
  updates in the same PR.
- Keep the Pages workflow split into validate / build / deploy
  jobs. See `docs/workflows.md` for why, and update that file in
  the same commit as any workflow change.
- Recapture README screenshots when the UI changes visibly:

```powershell
python tools/capture_screenshots.py
```

- Add a CHANGELOG entry under Unreleased for user-visible
  changes.
