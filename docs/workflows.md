# Workflows

Every GitHub Actions workflow in this repo, and every action they
use, with vendor, link, and typical usage. Keep this file current
in the same commit that changes a workflow.

## Workflows

### CI — `.github/workflows/ci.yml`

Runs on pushes and pull requests to `main` (and manually). It
calls the reusable Check workflow; it has no steps of its own.

### Check — `.github/workflows/check.yml`

Reusable workflow (`workflow_call`) called by CI and by the Pages
validate job, so the checks exist in exactly one place. Steps:
checkout, set up Python 3.12, install pytest and the pinned ruff,
run pytest, lint `tools/` and `tests/` with ruff, run
`tools/check_site.py`, smoke-test `tools/build_site.py`, set up
Node 24, and syntax-check the theme picker JavaScript.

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

### Dependabot — `.github/dependabot.yml`

Grouped monthly updates for GitHub Actions only. There is no pip
ecosystem entry because the Python tools are standard-library
only; add one (grouped monthly) if a dependency ever lands.

## Actions used

| Action | Vendor | Link | Typical usage |
| --- | --- | --- | --- |
| `actions/checkout@v7` | GitHub | https://github.com/actions/checkout | Check out the repository onto the runner. First step of almost every job. |
| `actions/setup-python@v7` | GitHub | https://github.com/actions/setup-python | Install a specific Python version (3.12 here) and put it on PATH. |
| `actions/setup-node@v7` | GitHub | https://github.com/actions/setup-node | Install a specific Node.js version (24 here), used for `node --check` on the site JavaScript. |
| `actions/configure-pages@v6` | GitHub | https://github.com/actions/configure-pages | Read the repo's Pages configuration and prepare the build job for a Pages deployment. |
| `actions/upload-pages-artifact@v5` | GitHub | https://github.com/actions/upload-pages-artifact | Package a directory (`_site/` here) as the `github-pages` artifact for the deploy job. Bump together with deploy-pages. |
| `actions/deploy-pages@v5` | GitHub | https://github.com/actions/deploy-pages | Deploy the uploaded `github-pages` artifact to GitHub Pages. Bump together with upload-pages-artifact. |

Version policy: major-version pins, bumped as Dependabot grouped
monthly PRs. `upload-pages-artifact` and `deploy-pages` always
move as a pair. Ruff is pinned exactly (`ruff==0.17.6`) in the
Check workflow so a lint release cannot turn CI red on an
unrelated change.
