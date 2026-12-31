"""v1.5.5 (architect ruling architect-v155-dependabot.md, section 2 and step 6):
the security page names the new parameter rule in every language, and the
changelog names what the guard refuses and masks.

Proof of each sentence: ``tests/unit/test_v155_botocore_14423_denials.py``
(the parameter rule on the call path and the presign path, the seven denied
operations, the masked name).

The Japanese page is not on ``main`` yet (pull request #84): when it lands,
add ``"ja"`` to LANGS with its sentence.
"""

import pytest

from inventag.security.read_only_guard import DENIED_PARAMETERS
from tests.unit.test_docs_claims_v150_security import ROOT, flat, page

LANGS = (None, "es", "fr", "zh-Hans", "zh-Hant")

SEC_PARAMS = {
    None: "It also blocks allowed operations when a parameter asks for a secret "
    "(API keys with `includeValue`, `ec2:DescribeInstanceAttribute` for "
    "`userData`, `datazone:GetConnection` with `withSecret`, "
    "`endusermessaging:GetAgreementAcceptance` with `includeAgreement`), also "
    "in a presigned URL,",
    "es": "También bloquea operaciones permitidas cuando un parámetro pide un "
    "secreto (claves de API con `includeValue`, `ec2:DescribeInstanceAttribute` "
    "para `userData`, `datazone:GetConnection` con `withSecret`, "
    "`endusermessaging:GetAgreementAcceptance` con `includeAgreement`), también "
    "en una URL prefirmada,",
    "fr": "opérations autorisées quand un paramètre demande un secret (clés d’API "
    "avec `includeValue`, `ec2:DescribeInstanceAttribute` pour `userData`, "
    "`datazone:GetConnection` avec `withSecret`, "
    "`endusermessaging:GetAgreementAcceptance` avec `includeAgreement`), y "
    "compris dans une URL présignée,",
    "zh-Hans": "当参数要求返回机密时（带 `includeValue` 的 API 密钥、针对 `userData` 的 "
    "`ec2:DescribeInstanceAttribute`、带 `withSecret` 的 `datazone:GetConnection`、"
    "带 `includeAgreement` 的 `endusermessaging:GetAgreementAcceptance`），"
    "它也会拦截原本允许的操作，预签名 URL 中也是如此；",
    "zh-Hant": "當引數要求返回機密時（帶 `includeValue` 的 API 金鑰、針對 `userData` 的 "
    "`ec2:DescribeInstanceAttribute`、帶 `withSecret` 的 `datazone:GetConnection`、"
    "帶 `includeAgreement` 的 `endusermessaging:GetAgreementAcceptance`），"
    "它也會攔截原本允許的操作，預簽名 URL 中也是如此；",
}

REFUSED = (
    "endusermessaging:GetAgreement",
    "partnercentral-account:GetBusinessPlanAttachment",
    "invoicing:GetEinvoiceDocument",
    "continuum:ListPentestActorMessages",
    "continuum:BatchGetPentestJobs",
    "continuum:BatchGetPentests",
    "continuum:BatchGetPentestFindings",
)


@pytest.mark.parametrize("lang", LANGS)
def test_security_names_the_get_agreement_acceptance_parameter_rule(lang):
    assert SEC_PARAMS[lang] in flat(page("security/index.md", lang))


def test_the_page_names_every_parameter_rule():
    text = flat(page("security/index.md", None))
    for service, operation in DENIED_PARAMETERS:
        if service == "apigateway":
            continue  # named on the page as "API keys with `includeValue`"
        assert f"`{service}:{operation}`" in text, (service, operation)


def _unreleased():
    # The release workflow renames "## [Unreleased]" to "## [v1.5.5]" after the release.
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    start = text.index("## [v1.5.5]")
    return " ".join(text[start : text.index("\n## [", start + 1)].split())


def test_the_changelog_names_the_refused_operations_and_the_masked_name():
    notes = _unreleased()
    security = notes[notes.index("### Security") : notes.index("### Changed")]
    for name in REFUSED:
        service, operation = name.split(":")
        assert f"`{name}`" in security or (
            f"`{service}:" in security and f"`{operation}`" in security
        ), name
    assert (
        "`endusermessaging:GetAgreementAcceptance` is refused when the parameter "
        "`includeAgreement` is true, also in a presigned URL." in security
    )
    assert "A field named `agreementUrl` is masked in reports, snapshots and logs." in (
        security
    )
    assert "`--validate-operations` prints BLOCKED for them." in security


def test_the_changelog_names_the_locked_versions():
    notes = _unreleased()
    changed = notes[notes.index("### Changed") :]
    lock = (ROOT / "requirements-lock.txt").read_text(encoding="utf-8")
    build = (ROOT / "requirements-lock-build.txt").read_text(encoding="utf-8")
    assert "boto3 and botocore 1.44.23 (was 1.44.19)" in changed
    assert "cryptography 51.0.1 (was 50.0.2)" in changed
    assert "pyinstaller-hooks-contrib 2026.11 (was 2026.10)" in changed
    for pin in ("boto3==1.44.23", "botocore==1.44.23", "cryptography==51.0.1"):
        assert pin in lock, pin
    assert "pyinstaller-hooks-contrib==2026.11" in build


def test_the_changelog_names_the_twenty_operations_missed_earlier():
    from tests.unit.test_v155_botocore_14423_denials import DENIED, DENIED_MISSED

    notes = _unreleased()
    security = notes[notes.index("### Security") : notes.index("### Changed")]
    for service, operation in DENIED_MISSED:
        assert f"`{service}:{operation}`" in security, (service, operation)
    for service, operation in DENIED:
        assert f"{service}:{operation}" in security or (f"`{operation}`" in security), (
            service,
            operation,
        )
    assert "for example `snowball:DescribeJob`" in security
