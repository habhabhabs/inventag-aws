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


# ------------------------------------------- fix round (architect plan, s. 2)
#
# Ten more lines on the dynamic-discovery path. At INFO and above no line
# holds the billed name; at DEBUG the old text (with the name) is still there.

import contextlib  # noqa: E402

from botocore.exceptions import ClientError  # noqa: E402

from inventag.discovery import optimized_dynamic_discovery as odd  # noqa: E402

BILLED = "zzbilledsvc"
INV_LOGGER = "inventag.discovery.inventory"
ODD_LOGGER = "inventag.discovery.optimized_dynamic_discovery"


class _Records(logging.Handler):
    def __init__(self):
        super().__init__(logging.DEBUG)
        self.records = []

    def emit(self, record):
        self.records.append(record)


@contextlib.contextmanager
def _logs(*names):
    """All records of ``names`` at DEBUG. A control line at WARNING must be in
    the capture, so a test that asserts an absent line cannot pass on nothing."""
    cap = _Records()
    saved = []
    for name in names:
        lg = logging.getLogger(name)
        saved.append((lg, lg.level))
        lg.addHandler(cap)
        lg.setLevel(logging.DEBUG)
    try:
        for name in names:
            logging.getLogger(name).warning("capture control %s", name)
        yield cap.records
        controls = [r for r in cap.records if "capture control" in r.getMessage()]
        assert len(controls) == len(names), "the capture is empty or incomplete"
    finally:
        for lg, old in saved:
            lg.removeHandler(cap)
            lg.setLevel(old)


def _at(records, level):
    """Messages at ``level`` and above (INFO: what --verbose prints)."""
    return [r.getMessage() for r in records if r.levelno >= level]


def _debug(records):
    return [r.getMessage() for r in records if r.levelno == logging.DEBUG]


def _no_billed_name_above_debug(records):
    for text in _at(records, logging.INFO):
        assert BILLED not in text.lower(), text


def _one(records, level, text):
    hits = [r for r in records if r.getMessage() == text]
    assert len(hits) == 1, [r.getMessage() for r in records]
    assert hits[0].levelno == level
    return hits[0]


def _by_name_run():
    inv, _billing, _rows = _inventory()
    with (
        mock.patch.object(inv, "_get_service_client_name", return_value=BILLED),
        mock.patch.object(
            inv,
            "_discover_service_dynamically",
            side_effect=RuntimeError(f"boom {BILLED}"),
        ),
        _logs(INV_LOGGER) as records,
    ):
        inv._discover_service_by_name(BILLED)
    return records


def test_item1_attempting_dynamic_discovery_is_debug():
    records = _by_name_run()
    old = (
        f"Attempting dynamic discovery for service: {BILLED.upper()} "
        f"(client: {BILLED})"
    )
    _one(records, logging.DEBUG, old)
    assert not [m for m in _at(records, logging.INFO) if m.startswith("Attempting")]


def test_item2_dynamic_discovery_failure_names_region_not_service():
    records = _by_name_run()
    _one(
        records,
        logging.WARNING,
        "Dynamic discovery failed for a service in us-east-1: RuntimeError. "
        "Run with --debug for the detail.",
    )
    assert (
        f"Dynamic discovery failed for {BILLED} in us-east-1: boom {BILLED}"
        in _debug(records)
    )
    _no_billed_name_above_debug(records)


def test_item3_optimized_failure_error_holds_the_type_only():
    inv, _billing, rows = _inventory()

    def billing():
        inv.billing_validated_services = {"EC2", BILLED.upper()}
        inv.billing_spend_by_service = {"EC2": 1.0, BILLED.upper(): 1.0}

    with (
        mock.patch.object(inv, "_discover_services_via_billing", billing),
        mock.patch.object(
            ComprehensiveAWSDiscovery, "discover_all_resources", return_value=rows
        ),
        mock.patch.object(
            odd.OptimizedDynamicDiscovery,
            "discover_services_parallel",
            side_effect=RuntimeError(f"boom {BILLED}"),
        ),
        mock.patch.object(inv, "_discover_service_by_name"),
        _logs(INV_LOGGER) as records,
    ):
        inv.discover_resources()
    _one(
        records,
        logging.ERROR,
        "Optimized dynamic discovery failed: RuntimeError. "
        "Run with --debug for the detail.",
    )
    assert f"Optimized dynamic discovery failed: boom {BILLED}" in _debug(records)
    _no_billed_name_above_debug(records)


def _optimizer():
    return odd.OptimizedDynamicDiscovery(session=mock.MagicMock(), max_workers=2)


def _result():
    return odd.DiscoveryResult(
        service_name=BILLED,
        region="us-east-1",
        resources_found=0,
        operations_tried=0,
        execution_time=0.0,
        success=True,
    )


def test_item4_task_count_line_is_debug():
    opt = _optimizer()
    with (
        mock.patch.object(opt, "_discover_service_optimized", return_value=_result()),
        _logs(ODD_LOGGER) as records,
    ):
        opt.discover_services_parallel([BILLED], ["us-east-1"])
    _one(
        records,
        logging.DEBUG,
        "Starting optimized discovery for 1 tasks using 2 parallel workers",
    )
    assert not [m for m in _at(records, logging.INFO) if "parallel workers" in m]


