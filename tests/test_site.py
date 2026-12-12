"""Guards for the pages, theme picker, and workflows."""

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import check_site  # noqa: E402


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def test_check_site_passes():
    assert check_site.check(ROOT) == []


def test_both_pages_carry_theme_picker():
    for page in ["index.html", "404.html"]:
        text = read(page)
        assert '<meta name="color-scheme" content="light dark">' in text
        assert "data-theme-picker-button" in text
        assert text.count('role="menuitemradio"') == 8
        for mode in ["light", "dark", "auto"]:
            assert f'data-theme-option="{mode}"' in text
        for palette in ["slate", "ocean", "forest", "ember", "plum"]:
            assert f'data-palette-option="{palette}"' in text
        # Labelled Mode and Palette groups, swatches on palette items.
        assert 'aria-label="Mode"' in text
        assert 'aria-label="Palette"' in text
        assert text.count('class="palette-swatches"') == 5
        assert text.count('class="palette-swatch"') == 15
        # Auto + Slate are the markup defaults.
        assert 'data-theme-mode="auto"' in text
        assert 'data-palette="slate"' in text
        assert 'aria-checked="true" data-theme-option="auto"' in text
        assert 'aria-checked="true" data-palette-option="slate"' in text


def test_prepaint_script_stores_mode_not_resolved_theme():
    for page in ["index.html", "404.html"]:
        text = read(page)
        assert "localStorage.getItem" in text
        assert "data-theme-mode" in text
        assert "data-palette" in text
        assert 'var DEFAULT_MODE = "auto";' in text
        assert 'var DEFAULT_PALETTE = "slate";' in text
        assert "prefers-color-scheme: dark" in text


def test_theme_js_helpers_and_keyboard():
    js = read("assets/js/theme-picker.js")
    for marker in [
        "normalizeThemeMode",
        "normalizePalette",
        "resolveThemeMode",
        'var DEFAULT_MODE = "auto";',
        'var DEFAULT_PALETTE = "slate";',
        "localStorage.setItem",
        "ArrowDown",
        "ArrowUp",
        "Home",
        "End",
        "Escape",
        "addEventListener",
    ]:
        assert marker in js, marker
    # Stored values are the mode and palette name, normalized first.
    assert "setItem(STORAGE_KEY, applied.mode)" in js
    assert "setItem(PALETTE_STORAGE_KEY, applied.palette)" in js


