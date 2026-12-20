"""v1.5.5: operations in botocore 1.44.23 and 1.45.5 that are not plain reads.

Architect ruling ``architect-v155-dependabot.md``, section 2. The reasons are
read from the botocore models, not from real AWS responses.

botocore 1.44.23 (the lock file of v1.5.5):

* answer with a presigned URL: ``endusermessaging:GetAgreement``
  (``agreementUrl``, expires after 1 hour, in every answer) and
  ``partnercentral-account:GetBusinessPlanAttachment`` (download URL, expires
  after 15 minutes; ``DownloadUrl`` is already masked by name, so the sweep of
  ``test_v150_p9_carryover.py`` is silent about it);
* returns a document body: ``invoicing:GetEinvoiceDocument`` (``Document``,
  the e-invoice as an XML string);
* ``endusermessaging:GetAgreementAcceptance`` answers with the agreement and
  its presigned URL only when ``includeAgreement`` is true: refused with that
  parameter (DENIED_PARAMETERS), also in a presigned URL, allowed without it;
* the field name ``agreementUrl`` is masked (SECRET_VALUE_KEYS). No other
  service uses that name in 1.44.23, so masking it hides no harmless field.

botocore 1.45.5 (the newest SDK on 20 Dec 2026, run by the early-warning job):

* ``continuum:ListPentestActorMessages`` (message bodies with one-time codes
  or verification links), ``BatchGetPentestJobs`` and ``BatchGetPentests``
  (``authentication.value``, custom header values), and
  ``BatchGetPentestFindings`` (attack and remediation code, a script URL).

``endusermessaging:ListAgreements`` and ``ListAgreementAcceptances`` stay
allowed: AWS documents their answers as not holding the URL. REVIEWED in
``test_v150_p9_carryover.py`` is not changed.

Section 7 of the ruling (security review F1 and F2) adds twenty operations
that earlier releases missed (DENIED_MISSED): message bodies with one-time
codes, a device unlock code, a data key, attack and remediation code, artifact
and stored email bodies, and operations whose every answer is a presigned or
preview URL. They are in botocore 1.44.19 already.

InvenTag calls none of the refused operations.
"""

import json

import boto3
import botocore.session
import pytest

from inventag.cli import safety
from inventag.security.read_only_guard import (
    DENIED_PARAMETERS,
    ReadOnlyGuard,
    ReadOnlyViolationError,
    check_client_call,
)
from inventag.security.redaction import redact
from inventag.security.secret_values import MASK, is_secret_key, mask_resource

DENIED_14423 = [
    ("endusermessaging", "GetAgreement"),
    ("partnercentral-account", "GetBusinessPlanAttachment"),
    ("invoicing", "GetEinvoiceDocument"),
]
DENIED_14505 = [
    ("continuum", "ListPentestActorMessages"),
    ("continuum", "BatchGetPentestJobs"),
    ("continuum", "BatchGetPentests"),
    ("continuum", "BatchGetPentestFindings"),
]
# Architect ruling section 7 (security review F1 and F2): missed earlier. All
# are in botocore 1.44.19 already, so v1.5.4 and earlier allowed them.
DENIED_MISSED = [
    # One-time codes, a device unlock code, a data key.
    ("securityagent", "ListActorMessages"),
    ("snowball", "GetJobUnlockCode"),
    ("customer-profiles", "GetUploadJobPath"),
    # Attack and remediation code, artifact and message bodies.
    ("securityagent", "BatchGetFindings"),
    ("continuum", "GetCodeIssueArtifact"),
    ("mailmanager", "GetArchiveMessageContent"),
    # Every answer is a presigned or preview URL.
    ("mailmanager", "GetArchiveMessage"),
    ("invoicing", "GetInvoicePDF"),
    ("amplify", "GetArtifactUrl"),
    ("lex-models", "GetExport"),
    ("lexv2-models", "GetTestExecutionArtifactsUrl"),
    ("qconnect", "GetContent"),
    ("wisdom", "GetContent"),
    ("imagebuilder", "GetMarketplaceResource"),
    ("elbv2", "GetTrustStoreCaCertificatesBundle"),
    ("elbv2", "GetTrustStoreRevocationContent"),
    ("snowball", "GetJobManifest"),
    ("snowball", "GetSoftwareUpdates"),
    ("socialmessaging", "ListWhatsAppFlowAssets"),
    ("socialmessaging", "GetWhatsAppFlowPreview"),
]
DENIED = DENIED_14423 + DENIED_14505 + DENIED_MISSED

