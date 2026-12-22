"""Tests for the Clicky coordinator."""

import asyncio
from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from pyclicky import AuthenticationError, ClickyAPIError, ConnectionError
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.clicky.const import (
    CONF_SITE_ID,
    CONF_SITEKEY,
    DOMAIN,
    REPORT_TYPES,
    UPDATE_INTERVAL,
)

from .common import _make_reports
from .const import TEST_SITE_ID, TEST_SITEKEY


async def _hang(*args: Any, **kwargs: Any) -> None:
    """Simulate a request that never completes."""
    await asyncio.Event().wait()


# (side effect of the API call, config entry state when the first refresh
# fails, translation key of the error, type of its cause)
FAILURES = [
    pytest.param(
        AuthenticationError("Invalid sitekey"),
        ConfigEntryState.SETUP_ERROR,
        "invalid_auth",
        AuthenticationError,
        id="auth_failure",
    ),
    pytest.param(
        ConnectionError("Connection refused"),
        ConfigEntryState.SETUP_RETRY,
        "cannot_connect",
        ConnectionError,
        id="connection_error",
    ),
    pytest.param(
        TimeoutError(),
        ConfigEntryState.SETUP_RETRY,
        "cannot_connect",
        TimeoutError,
        id="request_timeout",
    ),
    pytest.param(
        ClickyAPIError("Unexpected Error"),
        ConfigEntryState.SETUP_RETRY,
        "api_error",
        ClickyAPIError,
        id="api_error",
    ),
]


@pytest.fixture
def mock_config_entry(hass: HomeAssistant) -> MockConfigEntry:
    """Add a Clicky config entry to Home Assistant."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_SITE_ID: TEST_SITE_ID,
            CONF_SITEKEY: TEST_SITEKEY,
        },
    )
    entry.add_to_hass(hass)
    return entry


REPORTS = {"visitors-online": 5, "time-total": 120}


@pytest.fixture
def mock_query_many() -> Generator[AsyncMock]:
    """Mock the Clicky API call that fetches every report."""
    with (
        patch(
            "pyclicky.ClickyClient.query_many",
            AsyncMock(return_value=_make_reports(REPORTS)),
        ) as mock_query_many,
        # The reauth flow validates a new sitekey with this call.
        patch(
            "pyclicky.ClickyClient.visitors_online",
            AsyncMock(return_value=_make_reports(REPORTS)["visitors-online"]),
        ),
    ):
        yield mock_query_many


def _sensor_states(hass: HomeAssistant, entity_registry: er.EntityRegistry) -> set[str]:
    """Return the states of the Clicky sensors."""
    states = set()
    for key in ("visitorsOnline", "timeTotal"):
        entity_id = entity_registry.async_get_entity_id(
            "sensor", DOMAIN, f"{TEST_SITE_ID}_{key}"
        )
        assert entity_id is not None
        state = hass.states.get(entity_id)
        assert state is not None
        states.add(state.state)
    return states


@pytest.mark.parametrize(
    ("side_effect", "entry_state", "translation_key", "cause"),
    FAILURES,
)
async def test_first_refresh_failure(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_query_many: AsyncMock,
    side_effect: Exception,
    entry_state: ConfigEntryState,
    translation_key: str,
    cause: type[Exception],
) -> None:
    """Test that a failing first refresh fails the config entry setup."""
    mock_query_many.side_effect = side_effect

    assert not await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is entry_state
    assert not hass.states.async_all("sensor")


async def test_first_refresh_request_timeout(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_query_many: AsyncMock,
) -> None:
    """Test that a hanging request times out and the setup is retried."""
    mock_query_many.side_effect = _hang

    with patch("custom_components.clicky.coordinator.REQUEST_TIMEOUT", 0):
        assert not await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY
    assert not hass.states.async_all("sensor")


@pytest.mark.parametrize(
    ("side_effect", "entry_state", "translation_key", "cause"),
    FAILURES,
)
async def test_scheduled_refresh_failure(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    freezer: FrozenDateTimeFactory,
    mock_config_entry: MockConfigEntry,
    mock_query_many: AsyncMock,
    side_effect: Exception,
    entry_state: ConfigEntryState,
    translation_key: str,
    cause: type[Exception],
) -> None:
    """Test that a failing scheduled refresh makes the sensors unavailable."""
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert _sensor_states(hass, entity_registry) == {"5", "120"}

    mock_query_many.side_effect = side_effect

    freezer.tick(UPDATE_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert _sensor_states(hass, entity_registry) == {STATE_UNAVAILABLE}

    coordinator = mock_config_entry.runtime_data
    assert coordinator.last_exception.translation_domain == DOMAIN
    assert coordinator.last_exception.translation_key == translation_key
    assert isinstance(coordinator.last_exception.__cause__, cause)

    if entry_state is ConfigEntryState.SETUP_ERROR:
        # An authentication failure stops polling and asks the user for a new
        # sitekey.
        flows = list(mock_config_entry.async_get_active_flows(hass, {SOURCE_REAUTH}))
        assert len(flows) == 1
        assert flows[0]["step_id"] == "reauth_confirm"
        return

    # The sensors recover once the API responds again.
    mock_query_many.side_effect = None

    freezer.tick(UPDATE_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert _sensor_states(hass, entity_registry) == {"5", "120"}


async def test_reauth_recovers_entry(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    freezer: FrozenDateTimeFactory,
    mock_config_entry: MockConfigEntry,
    mock_query_many: AsyncMock,
) -> None:
    """Test that a rejected sitekey can be replaced without re-adding the entry."""
    hass.config_entries.async_update_entry(mock_config_entry, unique_id=TEST_SITE_ID)

    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    mock_query_many.side_effect = AuthenticationError("Invalid sitekey")
    freezer.tick(UPDATE_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert _sensor_states(hass, entity_registry) == {STATE_UNAVAILABLE}
    [flow] = mock_config_entry.async_get_active_flows(hass, {SOURCE_REAUTH})

    # The new sitekey works.
    mock_query_many.side_effect = None
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {CONF_SITEKEY: "new_sitekey"}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert mock_config_entry.data[CONF_SITEKEY] == "new_sitekey"
    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert _sensor_states(hass, entity_registry) == {"5", "120"}


async def test_single_request_for_all_reports(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_config_entry: MockConfigEntry,
    mock_query_many: AsyncMock,
) -> None:
    """Test that every poll fetches all report types in one API request."""
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_query_many.await_count == 1
    (report_types,), kwargs = mock_query_many.await_args
    assert list(report_types) == list(REPORT_TYPES.values())
    assert kwargs == {"date": "today"}

    freezer.tick(UPDATE_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert mock_query_many.await_count == 2
    assert mock_config_entry.runtime_data.data.keys() == REPORT_TYPES.keys()
