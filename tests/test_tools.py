"""Guards for build_site staging (allowlist contract)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build_site  # noqa: E402


def test_build_stages_only_site_files(tmp_path):
    output = tmp_path / "_site"
    staged = build_site.build(ROOT, output)
    names = {path.as_posix() for path in staged}
    assert "index.html" in names
    assert "assets/js/app.js" in names
    assert "data/site_data.json" in names
    assert "data/epi_budgets.csv" in names
    assert "data/LICENSE" in names
    assert not (output / "tools").exists()
    assert not (output / "tests").exists()
    assert not (output / "README.md").exists()
    assert not (output / ".github").exists()


def test_check_links_collects_site_data_source_urls():
    # Official-source links live in generated data/site_data.json
    # (meta.sources); the checker must scan them, or a dead source
    # URL ships unscanned. Offline: extraction only, no probing.
    import check_links
    import json

    sources_path = ROOT / "data" / "site_data.json"
    assert sources_path in check_links.link_sources()
    payload = json.loads(sources_path.read_text(encoding="utf-8"))
    source_urls = [s["url"] for s in payload["meta"]["sources"]]
    assert source_urls  # guard is meaningless on an empty list
    found = check_links.extract_links(check_links.link_sources())
    for url in source_urls:
        assert url in found, url
        assert "data/site_data.json" in found[url], url
    # Identity is this repo's, not the tax map's it was copied from.
    assert "virginia-make-it-map" in check_links.USER_AGENT
    assert "virginia-sales-tax-map" not in check_links.USER_AGENT
