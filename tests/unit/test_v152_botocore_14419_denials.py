"""v1.5.2: operations of services new in botocore 1.44.19 that are not plain reads.

botocore 1.44.19 (CI, 6 Dec 2026) brought services that 1.44.6 (the lock file)
does not have. Their ``Get``/``List`` operations pass the guard's read prefix.
Those below fall in the three classes of the guard's docstring and are denied
by name (reasons read from the botocore 1.44.19 model, not from real AWS
responses):

* issue a token, credentials or a key value:
  ``backup-external:GetActivationCredentials`` (``ActivationToken``, marked
  sensitive), ``credentialbroker:GetApiKey`` and ``GetOAuthToken``,
  ``amplifygen3:GetApiKey`` ("the key value is a credential");
* answer with a presigned or signed URL: ``backup-external:GetAgentDownload``
  (presigned certificate bundle URL), ``amplifygen3:GetDomainConnectUrl``
  (``SignedRedirectUrl``, not masked by name), ``amplifygen3:GetSourceUpload``
  (presigned upload URL);
* return file or document bodies, conversation content, or a definition with
  an inline secret: ``amplifygen3:GetFile`` (as ``codecommit:GetFile``),
  ``appconfigcloudextension:GetConfiguration``,
  ``assurance:GetAssessmentReportContent``, ``GetEvidenceContent``,
  ``GetChatMessages``, ``cloudextensions:GetProfile`` and ``GetProfileEntry``
  (``secretKey.literal``, marked sensitive, not masked by name),
  ``elb-proxy:GetProxyConfigurationContents``, ``opensearchmemory:GetEvent``
  and ``BatchGetEvent`` (as ``SearchEvents``, denied in v1.5.0).

InvenTag calls none of them: the dynamic discovery picks List/Describe
operations, and the intelligent engine (library only) calls without
parameters, which botocore rejects for each of these before a request.
"""

import boto3
import botocore.session
import pytest
from moto import mock_aws

from inventag.security.read_only_guard import (
    ReadOnlyGuard,
    ReadOnlyViolationError,
    install_global_guard,
    uninstall_global_guard,
)

DENIED = [
    ("backup-external", "GetActivationCredentials"),
    ("credentialbroker", "GetApiKey"),
    ("credentialbroker", "GetOAuthToken"),
    ("amplifygen3", "GetApiKey"),
    ("backup-external", "GetAgentDownload"),
    ("amplifygen3", "GetDomainConnectUrl"),
    ("amplifygen3", "GetSourceUpload"),
    ("amplifygen3", "GetFile"),
    ("appconfigcloudextension", "GetConfiguration"),
    ("assurance", "GetAssessmentReportContent"),
    ("assurance", "GetEvidenceContent"),
    ("assurance", "GetChatMessages"),
    ("cloudextensions", "GetProfile"),
    ("cloudextensions", "GetProfileEntry"),
    ("elb-proxy", "GetProxyConfigurationContents"),
    ("opensearchmemory", "GetEvent"),
    ("opensearchmemory", "BatchGetEvent"),
]

# Inventory reads of the same services: still allowed.
NEIGHBOURS = [
    ("backup-external", "ListAppliances"),
    ("backup-external", "GetAppliance"),
    ("amplifygen3", "ListApps"),
    ("amplifygen3", "GetApp"),
    ("amplifygen3", "ListApiKeys"),
    ("amplifygen3", "GetIdentityProviderConfig"),
    ("credentialbroker-control", "ListCredentialProviderPools"),
    ("cloudextensions", "ListProfiles"),
    ("elb-proxy", "ListProxies"),
    ("assurance", "ListEnvironments"),
    ("opensearchmemory", "ListSpaces"),
    ("opensearchmemory", "GetSpace"),
]


@pytest.mark.parametrize("service,operation", DENIED)
def test_the_operation_is_denied_by_name(service, operation):
    allowed, reason = ReadOnlyGuard().evaluate(service, operation)
    assert not allowed and "secrets" in reason


@pytest.mark.parametrize("service,operation", NEIGHBOURS)
def test_the_inventory_reads_of_the_same_services_stay_allowed(service, operation):
    assert ReadOnlyGuard().evaluate(service, operation)[0]


def test_a_client_call_is_refused_before_a_request_is_sent(monkeypatch):
    """End to end with the installed botocore, when it has the service."""
    if "backup-external" not in botocore.session.get_session().get_available_services():
        pytest.skip("backup-external is not in this botocore (added in 1.44.19)")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKIAIOSFODNN7EXAMPLE")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "fake-secret-for-moto-only")
    uninstall_global_guard()
    install_global_guard(ReadOnlyGuard())
    try:
        with mock_aws():
            client = boto3.client("backup-external", region_name="us-east-1")
            with pytest.raises(ReadOnlyViolationError):
                client.get_activation_credentials(
                    ApplianceArn="arn:aws:backup:us-east-1:123456789012:appliance/a"
                )
    finally:
        uninstall_global_guard()
