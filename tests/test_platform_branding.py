"""/dashboard must render the platform name/subtitle saved in System Control.

The header used to be filled by a client-side fetch, so a refresh could show the
previous (or default) text. The saved values are now baked into the served HTML
without data-i18n attributes (a custom name is not a translation key), and
clearing both fields must bring the bilingual defaults back. The same saved
branding must appear in the exported PDF/Excel reports, not a hard-coded name.
"""
import io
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


def _seed_report_month(db_session):
    """A hospital-month with a stored score, enough for both exports."""
    from app.models import Hospital, QualityScore

    hospital = Hospital(name="Export Branding Hospital")
    db_session.add(hospital)
    db_session.flush()
    db_session.add(QualityScore(
        hospital_id=hospital.id,
        month="2026-03",
        score=91.0,
        rule_compliance=95.0,
        completeness=90.0,
        consistency=88.0,
        outlier_penalty=5.0,
    ))
    db_session.commit()
    return hospital


def _export_rows(client, hospital_id):
    import openpyxl

    resp = client.get(f"/reports/export/{hospital_id}/excel",
                      params={"month": "2026-03"})
    assert resp.status_code == 200, resp.text
    workbook = openpyxl.load_workbook(io.BytesIO(resp.content))
    return list(workbook.active.iter_rows(values_only=True))


def test_excel_export_uses_the_saved_platform_name(client, db_session):
    _save(client, "Bayan AI", "Health Indicators Analysis")
    hospital = _seed_report_month(db_session)

    rows = _export_rows(client, hospital.id)

    assert rows[0][0] == "Bayan AI"
    assert rows[1][0] == "Health Indicators Analysis"


def test_excel_export_falls_back_to_the_default_name(client, db_session):
    _save(client, "", "")
    hospital = _seed_report_month(db_session)

    rows = _export_rows(client, hospital.id)

    assert rows[0][0] == "Maternal & Neonatal Data Quality System"
    assert rows[1][0] == "Maternal & Neonatal Health Indicators Analysis"


def test_pdf_export_carries_the_saved_platform_name(client, db_session):
    _save(client, "Bayan AI", "Health Indicators Analysis")
    hospital = _seed_report_month(db_session)

    resp = client.get(f"/reports/export/{hospital.id}/pdf",
                      params={"month": "2026-03"})

    assert resp.status_code == 200, resp.text
    assert resp.content.startswith(b"%PDF")
    # The document title/author metadata is the brand, so a reader's window and
    # the print dialog show the platform name, not the old product name.
    assert b"Bayan AI" in resp.content
    assert b"HEALTH-ai" not in resp.content
