"""Docs claims of v1.5.1 (``--create-html``): each sentence on the pages that
the code decides is checked against the code, in all six languages.

The behaviours themselves are proven in ``test_html_report.py`` (writer) and
``test_html_report_cli.py`` (CLI under moto); this file keeps the pages true
to them.
"""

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
def test_the_csp_on_the_outputs_page_is_the_one_in_the_file(locale):
    page = _page(locale, "reference/outputs.md")
    assert f"`{html_report.CSP}`" in page


@pytest.mark.parametrize("locale", LOCALES)
def test_the_outputs_page_has_the_html_section_file_row_and_privacy_warning(locale):
    page = _page(locale, "reference/outputs.md")
    assert "{#html-report}" in page or locale == "en"
    if locale == "en":
        assert "\n## HTML report\n" in page
    assert "| `multi_account_bom_<timestamp>.html` | `--create-html` |" in page
    assert "`<account-id>_bom_<timestamp>.html`" in page
    assert page.count(":::warning") >= 1
    assert "```bash\ninventag --create-excel --create-html\n```" in page
    # the same sample as the generated English block
    sample = _page("en", "reference/outputs.md").split(
        "<!-- BEGIN EXAMPLE OUTPUT: outputs-html -->"
    )[1]
    first = sample.split("```", 2)[1]
    assert first in page


@pytest.mark.parametrize("locale", LOCALES)
def test_the_cli_page_lists_the_flag_and_the_excel_template_rule(locale):
    page = _page(locale, "reference/cli.md")
    rows = [line for line in page.splitlines() if line.startswith("| `--create-html`")]
    assert len(rows) == 1
    assert "multi_account_bom_<timestamp>.html" in rows[0]
    template = [
        line for line in page.splitlines() if line.startswith("| `--excel-template")
    ]
    assert "`--create-html`" in template[0]


@pytest.mark.parametrize("locale", LOCALES)
def test_the_status_page_has_the_limits_row(locale):
    page = _page(locale, "getting-started/status.md")
    rows = [line for line in page.splitlines() if line.startswith("| `--create-html`")]
    assert len(rows) == 1 and "`--policy`" in rows[0]
    assert "outputs.md#html-report" in rows[0]


def test_the_privacy_note_in_the_file_matches_the_page():
    page = _page("en", "reference/outputs.md")
    assert "Treat it like the Excel report." in page
    assert "Keep it private, as you keep the Excel report." in html_report.PRIVACY_NOTE


def _changelog_section(text, heading):
    """The body of ``## [heading]`` up to the next ``## [`` heading ("" if none)."""
    parts = text.split(f"\n## [{heading}]", 1)
    return parts[1].split("\n## [", 1)[0] if len(parts) == 2 else ""


def _home_of_the_flag(version):
    """[Unreleased] until v1.5.1 is cut, then [v1.5.1].

    The release job's version commit moves [Unreleased] into the new version's
    section and writes inventag/_version.py in the same commit, so the version
    says which section must hold the entry.
    """
    released = tuple(int(n) for n in version.split(".")) >= (1, 5, 1)
    return "v1.5.1" if released else "Unreleased"


def _assert_flag_under_added(text, version):
    home = _home_of_the_flag(version)
    section = _changelog_section(text, home)
    assert "### Added" in section, home
    assert "`--create-html`" in section.split("### Added", 1)[1], home


def test_the_changelog_lists_the_flag_under_added_in_its_release():
    """Valid before and after the version commit (the old test read [Unreleased]
    only, so it failed on main once v1.5.1 was released)."""
    from inventag._version import __version__

    _assert_flag_under_added((ROOT / "CHANGELOG.md").read_text(), __version__)


def test_the_changelog_check_holds_on_both_sides_of_the_version_commit():
    entry = "### Added\n\n- `--create-html`: writes the report as HTML.\n"
    before = f"# Changelog\n\n## [Unreleased]\n\n{entry}\n## [v1.5.0] - x\n"
    after = f"# Changelog\n\n## [Unreleased]\n\n## [v1.5.1] - y\n\n{entry}"
    _assert_flag_under_added(before, "1.5.0")
    _assert_flag_under_added(after, "1.5.1")
    _assert_flag_under_added(after + "\n## [v1.5.2] - z\n", "1.5.2")
    with pytest.raises(AssertionError):
        _assert_flag_under_added(after, "1.5.0")
    with pytest.raises(AssertionError):
        _assert_flag_under_added(before, "1.5.1")


SETS_NO_CONTENT_TYPE = {
    "en": "InvenTag sets no content type on the upload.",
    "es": "no fija ningún tipo de contenido en la subida.",
    "fr": "InvenTag ne définit aucun type de contenu lors de l’envoi.",
    "zh-Hans": "InvenTag 上传时不设置内容类型。",
    "zh-Hant": "InvenTag 上傳時不設定內容型別。",
    "ja": "InvenTag はアップロード時にコンテンツタイプを設定しません。",
}


@pytest.mark.parametrize("locale", LOCALES)
def test_the_page_says_the_upload_sets_no_content_type(locale):
    from inventag.core import s3_upload

    page = " ".join(_page(locale, "reference/outputs.md").split())
    assert SETS_NO_CONTENT_TYPE[locale] in page
    assert "text/html; charset=utf-8" not in page
    assert not hasattr(s3_upload, "CONTENT_TYPES")