def test_theme_js_pure_helpers_in_node():
    node = shutil.which("node")
    if node is None:
        return  # node --check in CI still covers syntax
    script = (
        "const t = require(process.argv[1]);"
        "const assert = require('assert');"
        "assert.strictEqual(t.normalizeThemeMode('dark'), 'dark');"
        "assert.strictEqual(t.normalizeThemeMode('bogus'), 'auto');"
        "assert.strictEqual(t.normalizeThemeMode(null), 'auto');"
        "assert.strictEqual(t.resolveThemeMode('auto', true), 'dark');"
        "assert.strictEqual(t.resolveThemeMode('auto', false), 'light');"
        "assert.strictEqual(t.resolveThemeMode('light', true), 'light');"
        "assert.strictEqual(t.resolveThemeMode('dark', false), 'dark');"
        "assert.strictEqual(t.normalizePalette('ocean'), 'ocean');"
        "assert.strictEqual(t.normalizePalette('bogus'), 'slate');"
        "assert.strictEqual(t.normalizePalette(null), 'slate');"
        "assert.strictEqual(t.DEFAULT_MODE, 'auto');"
        "assert.strictEqual(t.DEFAULT_PALETTE, 'slate');"
        "assert.strictEqual(t.PALETTES.length, 5);"
    )
    result = subprocess.run(
        [node, "-e", script, str(ROOT / "assets/js/theme-picker.js")],
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr


def test_scrollbar_styling_present():
    css = read("assets/css/site.css")
    assert "scrollbar-gutter: stable" in css
    assert "scrollbar-width: thin" in css
    assert "::-webkit-scrollbar" in css
    assert 'html[data-palette="slate"][data-theme="dark"]' in css


def test_no_external_assets():
    for page in ["index.html", "404.html"]:
        text = read(page)
        for ref in check_site.ASSET_REF.findall(text):
            assert not ref.startswith(("http://", "https://", "//")), ref


def test_pages_workflow_split_jobs():
    text = read(".github/workflows/pages.yml")
    jobs = check_site._job_blocks(text)
    assert {"validate", "build", "deploy"} <= set(jobs)
    assert "upload-pages-artifact" in jobs["build"]
    assert "deploy-pages" in jobs["deploy"]
    assert "deploy-pages" not in jobs["build"]
    assert "upload-pages-artifact" not in jobs["deploy"]


def test_pinned_action_versions():
    workflows = ""
    for path in sorted((ROOT / ".github/workflows").glob("*.yml")):
        workflows += path.read_text(encoding="utf-8")
    for action in check_site.EXPECTED_ACTIONS:
        assert action in workflows, action
    # No stale major versions of the paired Pages actions.
    assert not re.search(r"upload-pages-artifact@v[0-4][^0-9]", workflows)
    assert not re.search(r"deploy-pages@v[0-4][^0-9]", workflows)


def test_dependabot_grouped_monthly_actions_only():
    text = read(".github/dependabot.yml")
    assert "package-ecosystem: github-actions" in text
    assert "interval: monthly" in text
    assert "groups:" in text
    assert "package-ecosystem: pip" not in text


def test_hero_actions_flex_and_mobile_stack():
    assert 'class="hero-actions"' in read("index.html")
    css = read("assets/css/site.css")
    assert ".hero-actions {" in css
    assert "display: flex" in css
    assert "flex-wrap: wrap" in css
    assert "gap: 0.6rem" in css
    # Equal heights: both buttons carry a 1px border.
    assert "border: 1px solid transparent" in css
    assert "margin-right: 0.6rem" not in css
    # Narrow screens: stacked, full-width buttons.
    assert "@media (max-width: 30rem)" in css
    assert "flex-direction: column" in css
    assert ".hero-actions .button {" in css
    assert "width: 100%" in css


def test_standard_screenshot_set():
    import json

    expected = {
        "desktop-dark.png": ("dark", 1440, 900),
        "desktop-light.png": ("light", 1440, 900),
        "mobile-dark.png": ("dark", 390, 844),
        "mobile-light.png": ("light", 390, 844),
    }
    for name in expected:
        assert (ROOT / "screenshots" / name).is_file(), name
    manifest = json.loads(read("screenshots/manifest.json"))
    shots = {shot["file"]: shot for shot in manifest["shots"]}
    assert set(shots) == set(expected)
    for name, (theme, width, height) in expected.items():
        assert shots[name]["theme"] == theme
        assert shots[name]["width"] == width
        assert shots[name]["height"] == height
    readme = read("README.md")
    for name in expected:
        assert f"screenshots/{name}" in readme, name
    assert "screenshots/desktop.png" not in readme
    assert "screenshots/mobile.png" not in readme


# Canonical palette table, shared with the Flask dashboard template.
# Built so this file carries no template-identity strings for the
# init scan to trip over in a generated copy.
PALETTES = {
    "slate": {
        "light": ["#ffffff", "#f6f7f9", "#1a1d21", "#5b6470",
                  "#d9dee5", "#0b5cad", "#ffffff", "#b9c2cd"],
        "dark": ["#12161b", "#1b2129", "#e8ecf1", "#9aa7b5",
                 "#2c3540", "#4da3e8", "#0b1520", "#3d4855"],
    },
    "ocean": {
        "light": ["#f7fbfc", "#e8f3f5", "#12303a", "#3f6470",
                  "#c3dde3", "#0e7490", "#ffffff", "#9fc6cf"],
        "dark": ["#0a1a20", "#12262e", "#e0f2f5", "#93b8c2",
                 "#23434e", "#38bdf8", "#08222e", "#2e5563"],
    },
    "forest": {
        "light": ["#f9fbf7", "#edf4e8", "#1d2e1a", "#4a6444",
                  "#cfdfc6", "#2f7d32", "#ffffff", "#aec7a4"],
        "dark": ["#101a10", "#1a291a", "#e6f2e2", "#a3bfa0",
                 "#2e452c", "#7bc96f", "#10240f", "#3d5c3a"],
    },
    "ember": {
        "light": ["#fffaf5", "#fdf0e2", "#38220f", "#75563a",
                  "#ecd3b8", "#b45309", "#ffffff", "#dcb98f"],
        "dark": ["#1d130b", "#2a1d12", "#f7ead9", "#c9ab8a",
                 "#4a3421", "#f59e0b", "#2a1a05", "#63472a"],
    },
    "plum": {
        "light": ["#fcf9fd", "#f3eaf7", "#2e1a3a", "#644a75",
                  "#ddcbe8", "#7e22ce", "#ffffff", "#c4a8d9"],
        "dark": ["#1a1024", "#261838", "#f1e8fa", "#bda3d4",
                 "#402a5c", "#c084fc", "#240f38", "#553a75"],
    },
}
TOKEN_NAMES = ["--bg", "--surface", "--text", "--muted", "--border",
               "--accent", "--accent-text", "--scrollbar-thumb"]


def _palette_blocks(css):
    """Parse html[data-palette=..][data-theme=..] token blocks."""
    blocks = {}
    marker = 'html[data-palette="'
    for chunk in css.split(marker)[1:]:
        palette, rest = chunk.split('"][data-theme="', 1)
        theme, rest = rest.split('"]', 1)
        body = rest.split("{", 1)[1].split("}", 1)[0]
        tokens = {}
        for line in body.splitlines():
            line = line.strip().rstrip(";")
            if line.startswith("--") and ":" in line:
                name, value = line.split(":", 1)
                tokens[name.strip()] = value.strip()
        blocks[(palette, theme)] = tokens
    return blocks


def _luminance(hex_color):
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
              for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(first, second):
    high, low = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_palette_token_blocks_canonical_and_aa():
    blocks = _palette_blocks(read("assets/css/site.css"))
    assert set(blocks) == {(name, theme) for name in PALETTES
                           for theme in ("light", "dark")}
    for name, themes in PALETTES.items():
        for theme, values in themes.items():
            tokens = blocks[(name, theme)]
            for token_name, value in zip(TOKEN_NAMES, values):
                assert tokens[token_name] == value, (name, theme, token_name)
            # WCAG AA for every text-bearing pair.
            for fg, bg in [("--text", "--bg"), ("--text", "--surface"),
                           ("--muted", "--bg"), ("--muted", "--surface"),
                           ("--accent-text", "--accent")]:
                ratio = _contrast(tokens[fg], tokens[bg])
                assert ratio >= 4.5, (name, theme, fg, bg, round(ratio, 2))


def test_readme_presents_template_identity():
    slug = "enonymous1" + "/" + "static-pages-template"
    readme = read("README.md")
    assert readme.startswith("# " + "static-pages-template" + "\n")
    assert f"github.com/{slug}/actions/workflows/ci.yml/badge.svg" in readme
    assert f"github.com/{slug}/actions/workflows/pages.yml/badge.svg" in readme
    assert "https://" + "enonymous1" + ".github.io/" + \
        "static-pages-template/" in readme
    # No placeholder tokens left in the README to break the badges.
    assert not re.search(r"__[A-Z][A-Z_]*__", readme)
    # Themes section lists every palette with both accent hexes.
    assert "## Themes" in readme
    for name, themes in PALETTES.items():
        assert name.capitalize() in readme
        assert themes["light"][5] in readme
        assert themes["dark"][5] in readme