# Inventory reads of the same services: still allowed.
NEIGHBOURS = [
    ("endusermessaging", "ListAgreements"),
    ("endusermessaging", "ListAgreementAcceptances"),
    ("endusermessaging", "GetAgreementAcceptance"),
    ("partnercentral-account", "ListBusinessPlanAttachments"),
    ("partnercentral-account", "GetBusinessPlan"),
    ("invoicing", "ListInvoiceSummaries"),
    ("invoicing", "ListInvoiceUnits"),
    ("continuum", "ListPentests"),
    ("continuum", "ListPentestJobs"),
    ("continuum", "ListPentestFindings"),
    # Neighbours of the section 7 denials.
    ("securityagent", "ListFindings"),
    ("securityagent", "ListPentests"),
    ("securityagent", "BatchGetPentestJobs"),
    ("securityagent", "BatchGetPentests"),
    ("continuum", "GetCodeFinding"),
    ("continuum", "GetCodeIssue"),
    ("mailmanager", "GetArchiveExport"),
    ("mailmanager", "GetArchiveSearchResults"),
    ("qconnect", "GetContentSummary"),
    ("wisdom", "GetContentSummary"),
    ("snowball", "DescribeJob"),
    ("snowball", "ListJobs"),
    ("elbv2", "DescribeTrustStores"),
    ("amplify", "GetApp"),
    ("lexv2-models", "DescribeBot"),
    ("imagebuilder", "GetImage"),
    ("customer-profiles", "GetUploadJob"),
    ("socialmessaging", "GetWhatsAppFlow"),
]

ACCEPTANCE = {"acceptanceId": "acc-123"}


def _operations(service):
    session = botocore.session.get_session()
    if service not in session.get_available_services():
        return frozenset()
    return frozenset(session.get_service_model(service).operation_names)


def _older_than_the_lock():
    version = tuple(int(p) for p in botocore.__version__.split(".")[:3])
    return version < (1, 44, 19)


def _skip_if_absent(service, operation):
    if not _operations(service):
        pytest.skip("the installed botocore lacks the service (the floor, 1.35.0)")
    if operation not in _operations(service):
        if service == "continuum":
            pytest.skip("the continuum pentest operations are new in botocore 1.45.5")
        if _older_than_the_lock():
            pytest.skip("the installed botocore is older than 1.44.19 (the floor job)")
        pytest.fail(f"{service}:{operation} is not in botocore {botocore.__version__}")


needs_endusermessaging = pytest.mark.skipif(
    "GetAgreementAcceptance" not in _operations("endusermessaging"),
    reason="the installed botocore has no endusermessaging agreements "
    "(the floor, 1.35.0, has no endusermessaging)",
)


class Sent(Exception):
    """The request got past the guard and was about to leave the process."""


def _refuse_send(request, **_):
    raise Sent(request.url)


def _client(service):
    client = boto3.Session(
        aws_access_key_id="testing",
        aws_secret_access_key="testing",
        region_name="us-east-1",
    ).client(service)
    ReadOnlyGuard().attach_client(client)
    # before-send fires after before-call (the guard), before any request
    # leaves the process.
    client.meta.events.register("before-send", _refuse_send)
    return client


# ------------------------------------------------------------ by name
@pytest.mark.parametrize("service,operation", DENIED)
def test_the_operation_is_denied_by_name(service, operation):
    allowed, reason = ReadOnlyGuard().evaluate(service, operation)
    assert not allowed and "secrets" in reason


@pytest.mark.parametrize("service,operation", DENIED + NEIGHBOURS)
def test_the_named_operation_exists_in_the_installed_botocore(service, operation):
    """A misspelt name would deny nothing. continuum skips before 1.45.5."""
    _skip_if_absent(service, operation)


@pytest.mark.parametrize("service,operation", NEIGHBOURS)
def test_the_inventory_reads_of_the_same_services_stay_allowed(service, operation):
    assert ReadOnlyGuard().evaluate(service, operation)[0]


def test_get_agreement_acceptance_without_the_parameter_is_allowed():
    guard = ReadOnlyGuard()
    service, operation = "endusermessaging", "GetAgreementAcceptance"
    assert guard.evaluate(service, operation)[0]
    assert guard.evaluate(service, operation, params={"includeAgreement": "false"})[0]
    allowed, reason = guard.evaluate(
        service, operation, params={"includeAgreement": "true"}
    )
    assert not allowed and "includeAgreement" in reason


def test_the_parameter_rule_is_in_the_table():
    assert DENIED_PARAMETERS[("endusermessaging", "GetAgreementAcceptance")] == {
        "includeAgreement": frozenset({"true"})
    }


def test_the_guard_docstring_names_the_parameter_rule():
    from inventag.security import read_only_guard

    doc = " ".join(read_only_guard.__doc__.split())
    rule4 = doc[doc.index("4. ") : doc.index("5. ")]
    assert "``endusermessaging:GetAgreementAcceptance``" in rule4
    assert "``includeAgreement``" in rule4


