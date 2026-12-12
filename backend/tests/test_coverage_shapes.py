from __future__ import annotations

import json
import pathlib

import pytest

from app.services import coverage

ROOT = pathlib.Path(__file__).resolve().parents[2]
SHAPES = ROOT / "frontend" / "public" / "boundaries" / "district-shapes.json"


@pytest.fixture(scope="module")
def shapes() -> dict:
    if not SHAPES.is_file():
        pytest.skip("no district-shapes.json in this checkout")
    return json.loads(SHAPES.read_text(encoding="utf-8"))


def test_the_server_centroids_are_the_web_centroids(shapes):
    server = coverage.centroids()
    assert server, "backend/app/data/boundaries/district-centroids.json is missing"
    for row in shapes["districts"]:
        assert server[row["lgd"]] == tuple(row["centroid"])
