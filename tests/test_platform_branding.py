"""/dashboard must render the platform name/subtitle saved in System Control.

The header used to be filled by a client-side fetch, so a refresh could show the
previous (or default) text. The saved values are now baked into the served HTML
without data-i18n attributes (a custom name is not a translation key), and
clearing both fields must bring the bilingual defaults back.
"""
import re

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(app):
    return TestClient(app)


def _save(client, name, subtitle):
    resp = client.put("/config/control/settings", json={
        "platform_name": name,
        "platform_subtitle": subtitle,
    })
    assert resp.status_code == 200, resp.text
    return resp.json()


def _element_text(html, element_id, tag):
    match = re.search(
        r'id="' + element_id + r'"[^>]*>(.*?)</' + tag + r'>', html, re.S)
    assert match, element_id + " missing from /dashboard"
    return match.group(1)


def test_saved_name_and_subtitle_are_rendered(client):
    _save(client, "Bayan AI", "Health Indicators Analysis")
    html = client.get("/dashboard").text

    assert "<title>Bayan AI</title>" in html
    assert _element_text(html, "headerTitle", "span") == "Bayan AI"
    assert _element_text(html, "headerSubtitle", "div") == "Health Indicators Analysis"
    # No i18n key on the baked elements: the language toggle would otherwise
    # translate the built-in text back over the saved name.
    assert 'id="headerTitle" data-i18n' not in html
    assert 'id="headerSubtitle" data-i18n' not in html


def test_clearing_the_fields_restores_defaults(client):
    _save(client, "Bayan AI", "Health Indicators Analysis")
    _save(client, "", "")

    html = client.get("/dashboard").text

    assert 'data-i18n="Maternal & Neonatal Data Quality System"' in html
    assert 'data-i18n="Maternal & Neonatal Health Indicators Analysis"' in html
    assert "Maternal &amp; Neonatal Data Quality System" in html
    assert _element_text(html, "headerTitle", "span") == "نظام جودة بيانات صحة الأم والوليد"
    assert _element_text(html, "headerSubtitle", "div") == "تحليل مؤشرات صحة الأم والوليد"
