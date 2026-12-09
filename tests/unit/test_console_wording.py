"""Console wording of a real run (v1.5.3): the lines say what they count.

No AWS call: discovery steps are stubbed, billing data is set by hand. The
texts are the exact strings of the architect ruling of 9 Dec 2026.
"""

import contextlib
import io
import logging
import re
import time
from types import SimpleNamespace
from unittest import mock

import pytest

from inventag.cli.config_validator import ConfigValidator
from inventag.discovery.comprehensive_discovery import ComprehensiveAWSDiscovery
from inventag.discovery.inventory import AWSResourceInventory, ProgressSpinner

BILLED_ONLY = "Some services with billing usage have no discovered resources."
INV_BILLED_OLD = "Some services have billing usage but no discovered resources"
INV_BILLED_NEW = "Some services have billing usage but no discovered resources."


def _row(service, rid):
    return {
        "service": service,
        "resource_type": "Thing",
        "resource_id": rid,
        "type": "Thing",
        "id": rid,
        "arn": f"arn:aws:{service.lower()}:us-east-1:111122223333:thing/{rid}",
        "region": "us-east-1",
        "account_id": "111122223333",
        "tags": {},
        "raw_data": {},
        "discovered_via": "ServiceAPI",
        "source": "service-api",
    }


def _args(**kw):
    base = dict(
        accounts_file=None,
        accounts_prompt=False,
        cross_account_role=None,
        s3_bucket=None,
        s3_key_prefix=None,
        max_concurrent_accounts=None,
        account_processing_timeout=None,
    )
    base.update(kw)
    return SimpleNamespace(**base)


def test_no_account_flag_adds_no_account_warning():
    result = ConfigValidator().validate_cli_arguments(_args())
    assert not [w for w in result.warnings if "account specification" in w]


@pytest.fixture
def cli_cleanup():
    """main() installs the read-only guard and log redaction: remove both."""
    yield
    from inventag.security import redaction
    from inventag.security.read_only_guard import uninstall_global_guard

    uninstall_global_guard()
    redaction.uninstall_log_record_redaction()
    for name in ("inventag", "botocore", "boto3", "urllib3", "s3transfer"):
        lg = logging.getLogger(name)
        lg.handlers.clear()
        lg.propagate = True


def test_validate_config_only_path_prints_no_account_line(
    monkeypatch, capsys, cli_cleanup
):
    """The same check through the CLI: --validate-config-only with AWS_PROFILE."""
    import importlib
    import sys

    cli_main = importlib.import_module("inventag.cli.main")
    monkeypatch.setenv("AWS_PROFILE", "someprofile")
    monkeypatch.setattr(sys, "argv", ["inventag", "--validate-config-only"])
    try:
        cli_main.main()
    except SystemExit:
        pass
    out = capsys.readouterr()
    assert "account specification" not in (out.out + out.err)


def _comprehensive(mode="auto"):
    disc = ComprehensiveAWSDiscovery(
        session=mock.MagicMock(),
        regions=["us-east-1"],
        fallback_display_mode=mode,
        enable_billing_validation=True,
    )

    def billing():
        disc.billing_services = {"ec2", "glue", "cloudfront", "cloudfrontflatratepl"}
        disc.billing_spend = {k: 1.0 for k in disc.billing_services}

    def services(max_workers):
        disc.resources.extend([_row("EC2", "i-1"), _row("CLOUDFRONT", "d-1")])
        disc.discovered_services.update({"ec2", "cloudfront"})

    patches = [
        mock.patch.object(disc, "_discover_billing_services", billing),
        mock.patch.object(disc, "_discover_all_service_resources", services),
        mock.patch.object(disc, "_enrich_with_tagging_api"),
        mock.patch.object(disc, "_enhance_s3_buckets"),
    ]
    return disc, patches


def _run_comprehensive(level, mode="auto"):
    disc, patches = _comprehensive(mode)
    for p in patches:
        p.start()
    try:
        with _capture(level) as records:
            disc.discover_all_resources()
    finally:
        mock.patch.stopall()
    return disc, records


_LOGGERS = (
    "inventag.discovery.inventory",
    "inventag.discovery.comprehensive_discovery",
)


class _Capture(logging.Handler):
    def __init__(self):
        super().__init__(logging.DEBUG)
        self.records = []

    def emit(self, record):
        self.records.append(record)


