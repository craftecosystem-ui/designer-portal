import pathlib

from app.services import report_map


def test_the_map_reader_finds_its_assets_with_only_the_package_directory(monkeypatch):
    monkeypatch.setattr(report_map, "_repo_root", lambda: pathlib.Path("/nonexistent-checkout"))
    monkeypatch.delenv("REPORT_MAP_ASSET_DIR", raising=False)
    report_map._CACHE.clear()
    try:
        outline = report_map.india_rings()
        assert outline, "the coastline is what makes the figure a map of India rather than dots"
        assert sum(len(line) for line in outline) > 1000
        assert report_map.state_borders(), "state borders resolved to nothing"
        assert report_map.district_borders(), "district borders resolved to nothing"
    finally:
        report_map._CACHE.clear()


def test_a_map_still_renders_when_the_geometry_is_genuinely_absent(monkeypatch, tmp_path):
    monkeypatch.setattr(report_map, "_asset_dirs", lambda: [tmp_path])
    report_map._CACHE.clear()
    try:
        assert report_map.india_rings() == []
    finally:
        report_map._CACHE.clear()
