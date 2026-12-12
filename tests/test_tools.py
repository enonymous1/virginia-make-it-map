"""Guards for build_site staging and init_project token replacement."""

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build_site  # noqa: E402
import check_site  # noqa: E402
import init_project  # noqa: E402

TOKEN_RE = re.compile(r"__[A-Z][A-Z_]*__")
VALUES = {
    "PROJECT_NAME": "My Site",
    "PROJECT_DESCRIPTION": "A test site",
    "GITHUB_OWNER": "myuser",
    "REPO_NAME": "my-site",
}


def copy_template(tmp_path):
    target = tmp_path / "copy"
    shutil.copytree(
        ROOT, target,
        ignore=shutil.ignore_patterns(
            ".git", "_site", "__pycache__", ".pytest_cache", ".ruff_cache"),
    )
    return target


def test_build_stages_only_site_files(tmp_path):
    output = tmp_path / "_site"
    staged = build_site.build(ROOT, output)
    names = {path.as_posix() for path in staged}
    assert names == {
        "index.html",
        "404.html",
        "favicon.svg",
        "robots.txt",
        "sitemap.xml",
        "assets/css/site.css",
        "assets/js/theme-picker.js",
    }
    assert not (output / "tools").exists()
    assert not (output / "README.md").exists()


def test_init_replaces_tokens_and_resets_changelog(tmp_path):
    target = copy_template(tmp_path)
    assert init_project.init(target, VALUES) == 0
    # Zero placeholder tokens anywhere in text files.
    for path in init_project.text_files(target):
        text = path.read_text(encoding="utf-8", errors="ignore")
        assert not TOKEN_RE.search(text), f"leftover token in {path}"
    index = (target / "index.html").read_text(encoding="utf-8")
    assert "My Site" in index
    assert "my-site-theme-mode" in index
    readme = (target / "README.md").read_text(encoding="utf-8")
    assert "github.com/myuser/my-site" in readme
    # README identity rewritten: heading, description, badges, live link.
    assert readme.startswith("# My Site\n")
    assert "\nA test site\n" in readme
    assert "github.com/myuser/my-site/actions/workflows/ci.yml/badge.svg" in readme
    assert "github.com/myuser/my-site/actions/workflows/pages.yml/badge.svg" in readme
    assert "https://myuser.github.io/my-site/" in readme
    # No template identity survives anywhere in the copy. Built
    # dynamically so this test file itself does not trip the scan.
    slug = "enonymous1" + "/" + "static-pages-template"
    pages = "enonymous1" + ".github.io/" + "static-pages-template"
    description = (
        "GitHub template for static Pages sites: vanilla HTML/CSS/JS, "
        "Light/Dark/Auto modes with five accessible color palettes, "
        "stdlib Python build/check/init tools, and a split "
        "validate/build/deploy Pages workflow."
    )
    for path in init_project.text_files(target):
        text = path.read_text(encoding="utf-8", errors="ignore")
        assert slug not in text, f"template slug left in {path}"
        assert pages not in text, f"template Pages host left in {path}"
        assert description not in text, f"template description left in {path}"
    # Theme defaults stay auto/slate unless flags say otherwise.
    for name in ["index.html", "404.html", "assets/js/theme-picker.js"]:
        text = (target / name).read_text(encoding="utf-8")
        assert 'DEFAULT_MODE = "auto"' in text, name
        assert 'DEFAULT_PALETTE = "slate"' in text, name
    changelog = (target / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [Unreleased]" in changelog
    assert "My Site" in changelog
    # Template-only file removed by default; init script kept.
    assert not (target / "TEMPLATE.md").exists()
    assert (target / "tools/init_project.py").exists()
    # The initialized copy still passes the site checks.
    assert check_site.check(target) == []


def test_init_keep_template_flag(tmp_path):
    target = copy_template(tmp_path)
    assert init_project.init(target, VALUES, keep_template=True) == 0
    assert (target / "TEMPLATE.md").exists()


def test_init_warns_and_changes_nothing_when_already_initialized(tmp_path):
    target = copy_template(tmp_path)
    assert init_project.init(target, VALUES) == 0
    changelog_before = (target / "CHANGELOG.md").read_text(encoding="utf-8")
    assert init_project.init(target, VALUES) == 0
    assert (target / "CHANGELOG.md").read_text(encoding="utf-8") == changelog_before


def test_init_mode_and_palette_defaults(tmp_path):
    target = copy_template(tmp_path)
    assert init_project.init(target, VALUES, mode="dark", palette="ocean") == 0
    for name in ["index.html", "404.html", "assets/js/theme-picker.js"]:
        text = (target / name).read_text(encoding="utf-8")
        assert 'DEFAULT_MODE = "dark"' in text, name
        assert 'DEFAULT_PALETTE = "ocean"' in text, name
        assert 'DEFAULT_MODE = "auto"' not in text, name
        assert 'DEFAULT_PALETTE = "slate"' not in text, name
    assert check_site.check(target) == []


def test_init_rejects_invalid_mode_and_palette():
    import pytest

    base = ["--name", "My Site", "--description", "Desc",
            "--owner", "myuser", "--repo", "my-site"]
    with pytest.raises(SystemExit):
        init_project.main(base + ["--mode", "bogus"])
    with pytest.raises(SystemExit):
        init_project.main(base + ["--palette", "bogus"])
