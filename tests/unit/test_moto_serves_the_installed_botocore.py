"""moto can answer the installed botocore for the services the CLI tests read.

Several tests run the whole CLI under moto and compare two runs. They expect
one change only: moto's Athena work group ``primary`` gets a new
``CreationTime`` in every run (``MOTO_CLOCK_CHANGE`` in
tests/unit/test_readonlyaccess_only.py). If moto cannot answer Athena, those
tests fail with "Total Changes 0" and say nothing about the cause.

That happened on 6 Dec 2026: botocore 1.44.19 moved Athena from the JSON
protocol (``X-Amz-Target``) to REST-JSON (one URL path per operation). moto
5.2.5 knew only the old form and answered every Athena call with 404 "Not yet
implemented"; moto 5.2.7 answers both. CI installs the newest botocore that
requirements.txt allows, so a new botocore can reach CI before a moto that
knows it. This test fails first, with the cause and the next step.
"""

import boto3
import botocore
import moto
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws


@pytest.fixture
def athena():
    with mock_aws():
        yield boto3.client(
            "athena",
            region_name="us-east-1",
            aws_access_key_id="testing",
            aws_secret_access_key="testing",
        )


def _hint(athena):
    protocol = athena.meta.service_model.metadata.get("protocol")
    return (
        f"moto {moto.__version__} cannot answer Athena as botocore "
        f"{botocore.__version__} sends it (protocol {protocol}). Raise the moto "
        "pin in requirements-dev.txt (and the moto server pin in "
        ".github/workflows/package.yml) to a release that supports it."
    )


def test_moto_lists_the_primary_work_group(athena):
    try:
        groups = athena.list_work_groups()["WorkGroups"]
    except ClientError as error:  # moto: 404 "Not yet implemented"
        pytest.fail(f"{_hint(athena)} ({error})")
    assert "primary" in [g["Name"] for g in groups], _hint(athena)


def test_moto_creates_and_reads_a_work_group(athena):
    try:
        athena.create_work_group(Name="wg-probe")
        group = athena.get_work_group(WorkGroup="wg-probe")["WorkGroup"]
    except ClientError as error:
        pytest.fail(f"{_hint(athena)} ({error})")
    assert group["Name"] == "wg-probe"