def test_v155_denies_twenty_seven_operations():
    assert len(DENIED) == len(set(DENIED)) == 27


def test_validate_operations_prints_blocked_for_the_twenty_seven():
    names = [f"{s}:{o}" for s, o in DENIED]
    ok, lines = safety.validate_operations(names)
    assert ok is False
    assert len(lines) == len(names)
    for name, line in zip(names, lines):
        assert line.startswith(f"BLOCKED  {name} "), line


def test_validate_operations_prints_allowed_for_the_neighbours():
    names = [f"{s}:{o}" for s, o in NEIGHBOURS]
    ok, lines = safety.validate_operations(names)
    assert ok is True, lines
    for name, line in zip(names, lines):
        assert line.startswith(f"ALLOWED  {name} "), line
    acceptance = lines[names.index("endusermessaging:GetAgreementAcceptance")]
    assert acceptance.endswith("; blocked when includeAgreement=true"), acceptance


# ------------------------------------------------- real botocore client
@needs_endusermessaging
def test_get_agreement_is_never_sent():
    client = _client("endusermessaging")
    with pytest.raises(ReadOnlyViolationError) as raised:
        client.get_agreement(agreementName="a")
    assert raised.value.operation == "GetAgreement"
    assert check_client_call(client, "get_agreement")[0] is False


@needs_endusermessaging
def test_get_agreement_acceptance_with_include_agreement_is_never_sent():
    client = _client("endusermessaging")
    with pytest.raises(ReadOnlyViolationError) as raised:
        client.get_agreement_acceptance(includeAgreement=True, **ACCEPTANCE)
    assert raised.value.operation == "GetAgreementAcceptance"
    assert "includeAgreement" in raised.value.reason


@needs_endusermessaging
@pytest.mark.parametrize("extra", [{}, {"includeAgreement": False}])
def test_get_agreement_acceptance_without_include_agreement_is_sent(extra):
    client = _client("endusermessaging")
    with pytest.raises(Sent) as sent:
        client.get_agreement_acceptance(**ACCEPTANCE, **extra)
    assert "acc-123" in str(sent.value)
    # The name check (no parameters known) still allows the read
    assert check_client_call(client, "get_agreement_acceptance")[0] is True


@needs_endusermessaging
def test_presigned_get_agreement_acceptance_with_include_agreement_is_refused():
    client = _client("endusermessaging")
    with pytest.raises(ReadOnlyViolationError):
        client.generate_presigned_url(
            "get_agreement_acceptance",
            Params={**ACCEPTANCE, "includeAgreement": True},
        )
    url = client.generate_presigned_url(
        "get_agreement_acceptance", Params=dict(ACCEPTANCE)
    )
    assert url.startswith("https://")


@needs_endusermessaging
def test_presigned_get_agreement_is_refused():
    client = _client("endusermessaging")
    with pytest.raises(ReadOnlyViolationError):
        client.generate_presigned_url("get_agreement", Params={"agreementName": "a"})


@needs_endusermessaging
def test_list_agreements_is_sent():
    client = _client("endusermessaging")
    with pytest.raises(Sent):
        client.list_agreements()


# ------------------------------------------------------------ masking
@pytest.mark.parametrize("name", ["agreementUrl", "agreement_url", "AgreementUrl"])
def test_agreement_url_is_a_secret_key(name):
    assert is_secret_key(name)


def test_mask_resource_masks_a_planted_agreement_url():
    planted = "https://x.example/agreement.pdf?X-Amz-Signature=planted155"
    resource = {
        "agreement": {"agreementName": "keep-me", "agreementUrl": planted},
    }
    masked, count = mask_resource(resource)
    assert masked["agreement"]["agreementUrl"] == MASK and count == 1
    assert masked["agreement"]["agreementName"] == "keep-me"


def test_redact_masks_an_agreement_url_in_json_log_text():
    # No signature query in the planted value: the field name alone must mask it.
    planted = "https://x.example/agreement.pdf?planted155"
    text = json.dumps({"agreement": {"agreementName": "n", "agreementUrl": planted}})
    out = redact(text)
    assert "planted155" not in out
    assert json.loads(out)["agreement"]["agreementName"] == "n"


def test_the_sweep_needs_no_reviewed_entry_for_agreement_url():
    from tests.unit import test_v150_p9_carryover as carryover

    assert not [k for k in carryover.REVIEWED if k.startswith("endusermessaging:")]
    assert not [
        m
        for m in carryover.sensitive_token_and_url_members()
        if m.startswith("endusermessaging:") and m.endswith(":agreementUrl")
    ]
