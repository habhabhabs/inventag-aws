"""Docs claims of v1.5.3 (the readable ``--create-html`` layout): the
sentences on the outputs page that the code decides, in all six languages.

The behaviours are proven in ``test_html_report.py`` and
``test_html_report_cli.py``; this file keeps the pages true to the code.
"""

import re
from pathlib import Path

import pytest

from inventag.reporting import html_report

ROOT = Path(__file__).resolve().parents[2]
LOCALES = ["en", "es", "fr", "zh-Hans", "zh-Hant", "ja"]


def _page(locale, name):
    if locale == "en":
        return (ROOT / "docs" / name).read_text()
    return (ROOT / "website" / "translations" / locale / "docs" / name).read_text()


@pytest.mark.parametrize("locale", LOCALES)
def test_the_outputs_page_names_the_overview_columns_and_the_limits(locale):
    page = _page(locale, "reference/outputs.md")
    section = page.split("{#html-report}" if locale != "en" else "## HTML report")[1]
    columns = list(html_report.OVERVIEW_COLUMNS)
    found = [c for c in columns if re.search(rf"\b{c}\b", section)]
    assert found == columns
    assert "**All fields**" in section
    assert f" {html_report.MAX_COLUMNS} " in section
    assert "768" in section and "1440" in section and "390" in section
    assert "`FIN-001: Stopped instance`" in section


def test_the_numbers_on_the_page_are_those_of_the_code():
    style = html_report._STYLE
    # 48rem at the default 16 px font size is 768 px
    assert "@media screen and (max-width: 48rem)" in style
    assert html_report.MAX_COLUMNS == 10
    assert html_report.TAGS_SHOWN == 3
    assert len(html_report.OVERVIEW_COLUMNS) == 7


@pytest.mark.parametrize("locale", LOCALES)
def test_the_status_row_says_only_chromium_was_checked(locale):
    page = _page(locale, "getting-started/status.md")
    (row,) = [
        line for line in page.splitlines() if line.startswith("| `--create-html`")
    ]
    assert "Chromium" in row