def test_item5_failed_task_names_region_not_service():
    opt = _optimizer()
    with (
        mock.patch.object(
            opt,
            "_discover_service_optimized",
            side_effect=RuntimeError(f"boom {BILLED}"),
        ),
        _logs(ODD_LOGGER) as records,
    ):
        opt.discover_services_parallel([BILLED], ["us-east-1"])
    _one(
        records,
        logging.WARNING,
        "A dynamic discovery task failed in us-east-1: RuntimeError. "
        "Run with --debug for the detail.",
    )
    assert f"Task failed for {BILLED}-us-east-1: boom {BILLED}" in _debug(records)
    _no_billed_name_above_debug(records)


def test_item6_failed_operation_names_the_operation_only():
    opt = _optimizer()
    with (
        mock.patch.object(opt, "_get_cached_client", return_value=mock.MagicMock()),
        mock.patch.object(
            opt, "_get_optimized_operations", return_value=["ListThings"]
        ),
        mock.patch.object(
            opt,
            "_execute_operation_cached",
            side_effect=RuntimeError(f"boom {BILLED}"),
        ),
        _logs(ODD_LOGGER) as records,
    ):
        opt._discover_service_optimized(BILLED, "us-east-1", 1, 10)
    _one(
        records,
        logging.WARNING,
        "Operation ListThings failed: RuntimeError. Run with --debug for the detail.",
    )
    assert f"Operation ListThings failed for {BILLED}: boom {BILLED}" in _debug(records)
    _no_billed_name_above_debug(records)


def test_item7_failed_service_in_region_names_region_not_service():
    opt = _optimizer()
    with (
        mock.patch.object(opt, "_get_cached_client", return_value=mock.MagicMock()),
        mock.patch.object(
            opt,
            "_get_optimized_operations",
            side_effect=RuntimeError(f"boom {BILLED}"),
        ),
        _logs(ODD_LOGGER) as records,
    ):
        opt._discover_service_optimized(BILLED, "us-east-1", 1, 10)
    _one(
        records,
        logging.WARNING,
        "Dynamic discovery of a service in us-east-1 failed (RuntimeError); its "
        "resources there are not listed. Run with --debug for the detail.",
    )
    assert [m for m in _debug(records) if BILLED in m and "us-east-1" in m]
    _no_billed_name_above_debug(records)


def test_item8_client_failure_names_no_service():
    opt = _optimizer()
    with (
        mock.patch.object(
            odd, "create_client", side_effect=RuntimeError(f"boom {BILLED}")
        ),
        _logs(ODD_LOGGER) as records,
    ):
        assert opt._get_cached_client(BILLED, "us-east-1") is None
    _one(
        records,
        logging.WARNING,
        "Failed to create a client for a service: RuntimeError. "
        "Run with --debug for the detail.",
    )
    assert f"Failed to create client for {BILLED}: boom {BILLED}" in _debug(records)
    _no_billed_name_above_debug(records)


class _NoModel:
    @property
    def _service_model(self):
        raise RuntimeError(f"boom {BILLED}")


def test_item9_operations_failure_names_no_service():
    opt = _optimizer()
    with _logs(ODD_LOGGER) as records:
        assert opt._get_optimized_operations(_NoModel(), BILLED) == []
    _one(
        records,
        logging.WARNING,
        "Failed to get the operations of a service: RuntimeError. "
        "Run with --debug for the detail.",
    )
    assert f"Failed to get operations for {BILLED}: boom {BILLED}" in _debug(records)
    _no_billed_name_above_debug(records)


class _DeniedClient:
    def list_things(self):
        raise ClientError(
            {"Error": {"Code": "AccessDenied", "Message": f"denied {BILLED}"}},
            "ListThings",
        )


def test_item10_denied_names_operation_region_and_code_once():
    opt = _optimizer()
    with _logs(ODD_LOGGER) as records:
        for _ in range(2):
            opt._execute_operation_cached(
                _DeniedClient(), "ListThings", BILLED, "us-east-1"
            )
    _one(
        records,
        logging.WARNING,
        "No permission for ListThings in us-east-1 (AccessDenied). Resources of "
        "that service are skipped. Run with --debug for the service.",
    )
    assert (
        f"No permission for {BILLED} (ListThings in us-east-1: AccessDenied). "
        "Resources of this service are skipped." in _debug(records)
    )
    _no_billed_name_above_debug(records)


# ---------------------------- architect ruling section 12 (two more lines)


def _dynamically(create):
    inv, _billing, _rows = _inventory()
    with (
        mock.patch("inventag.discovery.inventory.create_client", **create),
        mock.patch.object(
            inv,
            "_call_operation_and_extract_resources",
            side_effect=RuntimeError(f"boom {BILLED}"),
        ),
        _logs(INV_LOGGER) as records,
    ):
        inv._discover_service_dynamically(BILLED, BILLED.upper(), "us-east-1")
    return records


def test_item11_failed_operation_of_dynamic_discovery_names_no_service():
    client = mock.MagicMock()
    client._service_model.operation_names = ["ListThings"]
    records = _dynamically({"return_value": client})
    _one(
        records,
        logging.WARNING,
        "Operation ListThings failed: RuntimeError. Run with --debug for the detail.",
    )
    assert f"Operation ListThings failed for {BILLED.upper()}: boom {BILLED}" in _debug(
        records
    )
    _no_billed_name_above_debug(records)


def test_item12_client_failure_of_dynamic_discovery_names_region_only():
    records = _dynamically({"side_effect": RuntimeError(f"boom {BILLED}")})
    _one(
        records,
        logging.WARNING,
        "Failed to create a client for a service in us-east-1: RuntimeError. "
        "Run with --debug for the detail.",
    )
    assert (
        f"Failed to create client for {BILLED} in us-east-1: boom {BILLED}"
        in _debug(records)
    )
    _no_billed_name_above_debug(records)
