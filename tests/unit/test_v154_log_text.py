"""Log text of v1.5.4 (patch rule of the architect wording ruling, section 1).

A-88 (F6): the dynamic-discovery lines do not name a service from billing.
A-85: "No output formats specified. Defaulting to Excel format." is at info
level (``--verbose``), not a warning.

No AWS call: the discovery steps are stubbed, billing data is set by hand.
Each test that asserts a line is absent also asserts a line that must be
present in the same capture.
"""

import importlib
import logging
import re
import sys
from types import SimpleNamespace
from unittest import mock

import pytest

from inventag.discovery.comprehensive_discovery import ComprehensiveAWSDiscovery
from inventag.discovery.inventory import ProgressSpinner
from tests.unit.test_console_wording import _capture, _inventory, _msgs

# The billed services with spend and no discovered resources in _inventory()
BILLED_NAMES = ("glue", "cloudfrontflat")

FOUND_LINE = "📊 Dynamic discovery found resources for some billed services."
FAILED_LINE = (
    "Fallback discovery failed for a billed service: RuntimeError. "
    "Run with --debug for the detail."
)
FALLBACK_SPINNER = "🔄 Fallback discovery"


def _dynamic_run(parallel, by_name=None, level=logging.INFO):
    """discover_resources() with billed-only services that have spend, so the
    dynamic-discovery step runs. ``parallel`` stubs the optimized discovery."""
    inv, _billing, rows = _inventory()

    def billing():
        inv.billing_validated_services = {"EC2", "GLUE", "CLOUDFRONT", "CLOUDFRONTFLAT"}
        inv.billing_spend_by_service = {k: 1.0 for k in inv.billing_validated_services}

    spinner_texts = []
    real_init = ProgressSpinner.__init__
    real_update = ProgressSpinner.update_message

    def recording_init(self, message="Processing"):
        spinner_texts.append(message)
        real_init(self, message)

    def recording_update(self, message):
        spinner_texts.append(message)
        real_update(self, message)

    with (
        mock.patch.object(inv, "_discover_services_via_billing", billing),
        mock.patch.object(
            ComprehensiveAWSDiscovery, "discover_all_resources", return_value=rows
        ),
        mock.patch(
            "inventag.discovery.optimized_dynamic_discovery."
            "OptimizedDynamicDiscovery.discover_services_parallel",
            **parallel,
        ),
        mock.patch.object(inv, "_discover_service_by_name", **(by_name or {})),
        mock.patch.object(ProgressSpinner, "__init__", recording_init),
        mock.patch.object(ProgressSpinner, "update_message", recording_update),
        _capture(level) as records,
    ):
        inv.discover_resources()
    return records, spinner_texts


def _names_in(text):
    low = text.lower()
    return [n for n in BILLED_NAMES if n in low]


def test_found_line_names_no_billed_service():
    results = {
        "resources": [],
        "results": [
            SimpleNamespace(service_name="GLUE", success=True, resources_found=1),
            SimpleNamespace(
                service_name="CLOUDFRONTFLAT", success=True, resources_found=2
            ),
        ],
        "performance": {
            "total_resources_found": 3,
            "total_execution_time": 0.0,
            "resources_per_second": 0.0,
        },
    }
    records, spinners = _dynamic_run({"return_value": results})
    msgs = _msgs(records)
    assert FOUND_LINE in msgs, "positive control: the line is still printed"
    hits = [r for r in records if r.getMessage() == FOUND_LINE]
    assert len(hits) == 1 and hits[0].levelno == logging.INFO
    assert not [m for m in msgs if m.startswith("📊 Resources found in")]
    for text in msgs + spinners:
        assert not _names_in(text), text


def test_fallback_failure_stays_a_warning_without_the_service_name():
    records, spinners = _dynamic_run(
        {"side_effect": RuntimeError("optimizer down")},
        {"side_effect": RuntimeError("no client")},
    )
    warnings = _msgs(records, logging.WARNING)
    # one warning for each billed service that failed (two here), fixed text
    assert warnings.count(FAILED_LINE) == 2, warnings
    for text in _msgs(records) + spinners:
        assert not _names_in(text), text
    assert spinners.count(FALLBACK_SPINNER) == 2, spinners
    # the fallback text holds no counter (the region count line is not
    # about billing)
    for text in spinners:
        if "Fallback" in text:
            assert not re.search(r"\d", text), text


def test_fallback_failure_names_the_service_only_at_debug_level():
    records, _ = _dynamic_run(
        {"side_effect": RuntimeError("optimizer down")},
        {"side_effect": RuntimeError("no client")},
        level=logging.DEBUG,
    )
    debug = [
        r.getMessage()
        for r in records
        if r.levelno == logging.DEBUG
        and r.getMessage().startswith("Fallback discovery failed for ")
    ]
    assert sorted(m.split(":")[0] for m in debug) == [
        "Fallback discovery failed for CLOUDFRONTFLAT",
        "Fallback discovery failed for GLUE",
    ]
    assert FAILED_LINE in _msgs(records, logging.WARNING)


# --------------------------------------------------------------- A-85


cli_main = importlib.import_module("inventag.cli.main")


class _FakeGenerator:
    formats = None

    def __init__(self, config):
        pass

    def generate_comprehensive_bom(self, output_formats=None, **kwargs):
        _FakeGenerator.formats = output_formats
        return {
            "success": True,
            "bom_generation": {"generated_files": []},
            "failed_accounts": [],
            "processing_statistics": {},
        }


@pytest.fixture
def cli_env(monkeypatch, tmp_path):
    from moto import mock_aws

    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKIAIOSFODNN7EXAMPLE")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "fake-secret-for-tests-only")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")
    monkeypatch.chdir(tmp_path)
    with mock_aws():
        yield
    from inventag.security import redaction
    from inventag.security.read_only_guard import uninstall_global_guard

    uninstall_global_guard()
    redaction.uninstall_log_record_redaction()
    for name in ("inventag", "botocore", "boto3", "urllib3", "s3transfer"):
        lg = logging.getLogger(name)
        lg.handlers.clear()
        lg.propagate = True


def _cli(monkeypatch, capsys, *args):
    monkeypatch.setattr(cli_main, "CloudBOMGenerator", _FakeGenerator)
    monkeypatch.setattr(cli_main, "validate_aws_credentials_early", lambda t: True)
    monkeypatch.setattr(sys, "argv", ["inventag", *args])
    code = 0
    try:
        cli_main.main()
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    out = capsys.readouterr()
    return code, (out.out + out.err).splitlines()


DEFAULT_LINE = "No output formats specified. Defaulting to Excel format."


def test_excel_default_line_is_not_a_warning(cli_env, monkeypatch, capsys):
    code, lines = _cli(monkeypatch, capsys, "--no-billing-validation")
    assert code == 0 and _FakeGenerator.formats == ["excel"]
    # the formats above prove that the default branch ran; the same run with
    # --verbose (next test) prints the line, so its absence here is the level
    assert not [x for x in lines if DEFAULT_LINE in x]
    assert not [x for x in lines if " - WARNING - " in x], lines


def test_excel_default_line_is_info_with_verbose(cli_env, monkeypatch, capsys):
    code, lines = _cli(monkeypatch, capsys, "--no-billing-validation", "--verbose")
    assert code == 0 and _FakeGenerator.formats == ["excel"]
    hits = [x for x in lines if DEFAULT_LINE in x]
    assert len(hits) == 1 and " - INFO - " in hits[0], hits