@contextlib.contextmanager
def _capture(level):
    """Record the discovery loggers at ``level`` whatever the order of the tests.

    The handler sits on the two module loggers, so it does not depend on
    ``propagate`` (AWSResourceInventory sets it to False on first use). A
    control line at WARNING is logged first and must be in the capture: an
    empty capture fails here, so a test that asserts a line is absent cannot
    pass on nothing.
    """
    cap = _Capture()
    saved = []
    for name in _LOGGERS:
        lg = logging.getLogger(name)
        saved.append((lg, lg.level))
        lg.addHandler(cap)
        lg.setLevel(level)
    try:
        for name in _LOGGERS:
            logging.getLogger(name).warning("capture control %s", name)
        yield cap.records
        controls = [
            r.getMessage() for r in cap.records if "capture control" in r.getMessage()
        ]
        assert len(controls) == len(_LOGGERS), "the capture is empty or incomplete"
    finally:
        for lg, old in saved:
            lg.removeHandler(cap)
            lg.setLevel(old)


def _msgs(records, level=None):
    return [r.getMessage() for r in records if level is None or r.levelno == level]


def test_comprehensive_lines_say_what_they_count():
    disc, records = _run_comprehensive(logging.INFO)
    msgs = _msgs(records)
    real = [r for r in disc.resources if r["discovered_via"] != "CostExplorer:Fallback"]
    assert len(real) == 2 and len(disc.resources) == 3
    done = [m for m in msgs if m.startswith("✅")]
    assert len(done) == 1
    assert re.fullmatch(
        r"✅ Comprehensive discovery complete in \d+\.\ds\. "
        r"Discovered resources: 2\. Services with discovered resources: 2\.",
        done[0],
    )
    assert "📊 Post-processing complete: duplicates were removed." in msgs
    # no number of these lines includes the billed-only row (v1.5.0 statement)
    assert not [m for m in msgs if "Rows" in m or "unique" in m]
    assert (
        "💰 Added one row for each billed service with no discovered resources "
        "(marked 'detected from billing')." in msgs
    )


def test_comprehensive_billed_only_line_is_info_not_warning():
    _, records = _run_comprehensive(logging.INFO)
    hits = [r for r in records if BILLED_ONLY in r.getMessage()]
    assert len(hits) == 1 and hits[0].levelno == logging.INFO
    assert hits[0].getMessage() == "💸 " + BILLED_ONLY


def test_comprehensive_default_level_hides_billed_only_line():
    _, records = _run_comprehensive(logging.WARNING)
    assert not [m for m in _msgs(records) if "billing usage" in m]


def _inventory(mode="auto"):
    inv = AWSResourceInventory(
        session=mock.MagicMock(),
        regions=["us-east-1"],
        enable_billing_validation=True,
        fallback_display_mode=mode,
    )

    def billing():
        inv.billing_validated_services = {"EC2", "GLUE", "CLOUDFRONT", "CLOUDFRONTFLAT"}
        inv.billing_spend_by_service = {k: 0.0 for k in inv.billing_validated_services}

    rows = [_row("EC2", "i-1"), _row("CLOUDFRONT", "d-1")]
    inv.billing_services = set()
    return inv, billing, rows


def _run_inventory(level, mode="auto"):
    inv, billing, rows = _inventory(mode)
    with (
        mock.patch.object(inv, "_discover_services_via_billing", billing),
        mock.patch.object(
            ComprehensiveAWSDiscovery, "discover_all_resources", return_value=rows
        ),
        mock.patch.object(inv, "_enhance_s3_buckets", create=True),
    ):
        with _capture(level) as records:
            inv.discover_resources()
    return inv, records


def test_inventory_lines_say_what_they_count():
    inv, records = _run_inventory(logging.INFO)
    msgs = _msgs(records)
    fallback = [
        r for r in inv.resources if r.get("discovered_via") == "CostExplorer:Fallback"
    ]
    assert fallback, "both passes must add a row"
    n = len(inv.resources)
    assert n == 4
    assert (
        "Added one row for each billed service that still had no row "
        "(marked 'detected from billing')." in msgs
    )
    assert INV_BILLED_NEW in msgs
    assert (
        "Discovery complete. Discovered resources: 2. "
        "Services with discovered resources: 2. Billed services with no "
        "discovered resources have one row each (marked 'detected from billing'); "
        "they are not in these counts." in msgs
    )
    done = [x for x in msgs if x.startswith("Discovery complete.")]
    assert len(done) == 1 and f"{n}" not in done[0] and "Rows" not in done[0]
    assert not [x for x in msgs if x.startswith("Added") and re.search(r"\d", x)]
    assert not [x for x in msgs if "Added one row for each billed service with no" in x]


