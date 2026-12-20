"""website/scripts/check-links.mjs --strict-locales (F2): a broken link or anchor
on a current page of a translated language fails the check; archived versions
(/<locale>/docs/vX.Y.Z/) still only count. Runs node on small fixture folders;
no site build."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "website" / "scripts" / "check-links.mjs"
WORKFLOW = ROOT / ".github" / "workflows" / "docs-deploy.yml"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node missing")


def _page(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"<html lang=x><body>{body}</body></html>")


def _site(tmp_path):
    build = tmp_path / "build"
    _page(build / "index.html", '<a href="/inventag-aws/docs/">docs</a>')
    _page(build / "docs" / "index.html", '<h2 id="here">x</h2>')
    for loc in ("ja", "fr"):
        _page(build / loc / "index.html", f'<a href="/inventag-aws/{loc}/docs/">d</a>')
        _page(build / loc / "docs" / "index.html", '<h2 id="here">x</h2>')
    # current locale pages with one broken page link and one broken anchor
    _page(
        build / "ja" / "docs" / "a" / "index.html",
        '<a href="/inventag-aws/ja/docs/missing">m</a>'
        '<a href="/inventag-aws/ja/docs/#nowhere">n</a>'
        '<a href="/inventag-aws/ja/docs/#here">ok</a>',
    )
    _page(
        build / "fr" / "docs" / "a" / "index.html",
        '<a href="/inventag-aws/fr/docs/missing">m</a>',
    )
    # an archived locale page: never an error
    _page(
        build / "ja" / "docs" / "v1.0.0" / "index.html",
        '<a href="/inventag-aws/ja/docs/v1.0.0/gone">g</a>',
    )
    # the real archive folders have no "v": /<locale>/docs/1.0.0/
    _page(
        build / "ja" / "docs" / "1.0.0" / "index.html",
        '<a href="/inventag-aws/ja/docs/1.0.0/gone">g</a>',
    )
    return build


def _check(build, options):
    code = (
        f"import {{checkLinks}} from {json.dumps(SCRIPT.as_uri())};"
        f"const r = checkLinks({json.dumps(str(build))}, {json.dumps(options)});"
        "console.log(JSON.stringify({errors: r.errors, archived: r.archived}));"
    )
    done = subprocess.run(
        ["node", "--input-type=module", "-e", code], capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def _broken(errors, prefix):
    return [e for e in errors if e.startswith(prefix) and "->" in e]


def test_without_the_option_locale_pages_only_count(tmp_path):
    result = _check(_site(tmp_path), {})
    assert _broken(result["errors"], "/inventag-aws/ja/") == []
    assert any("/ja/docs/missing" in a for a in result["archived"])


def test_strict_locales_fails_a_broken_page_and_anchor_on_a_current_page(tmp_path):
    result = _check(_site(tmp_path), {"strictLocales": True})
    ja = _broken(result["errors"], "/inventag-aws/ja/docs/a/")
    assert any("missing page/file" in e for e in ja)
    assert any("missing anchor #nowhere" in e for e in ja)
    assert not any("#here" in e for e in ja)
    assert _broken(result["errors"], "/inventag-aws/fr/docs/a/")


def test_archived_locale_versions_stay_out_of_the_errors(tmp_path):
    result = _check(_site(tmp_path), {"strictLocales": True})
    assert not [e for e in result["errors"] if "/docs/v1.0.0" in e]
    assert any("/ja/docs/v1.0.0/gone" in a for a in result["archived"])


def test_archive_folders_without_a_v_stay_out_of_the_errors(tmp_path):
    result = _check(_site(tmp_path), {"strictLocales": True})
    assert not [e for e in result["errors"] if "/docs/1.0.0" in e]
    assert any("/ja/docs/1.0.0/gone" in a for a in result["archived"])


def test_strict_locales_can_name_the_languages(tmp_path):
    result = _check(_site(tmp_path), {"strictLocales": ["ja"]})
    assert _broken(result["errors"], "/inventag-aws/ja/docs/a/")
    assert _broken(result["errors"], "/inventag-aws/fr/docs/a/") == []


@pytest.mark.parametrize("flag", ["--strict-locales", "--strict-locales=ja"])
def test_the_command_line_takes_the_option_before_or_after_the_folder(tmp_path, flag):
    build = _site(tmp_path)
    for argv in ([str(build), flag], [flag, str(build)]):
        done = subprocess.run(
            ["node", str(SCRIPT), *argv], capture_output=True, text=True
        )
        assert done.returncode == 1
        assert (
            "/inventag-aws/ja/docs/a/ -> /inventag-aws/ja/docs/missing" in done.stdout
        )


def _steps():
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    for job in workflow["jobs"].values():
        names = [s.get("name") for s in job.get("steps", [])]
        if "Build documentation site" in names:
            return job["steps"], names
    raise AssertionError("no build job")


def test_the_deploy_workflow_checks_locale_links_after_the_build():
    steps, names = _steps()
    name = "Check links in every language (current pages)"
    assert names.index(name) > names.index("Build documentation site")
    run = steps[names.index(name)]["run"]
    assert "npm run check:links -- --strict-locales" in run
    a11y = steps[names.index("Check accessibility (axe-core, 4 widths, 2 themes)")]
    assert "--strict-locales" in a11y["run"]


def test_the_build_step_records_cpu_memory_and_peak_use():
    steps, names = _steps()
    run = steps[names.index("Build documentation site")]["run"]
    assert "nproc" in run and "free -m" in run
    assert "/usr/bin/time -v" in run


def test_no_current_page_puts_the_base_path_in_a_pathname_link():
    # Docusaurus adds the base of each language build (/inventag-aws/<locale>/) to a
    # pathname:// link that does not start with it, so /inventag-aws/ in the link
    # gave /inventag-aws/<locale>/inventag-aws/downloads/... on every language page.
    pages = list((ROOT / "docs").rglob("*.md*"))
    pages += list((ROOT / "website" / "translations").rglob("*.md*"))
    for page in pages:
        assert "pathname:///inventag-aws/" not in page.read_text("utf-8"), page
    generator = ROOT / "scripts" / "docs" / "generate_example_outputs.py"
    assert "(pathname:///downloads/{path.name})" in generator.read_text("utf-8")


def test_the_404_page_links_start_at_the_site_root_in_a_language_build():
    source = (ROOT / "website/src/theme/NotFound/Content/index.tsx").read_text("utf-8")
    assert "defaultLocale" in source
    assert "buildBase.slice(0, -suffix.length)" in source
