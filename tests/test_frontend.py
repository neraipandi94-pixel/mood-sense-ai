"""Frontend page and asset serving tests."""

import pytest

PAGES = [
    "/", "/login", "/signup", "/forgot-password", "/reset-password",
    "/dashboard", "/analyzer", "/history", "/saved", "/analytics",
    "/profile", "/settings", "/result", "/privacy", "/terms", "/contact",
]


@pytest.mark.parametrize("path", PAGES)
def test_page_served(client, path):
    r = client.get(path)
    assert r.status_code == 200, path
    assert "<html" in r.text.lower()
    assert "\ufffd" not in r.text


def test_static_assets(client):
    for asset in (
        "/static/css/moodsense.css", "/static/js/core.js", "/static/js/auth.js",
        "/static/js/landing.js", "/static/js/pages.js", "/static/assets/chart.umd.min.js",
    ):
        r = client.get(asset)
        assert r.status_code == 200, asset
        assert len(r.content) > 100


def test_landing_contains_expected_copy(client):
    html = client.get("/").text
    assert "Words talk." in html and "Faces tell." in html
    assert "How does your sentence feel?" in html
    assert "face-api" in html
    assert "/analyzer" in html


def test_docs_available(client):
    assert client.get("/docs").status_code == 200
    assert "/api/analyze" in client.get("/openapi.json").text