def test_inventory_equal_form_with_fallback_never():
    inv, records = _run_inventory(logging.INFO, mode="never")
    msgs = _msgs(records)
    assert len(inv.resources) == 2
    assert (
        "Discovery complete. Discovered resources: 2. "
        "Services with discovered resources: 2." in msgs
    )


def test_inventory_billed_only_line_is_info_not_warning():
    _, records = _run_inventory(logging.INFO)
    hits = [r for r in records if INV_BILLED_OLD in r.getMessage()]
    assert hits and all(r.levelno == logging.INFO for r in hits)
    assert not [r for r in hits if "untagged" in r.getMessage()]


def test_inventory_default_level_hides_billed_only_line():
    _, records = _run_inventory(logging.WARNING)
    assert not [m for m in _msgs(records) if "billing usage" in m]


class _Stream(io.StringIO):
    def __init__(self, tty):
        super().__init__()
        self._tty = tty

    def isatty(self):
        return self._tty


def test_spinner_writes_nothing_when_stdout_is_not_a_terminal(monkeypatch):
    stream = _Stream(False)
    monkeypatch.setattr("sys.stdout", stream)
    sp = ProgressSpinner("working")
    sp.start()
    time.sleep(0.25)
    sp.stop()
    assert stream.getvalue() == ""
    assert sp.thread is None


def test_spinner_still_writes_frames_on_a_terminal(monkeypatch):
    stream = _Stream(True)
    monkeypatch.setattr("sys.stdout", stream)
    sp = ProgressSpinner("working")
    sp.start()
    time.sleep(0.25)
    sp.stop()
    assert "working" in stream.getvalue()
    assert stream.getvalue().endswith("\r")


class _BrokenIsatty(io.StringIO):
    def __init__(self, error):
        super().__init__()
        self._error = error

    def isatty(self):
        raise self._error


@pytest.mark.parametrize("error", [OSError("not supported"), ValueError("closed")])
def test_spinner_is_silent_when_isatty_raises(monkeypatch, error):
    stream = _BrokenIsatty(error)
    monkeypatch.setattr("sys.stdout", stream)
    sp = ProgressSpinner("working")
    sp.start()
    sp.stop()
    assert stream.getvalue() == ""
    assert sp.thread is None


def _run_inventory_with_dynamic_discovery(spend=1.0):
    """The billed-only services have spend, so dynamic discovery starts (stubbed)."""
    inv, _billing, rows = _inventory()

    def billing():
        inv.billing_validated_services = {"EC2", "GLUE", "CLOUDFRONT", "CLOUDFRONTFLAT"}
        inv.billing_spend_by_service = {
            k: spend for k in inv.billing_validated_services
        }

    empty = {
        "resources": [],
        "results": [],
        "performance": {
            "total_resources_found": 0,
            "total_execution_time": 0.0,
            "resources_per_second": 0.0,
        },
    }
    spinner_messages = []
    real_init = ProgressSpinner.__init__

    def recording_init(self, message="Processing"):
        spinner_messages.append(message)
        real_init(self, message)

    with (
        mock.patch.object(inv, "_discover_services_via_billing", billing),
        mock.patch.object(
            ComprehensiveAWSDiscovery, "discover_all_resources", return_value=rows
        ),
        mock.patch(
            "inventag.discovery.optimized_dynamic_discovery."
            "OptimizedDynamicDiscovery.discover_services_parallel",
            return_value=empty,
        ),
        mock.patch.object(ProgressSpinner, "__init__", recording_init),
        _capture(logging.INFO) as records,
    ):
        inv.discover_resources()
    return _msgs(records), spinner_messages


def test_dynamic_discovery_lines_hold_no_count_of_billed_services():
    msgs, spinners = _run_inventory_with_dynamic_discovery()
    assert (
        "Trying dynamic discovery for billed services with no discovered resources."
        in msgs
    )
    assert "🚀 Performing optimized dynamic discovery" in spinners
    assert (
        "Normalized the resources for consistent state management." in msgs
    ), "positive control: the normalising line is printed"
    for text in msgs + spinners:
        if "dynamic discovery" in text or text.startswith("Normalized"):
            assert not re.search(r"\d", text), text
    assert not [m for m in msgs if m.startswith("Attempting optimized")]
