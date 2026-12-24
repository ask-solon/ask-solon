"""Fixtures for the aggregate tests: parameters read from the real config files."""

from __future__ import annotations

import pytest

from solon.core.config import load_toml
from solon.panel.aggregate.stats import AggregateParams
from solon.panel.aggregate.verdict import VerdictParams


@pytest.fixture(scope="session")
def agg_params() -> AggregateParams:
    return AggregateParams.from_config(load_toml("gates"))


@pytest.fixture(scope="session")
def params() -> VerdictParams:
    return VerdictParams.from_config(load_toml("gates"), load_toml("weights_v1"))
