"""The documentation site's languages: every place that lists them lists the
same six (English, Simplified Chinese, Traditional Chinese, Spanish, French
and Japanese), and every translated language has its UI strings and pages.

Adding a language means touching each of these places; this file fails until
all of them name it. Reads files only; no site build.
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "website"
TRANSLATED = ("zh-Hans", "zh-Hant", "es", "fr", "ja")
ALL = ("en",) + TRANSLATED


def _read(rel):
    return (SITE / rel).read_text(encoding="utf-8")


def test_the_config_lists_six_languages_with_labels_and_html_lang():
    config = _read("docusaurus.config.ts")
    locales = re.search(r"locales: \[([^\]]*)\]", config).group(1)
    assert re.findall(r"'([\w-]+)'", locales) == list(ALL)
    assert "ja: {label: '日本語', htmlLang: 'ja'}" in config
    og = config[
        config.index("const OG_LOCALES") : config.index(
            "};", config.index("const OG_LOCALES")
        )
    ]
    assert "ja: 'ja_JP'" in og
    assert len(re.findall(r"^\s+'?[\w-]+'?: '\w\w_\w\w'", og, re.M)) == len(ALL)


def test_search_indexes_japanese():
    config = _read("docusaurus.config.ts")
    language = re.search(r"language: \[([^\]]*)\]", config).group(1)
    assert re.findall(r"'(\w+)'", language) == ["en", "zh", "es", "fr", "ja"]


@pytest.mark.parametrize("locale", TRANSLATED)
def test_each_language_has_its_sitemap(locale):
    url = f"https://habhabhabs.github.io/inventag-aws/{locale}/sitemap.xml"
    assert f"<loc>{url}</loc>" in _read("static/sitemap-index.xml")
    assert f"Sitemap: {url}" in _read("static/robots.txt")


@pytest.mark.parametrize(
    "rel",
    [
        "scripts/assemble-locales.mjs",
        "src/address/addressLocale.tsx",
        "src/theme/Footer/index.tsx",
        "src/theme/NotFound/Content/index.tsx",
    ],
)
def test_each_address_locale_list_has_the_five_translations(rel):
    source = _read(rel)
    match = re.search(r"LOCALES = \[([^\]]*)\]", source)
    assert re.findall(r"'([\w-]+)'", match.group(1)) == list(TRANSLATED)


@pytest.mark.parametrize(
    "rel", ["src/address/addressLocale.tsx", "src/theme/Footer/index.tsx"]
)
def test_each_address_loader_imports_the_japanese_files(rel):
    source = _read(rel)
    assert "ja: async () => ({" in source
    assert "@site/i18n/ja/code.json" in source


def test_the_404_page_and_read_aloud_speak_japanese():
    assert "  ja: {\n    title: 'ページが見つかりません'," in _read(
        "src/theme/NotFound/Content/index.tsx"
    )
    assert "ja: 'ja-JP'," in _read("src/components/docs/ReadAloud.tsx")
    assert ":lang(ja) .theme-doc-toc-desktop::before" in _read("src/css/docs-ui.css")


def test_link_and_a11y_checks_know_every_language():
    links = _read("scripts/check-links.mjs")
    assert "(zh-Hans|zh-Hant|es|fr|ja)" in links
    a11y = _read("scripts/check-a11y.mjs")
    assert "['', '/fr', '/es', '/zh-Hans', '/zh-Hant', '/ja']" in a11y
    assert "['fr', 'es', 'zh-Hans', 'zh-Hant', 'ja']" in a11y


def test_ci_local_offers_every_translated_language():
    source = (ROOT / "scripts" / "dev" / "ci_local.py").read_text(encoding="utf-8")
    assert 'LOCALES = ("zh-Hans", "zh-Hant", "es", "fr", "ja")' in source


def test_the_current_version_word_is_translated_for_japanese():
    source = _read("scripts/sync-i18n.mjs")
    assert "ja: '最新'" in source


@pytest.mark.parametrize("locale", TRANSLATED)
def test_each_language_has_its_ui_strings(locale):
    base = SITE / "i18n" / locale
    english = json.loads((SITE / "i18n" / "fr" / "code.json").read_text("utf-8"))
    code = json.loads((base / "code.json").read_text("utf-8"))
    assert set(code) == set(english)
    for rel in (
        "docusaurus-theme-classic/navbar.json",
        "docusaurus-theme-classic/footer.json",
        "docusaurus-plugin-content-docs/current.json",
        "docusaurus-plugin-content-pages/privacy.md",
    ):
        assert (base / rel).is_file(), f"{locale}: {rel}"
    versions = json.loads((SITE / "versions.json").read_text("utf-8"))
    for version in versions:
        name = f"docusaurus-plugin-content-docs/version-{version}.json"
        assert (base / name).is_file(), f"{locale}: {name}"


@pytest.mark.parametrize("locale", TRANSLATED)
def test_each_language_translates_the_same_pages(locale):
    def pages(d):
        return sorted(
            p.relative_to(d).as_posix()
            for p in d.rglob("*")
            if p.suffix in (".md", ".mdx")
        )

    reference = pages(SITE / "translations" / "fr" / "docs")
    assert pages(SITE / "translations" / locale / "docs") == reference


def test_every_language_labels_the_same_current_version():
    # ja joined after the v1.5.3 archive run: its label must move with the others
    numbers = set()
    for locale in TRANSLATED:
        path = (
            SITE / "i18n" / locale / "docusaurus-plugin-content-docs" / "current.json"
        )
        label = json.loads(path.read_text("utf-8"))["version.label"]["message"]
        numbers.add(re.match(r"v(\d+\.\d+\.\d+)", label).group(1))
    assert len(numbers) == 1, numbers
