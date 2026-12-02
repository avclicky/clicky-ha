"""Pytest plugin adapting pytest-homeassistant-custom-component to the tests."""

from collections.abc import Generator

import pytest


class _Overrides:
    """Fixtures overriding those of pytest-homeassistant-custom-component.

    Registered from pytest_configure, after the harness plugin, so that these
    definitions take precedence over the harness's own.
    """

    @pytest.fixture(autouse=True)
    def _enable_custom_integrations(
        self, enable_custom_integrations: None
    ) -> Generator[None]:
        """Load custom_components/ in every test, like pytest-homeassistant does."""
        yield

    @pytest.fixture
    def expected_lingering_timers(self) -> bool:
        """Allow Home Assistant's delayed storage writes to outlive a test."""
        return True


def pytest_configure(config: pytest.Config) -> None:
    """Register the fixture overrides."""
    config.pluginmanager.register(_Overrides(), "clicky_compat_overrides")
