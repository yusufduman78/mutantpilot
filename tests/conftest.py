"""Shared test setup."""

from __future__ import annotations

import os

import pytest


@pytest.fixture(autouse=True, scope="session")
def _redirect_results(tmp_path_factory):
    """Send anything a test writes to a temporary directory.

    Several commands write tables and figures into ``results/``; without this
    a test run would overwrite the results committed to the repository.
    """

    os.environ["MUTANTPILOT_RESULTS"] = str(tmp_path_factory.mktemp("results"))
    yield
    os.environ.pop("MUTANTPILOT_RESULTS", None)
