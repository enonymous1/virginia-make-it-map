# Workflows

Every GitHub Actions workflow in this repo, and every action they
use, with vendor, link, and typical usage. Keep this file current
in the same commit that changes a workflow.

## Workflows

### CI — `.github/workflows/ci.yml`

Runs on pushes and pull requests to `main` (and manually). It
calls the reusable Check workflow; it has no steps of its own.
Concurrency cancels a still-running check when a newer push lands
on the same ref.

### Check — `.github/workflows/check.yml`

Reusable workflow (`workflow_call`) called by CI and by the Pages
validate job, so the checks exist in exactly one place. Steps:
checkout, set up Python 3.12, install the dev tools pinned in
`requirements-dev.txt` (pytest and ruff), lint the repo with ruff,
run pytest, run
`tools/validate_data.py` (build-failing data guards),
`tools/build_data.py --check` (generated JSON in sync),
`tools/check_site.py` (including the first-load payload budget),
smoke-test `tools/build_site.py`, set up Node 24, and syntax-check
the theme picker and app JavaScript.

### Pages — `.github/workflows/pages.yml`

Runs on pushes to `main` (and manually) in three separate jobs:

1. **validate** — calls the Check workflow.
2. **build** — stages only the site files into `_site/` via
   `tools/build_site.py` and uploads the Pages artifact.
3. **deploy** — deploys the artifact to GitHub Pages.

The jobs are separate on purpose: uploading the artifact and
deploying it from the same job can hit GitHub's "Found 0
artifact(s)" visibility transient, and a failed deploy job can be
re-run on its own without uploading a second artifact. (If a
re-run ever reports multiple `github-pages` artifacts, delete all
of that run's artifacts first, then re-run — or push a fresh
commit.)

The repo's Pages source must be set to **GitHub Actions** in
Settings → Pages.

### Check data updates — `.github/workflows/check-data-updates.yml`

Monthly (3rd) plus manual dispatch. Runs
`tools/check_updates.py`, which probes the EPI workbook hash,
ALICE/HUD CKAN metadata, the ACS summary-file directory, and the
Virginia DOLI minimum-wage page against
`data/source_metadata.json`. It never edits data: detected
changes or probe failures open or update one tracking issue
(stable title, searched first) pointing at the refresh runbook
in `docs/updating-data.md`.

### Check external links — `.github/workflows/check-links.yml`

Monthly (17th) plus manual dispatch. Runs `tools/check_links.py`
over `index.html`, `README.md`, `docs/*.md`, and
`data/site_data.json` (the official-source links). Bot-blocked
hosts on the documented allowlist (data.virginia.gov,
www.epi.org, www.unitedforalice.org, livingwage.mit.edu) report
as "blocked — verify by hand," not breakage. Broken links open or
update one tracking issue.

### Release — `.github/workflows/release.yml`

Runs on `v*.*.*` tags. The verify job checks the tag against the
newest `CHANGELOG.md` heading and re-runs the full gate — the same
steps as the Check workflow (ruff, pytest, data validation,
generated-data sync, site checks, staging smoke test, JS syntax
for both scripts), kept in step by hand because the tag check
means it cannot simply call the reusable workflow;
the release job then publishes a source zip (`git archive`) plus
`SHA256SUMS.txt` as a GitHub Release. Tags with a suffix
(`v1.0.0-rc.1`) are pre-releases — cut the rc first to prove the
workflow, then the real tag on the same commit.

### Dependabot — `.github/dependabot.yml`

Grouped monthly updates, one PR per ecosystem: GitHub Actions,
and pip for the dev-only tools pinned in `requirements-dev.txt`
(pytest, ruff). The site and `tools/` scripts themselves are
standard-library only and have no runtime dependencies to watch.

## Actions used

| Action | Vendor | Link | Typical usage |
| --- | --- | --- | --- |
| `actions/checkout@v7` | GitHub | https://github.com/actions/checkout | Check out the repository onto the runner. First step of almost every job. |
| `actions/setup-python@v7` | GitHub | https://github.com/actions/setup-python | Install a specific Python version (3.12 here) and put it on PATH. |
| `actions/setup-node@v7` | GitHub | https://github.com/actions/setup-node | Install a specific Node.js version (24 here), used for `node --check` on the site JavaScript. |
| `actions/configure-pages@v6` | GitHub | https://github.com/actions/configure-pages | Read the repo's Pages configuration and prepare the build job for a Pages deployment. |
| `actions/upload-pages-artifact@v5` | GitHub | https://github.com/actions/upload-pages-artifact | Package a directory (`_site/` here) as the `github-pages` artifact for the deploy job. Bump together with deploy-pages. |
| `actions/deploy-pages@v5` | GitHub | https://github.com/actions/deploy-pages | Deploy the uploaded `github-pages` artifact to GitHub Pages. Bump together with upload-pages-artifact. |
| `softprops/action-gh-release@v3` | softprops (community) | https://github.com/softprops/action-gh-release | Create the GitHub Release and attach the source zip + checksums in the release workflow. |

Version policy: major-version pins, bumped as Dependabot grouped
monthly PRs. `upload-pages-artifact` and `deploy-pages` always
move as a pair. The dev tools are pinned exactly in
`requirements-dev.txt` — the one place every workflow installs
from — so a pytest or ruff release cannot turn CI red on an
unrelated change.
