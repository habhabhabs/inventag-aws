"""A2 (architect ruling 1, wave 2): the CI job at the boto3/botocore floor
(ci.yml, boto-floor-tests) runs the concurrency tests, so the limiter and its
wiring are checked at the oldest supported botocore."""

from pathlib import Path

import yaml

CI = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "ci.yml"


def test_the_floor_job_runs_tests_unit_concurrency():
    job = yaml.safe_load(CI.read_text())["jobs"]["boto-floor-tests"]
    runs = "\n".join(step.get("run", "") for step in job["steps"])
    pytest_lines = runs[runs.index("python -m pytest") :]
    assert "tests/unit/concurrency" in pytest_lines.split()


FLOOR_PROVED = [
    "test_interrupt_message",
    "test_cost_requests",
    "test_one_cost_explorer_request",
    "test_cost_analysis_request_count",
    "test_cost_explorer_default_level",
    "test_slow_cost_explorer_keeps_the_account",
    "test_secret_field_sweep",
    "test_unmasked_secret_fields_never_read",
    "test_secret_values_never_written",
    "test_v152_botocore_14419_denials",
    "test_v131_masking_names",
    "test_security_redaction",
    "test_guard_block_visible",
    "test_moto_serves_the_installed_botocore",
    "test_cli_stop_stops_the_limiter",
    "test_two_deadlines_on_one_session",
    "test_upload_clients_retry",
    "test_client_cache_per_scan",
    "test_caller_identity_once_per_session",
    "test_abandoned_account_stops_retrying",
]


def test_the_floor_job_runs_the_sdk_sensitive_tests():
    """The cost request, SIGTERM and secret-field tests read the installed
    botocore (models, Config, client calls), so the floor job runs them."""
    job = yaml.safe_load(CI.read_text())["jobs"]["boto-floor-tests"]
    runs = "\n".join(step.get("run", "") for step in job["steps"])
    listed = runs[runs.index("python -m pytest") :].split()
    for name in FLOOR_PROVED + ["test_sigterm_line_one_write"]:
        assert f"tests/unit/{name}.py" in listed, name
