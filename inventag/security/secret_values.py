"""Hide secret values in data copied from AWS responses. The one deny-list.

Some read-only AWS calls return secret values next to the settings InvenTag
lists: a Lambda function's environment variable values, an EC2 instance's
user data, a CloudFormation parameter value, a Glue connection password. The
read-only guard can block a call, but not a field inside an allowed response.

This module is the only place that decides which fields are secret. It is
applied in two places, with the same function:

1. at the source, in discovery, before a resource is stored
   (``inventag/discovery``), and
2. as a second line before anything is written: core scrubs every discovered
   resource before reports, snapshots, checkpoints and logs see it; the report
   writers, the state snapshot and the resume checkpoints call it again.

Values are replaced by :data:`MASK`; key names are kept, so a report still
shows that a function has a variable ``DB_PASSWORD``, but not what it holds.
Empty values, ``None`` and booleans are left as they are (``AuthTokenEnabled:
true`` is a setting, not a secret). Tags are never changed: users choose
their keys and tag policies read them.

JSON kept as text (a policy, an input document) is read and the same rules
are applied inside it; the text is rewritten only if something was hidden.

Keys the list does not know are kept as they are (pass-unknown). Hiding every
unknown field would hide the inventory itself (IDs, ARNs, settings), so the
list names the fields AWS uses for secret values instead; a nesting deeper
than any AWS response is hidden whole (fail closed).

The rules go by field name, not by value. InvenTag cannot recognise a secret
by looking at it, so a secret kept in a field that is not on this list (a
description, a tag, a free-text field) is not found.

Field names are compared in lower case with everything except letters and
digits removed (``DB_Password``, ``db-password`` and ``dbpassword`` are the
same name).

========================================  ==========================================
Field                                     Where it comes from
========================================  ==========================================
``Environment.Variables.*`` and any       Lambda, App Runner
``Variables`` / ``EnvironmentVariables``
/ ``RuntimeEnvironmentVariables`` map
``environment[].value``                   ECS container definitions
``environmentVariables[].value``          CodeBuild projects (only PLAINTEXT or no
                                          type; PARAMETER_STORE and SECRETS_MANAGER
                                          entries hold a reference, kept)
``UserData`` (and ``UserData.Value``)     EC2 instances and launch templates
``ParameterValue``, ``ResolvedValue``     CloudFormation stack parameters
``OutputValue``                           CloudFormation stack outputs (a NoEcho
                                          parameter or an access key can be
                                          passed out through an output)
``Arguments.*``                           Glue trigger actions and job runs
``TemplateBody``                          CloudFormation stack sets (template text)
``Token``, ``HECToken``, ``JoinToken``,   MediaLive, Firehose Splunk, Grafana, Chime,
``PresignedUrl``, ``ActivationCode``,     Mail Manager, WorkSpaces Thin Client, DMS
``CertificateWallet``,                    Oracle wallets, EMR on EKS job arguments
``entryPointArguments``
``DefaultArguments.*``,                   Glue jobs
``NonOverridableArguments.*``
``ConnectionProperties.*``                Glue connections
``PreSharedKey``, ``passphrase``,          VPN tunnels, IVS SRT channels,
``SecretToken``, ``WebIdentityToken``,    CodePipeline webhooks, STS, DataZone,
``jwtToken`` and the task, callback,      GameLift, Chime, EC2 IPAM, Managed
device, gateway, billing, work-unit,      Blockchain, Step Functions, SageMaker,
registration, export, import, purchase    Lake Formation, Marketplace, Payment
and offer tokens (v1.3.1)                 Cryptography, EC2, Bedrock
``definition`` (text)                     Step Functions state machines
``Code.Location``                         Lambda GetFunction (presigned code URL)
``value`` of an API key (``id`` +         API Gateway GetApiKeys
``enabled`` + ``value``)
``agreementUrl`` (v1.5.5)                 End User Messaging agreements (presigned
                                          URL of the agreement document)
names ending in password, passwd,         RDS/Redshift/DocumentDB master passwords,
secret string/binary, secret access key,  Cognito client secrets, FSx, MSK, Storage
client/shared secret, private key,        Gateway CHAP secrets, Amplify basic auth,
api key, auth/session/security/bearer     ElastiCache auth tokens, credentials
token, connection string, credential(s); blocks, database connection strings,
signed, download or upload URL;           signed links in many services
and the fixed names in
:data:`SECRET_VALUE_KEYS`
========================================  ==========================================
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, Iterable, List, Tuple

#: The text that replaces a secret value (the same text the log redaction uses).
MASK = "***REDACTED***"

# Exact (normalised) names whose value is secret wherever they appear.
SECRET_VALUE_KEYS = frozenset(
    {
        "userdata",
        "passworddata",
        "masteruserpassword",
        "adminpassword",
        "fsxadminpassword",
        "saslpassword",
        "sslclientkeypassword",
        "accountpassword",
        "secretaccesskey",
        "sessiontoken",
        "clientsecret",
        "sharedsecret",
        "secretstring",
        "secretbinary",
        "secrettoauthenticateinitiator",
        "secrettoauthenticatetarget",
        "basicauthcredentials",
        "authtoken",
        "privatekey",
        "parametervalue",
        "resolvedvalue",
        "outputvalue",
        "templatebody",
        # Found by sweeping the operations dynamic discovery may call
        "token",
        "hectoken",
        "grafanatoken",
        "jointoken",
        "presignedurl",
        "activationcode",
        "certificatewallet",
        "entrypointarguments",
        # v1.3.1: documented secrets and tokens found by the sweep of every
        # botocore model (T-11). InvenTag does not call the operations that
        # return them; masked as defence in depth. Left out, because the same
        # name is a harmless field elsewhere: secret, authkey, accesskey.
        "presharedkey",
        "passphrase",
        "secrettoken",
        "webidentitytoken",
        "jwttoken",
        "playergatewaytoken",
        "devicetoken",
        "voipdevicetoken",
        "tokenvalue",
        "billingtoken",
        "tasktoken",
        "callbacktoken",
        "workunittoken",
        "registrationtoken",
        "exporttoken",
        "importtoken",
        "purchasetoken",
        "offertoken",
        # v1.5.0 (A-76): botocore 1.44.7. cognito-idp:GetDerivedToken (denied by
        # the guard) and eventbridgev2 event sources (AWS: never returned).
        "issuedtoken",
        "secretvalue",
        # v1.5.0 (P9b): URLs that can carry a signature or a state value. Whole
        # names only; the bare name ``Url`` is not masked (it would hide
        # harmless fields such as queue URLs).
        "importmanifesturl",
        "s3objecturl",
        "authorizationurl",
        "oauthauthorizationurl",
        # v1.5.5: botocore 1.44.23, endusermessaging. A presigned URL for an
        # agreement document (1 hour). No other service uses the name.
        "agreementurl",
    }
)
# Normalised names that END like this are secret too (DbPassword, api_key...).
_SECRET_SUFFIX = re.compile(
    r"(password|passwd|secretstring|secretbinary|secretaccesskey|clientsecret|"
    r"sharedsecret|privatekey|apikey|authtoken|sessiontoken|securitytoken|"
    r"bearertoken|accesstoken|refreshtoken|connectionstring|credentials?|"
    r"presignedurl|signedurl|presignedlogurl|presigneds3url|downloadurl|"
    r"uploadurls?)$"
)
# Mappings of name -> value whose names stay and whose values go.
SECRET_MAPPING_KEYS = frozenset(
    {
        "variables",
        "environmentvariables",
        "runtimeenvironmentvariables",
        "defaultarguments",
        "nonoverridablearguments",
        "connectionproperties",
        "arguments",
    }
)
# Lists of {"name": ..., "value": ...} items.
NAME_VALUE_LIST_KEYS = frozenset({"environment", "environmentvariables"})
# Never looked into.
SKIPPED_KEYS = frozenset({"tags", "tagset", "taglist"})

_NON_ALNUM = re.compile(r"[^a-z0-9]")
_MAX_DEPTH = 200
# JSON kept as text (policies, definitions, inputs) is parsed up to this size.
_MAX_JSON_TEXT = 1_000_000
_REFERENCE_TYPES = frozenset({"PARAMETER_STORE", "SECRETS_MANAGER"})


def _norm(key: Any) -> str:
    return _NON_ALNUM.sub("", str(key).lower())


def _has_value(value: Any) -> bool:
    """True if there is something to hide (empty values and booleans stay)."""
    if value is None or isinstance(value, bool):
        return False
    if isinstance(value, (str, bytes, list, dict, tuple)):
        return bool(value) and value != MASK
    return True


def is_secret_key(key: Any) -> bool:
    """True if a value stored under ``key`` is always treated as secret."""
    norm = _norm(key)
    return norm in SECRET_VALUE_KEYS or bool(_SECRET_SUFFIX.search(norm))


def _mask_mapping(value: Dict[Any, Any]) -> Tuple[Dict[Any, Any], int]:
    count = 0
    out = {}
    for k, v in value.items():
        if _has_value(v):
            out[k] = MASK
            count += 1
        else:
            out[k] = v
    return (out, count) if count else (value, 0)


def _mask_name_value_list(value: List[Any]) -> Tuple[List[Any], int]:
    count = 0
    out: List[Any] = []
    for item in value:
        if isinstance(item, dict):
            kind = str(item.get("type", item.get("Type", "PLAINTEXT"))).upper()
            new = item
            if kind not in _REFERENCE_TYPES:
                for k, v in item.items():
                    if _norm(k) == "value" and _has_value(v):
                        if new is item:
                            new = dict(item)
                        new[k] = MASK
                        count += 1
            if new is item:
                new, sub = _walk(item, 1)
                count += sub
            out.append(new)
        else:
            new, sub = _walk(item, 1)
            count += sub
            out.append(new)
    return (out, count) if count else (value, 0)


def _mask_field(key: Any, value: Any, depth: int) -> Tuple[Any, int]:
    """Value stored under ``key`` after masking, and how many values were hidden."""
    norm = _norm(key)
    if norm in SKIPPED_KEYS:
        return value, 0
    if norm == "userdata" and isinstance(value, dict) and "Value" in value:
        if _has_value(value["Value"]):
            return {**value, "Value": MASK}, 1
        return value, 0
    if norm in SECRET_VALUE_KEYS or _SECRET_SUFFIX.search(norm):
        return (MASK, 1) if _has_value(value) else (value, 0)
    if norm in SECRET_MAPPING_KEYS and isinstance(value, dict):
        return _mask_mapping(value)
    if norm in NAME_VALUE_LIST_KEYS and isinstance(value, list):
        return _mask_name_value_list(value)
    if norm == "definition" and isinstance(value, str) and value:
        return MASK, 1
    if norm == "code" and isinstance(value, dict) and _has_value(value.get("Location")):
        return {**value, "Location": MASK}, 1
    return _walk(value, depth + 1)


def _walk_json_text(value: str, depth: int) -> Tuple[Any, int]:
    """Mask a JSON object or array kept as text (``"{\"Password\": ...}"``)."""
    if len(value) > _MAX_JSON_TEXT or value[:1] not in ("{", "["):
        return value, 0
    try:
        parsed = json.loads(value)
    except ValueError:
        return value, 0
    if not isinstance(parsed, (dict, list)):
        return value, 0
    new, count = _walk(parsed, depth + 1)
    if not count:
        return value, 0
    return json.dumps(new), count


def _walk(value: Any, depth: int) -> Tuple[Any, int]:
    """Return ``(new_value, hidden_count)``; unchanged containers are reused."""
    if depth > _MAX_DEPTH:
        # Deeper than any AWS response: hide the whole subtree (fail closed).
        return (MASK, 1) if _has_value(value) else (value, 0)
    if isinstance(value, dict):
        is_api_key = {"id", "value", "enabled"} <= set(value)
        total = 0
        out = {}
        for k, v in value.items():
            if is_api_key and k == "value" and _has_value(v):
                new, count = MASK, 1
            else:
                new, count = _mask_field(k, v, depth)
            total += count
            out[k] = new
        return (out, total) if total else (value, 0)
    if isinstance(value, (list, tuple)):
        total = 0
        items = []
        for item in value:
            new, count = _walk(item, depth + 1)
            total += count
            items.append(new)
        if not total:
            return value, 0
        return (tuple(items) if isinstance(value, tuple) else items), total
    if isinstance(value, str) and value.lstrip()[:1] in ("{", "["):
        new, count = _walk_json_text(value.strip(), depth)
        return (new, count) if count else (value, 0)
    return value, 0


def mask_resource(resource: Any) -> Tuple[Any, int]:
    """Return a copy of ``resource`` with secret values hidden, and how many.

    The input is never changed. Data with nothing to hide is returned as it
    is (not copied), so calling this twice costs little.
    """
    return _walk(resource, 0)


def mask_secret_values(data: Any) -> Any:
    """``data`` with secret values replaced by :data:`MASK` (input unchanged)."""
    return _walk(data, 0)[0]


def mask_resources(resources: Iterable[Any]) -> List[Any]:
    """Mask every item of a list. See :func:`mask_resource`."""
    return [_walk(r, 0)[0] for r in resources]


def count_masked(resources: Iterable[Any]) -> int:
    """How many values :func:`mask_resources` would hide."""
    return sum(_walk(r, 0)[1] for r in resources)
