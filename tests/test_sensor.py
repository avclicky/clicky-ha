"""Tests for the Clicky sensor platform."""

from collections.abc import AsyncGenerator
import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pyclicky import Report
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.clicky.const import (
    CONF_SITE_ID,
    CONF_SITEKEY,
    DOMAIN,
    REPORT_TYPES,
)
from custom_components.clicky.sensor import SENSOR_TYPES

from .common import _make_reports

# Clicky report type -> value returned by the mocked API.
DEFAULT_VALUES: dict[str, Any] = {
    "visitors-online": 12,
    "time-total": 345,
    "visitors": 144,
    "visitors-unique": 137,
    "visitors-new": 128,
    "actions": 149,
    "actions-pageviews": 140,
    "actions-downloads": 3,
    "actions-outbounds": 6,
    "actions-clicks": 2,
    "actions-average": 1.5,
    "time-average": 42,
    "bounce-rate": 97,
}

ENABLED_BY_DEFAULT = {
    "visitorsOnline",
    "timeTotal",
    "visitors",
    "actions",
    "bounceRate",
}

TRANSLATIONS = json.loads(
    (
        Path(__file__).parent.parent
        / "custom_components"
        / "clicky"
        / "translations"
        / "en.json"
    ).read_text()
)


@pytest.fixture
def values() -> dict[str, Any]:
    """Overrides for the values returned by the mocked API."""
    return {}


@pytest.fixture
def reports(values: dict[str, Any]) -> dict[str, Report]:
    """The reports returned by the mocked API."""
    return _make_reports(DEFAULT_VALUES | values)


@pytest.fixture
async def client(reports: dict[str, Report]) -> AsyncMock:
    """A ClickyClient mock returning fixed report values."""
    client = AsyncMock()
    client.__aenter__.return_value = client
    client.__aexit__.return_value = None

    client.query_many.return_value = reports

    return client


@pytest.fixture
async def setup_entry(
    hass: HomeAssistant, client: AsyncMock
) -> AsyncGenerator[MockConfigEntry]:
    """Set up a Clicky config entry backed by the mocked client."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_SITE_ID: "12345",
            CONF_SITEKEY: "abcdef",
        },
    )
    entry.add_to_hass(hass)

    with patch(
        "custom_components.clicky.ClickyClient",
        return_value=client,
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        # Keep the client mocked for tests that reload the entry.
        yield entry


def _state(hass: HomeAssistant, entity_registry: er.EntityRegistry, key: str) -> str:
    """Return the state of the sensor with the given description key."""
    entity_id = entity_registry.async_get_entity_id("sensor", DOMAIN, f"12345_{key}")
    assert entity_id is not None
    state = hass.states.get(entity_id)
    assert state is not None
    return state.state


def test_sensor_definitions_are_consistent() -> None:
    """Test that every sensor has a report type and a translated name."""
    keys = [description.key for description in SENSOR_TYPES]
    assert len(keys) == len(set(keys))
    assert set(keys) == set(REPORT_TYPES)

    report_types = list(REPORT_TYPES.values())
    assert len(report_types) == len(set(report_types))

    names = TRANSLATIONS["entity"]["sensor"]
    translation_keys = [description.translation_key for description in SENSOR_TYPES]
    assert set(translation_keys) == set(names)
    assert all(names[key]["name"] for key in names)

    assert {
        description.key
        for description in SENSOR_TYPES
        if description.entity_registry_enabled_default
    } == ENABLED_BY_DEFAULT


@pytest.mark.asyncio
async def test_async_setup_entry(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    setup_entry: MockConfigEntry,
) -> None:
    """Test that async_setup_entry creates the expected sensors."""

    entities = [
        entity
        for entity in entity_registry.entities.values()
        if entity.platform == DOMAIN
    ]

    assert len(entities) == len(SENSOR_TYPES)

    unique_ids = {entity.unique_id for entity in entities}
    assert unique_ids == {f"12345_{key}" for key in REPORT_TYPES}

    # The sensors that existed before 0.3.0 keep their unique IDs.
    assert {"12345_visitorsOnline", "12345_timeTotal"} <= unique_ids


@pytest.mark.asyncio
async def test_sensors_enabled_by_default(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    setup_entry: MockConfigEntry,
) -> None:
    """Test that only the core sensors are enabled out of the box."""

    enabled = set()
    for key in REPORT_TYPES:
        entity_id = entity_registry.async_get_entity_id(
            "sensor", DOMAIN, f"12345_{key}"
        )
        assert entity_id is not None
        entry = entity_registry.entities[entity_id]
        if entry.disabled_by is None:
            enabled.add(key)
            assert hass.states.get(entity_id) is not None
        else:
            assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
            assert hass.states.get(entity_id) is None

    assert enabled == ENABLED_BY_DEFAULT


@pytest.mark.asyncio
async def test_sensor_native_value(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    setup_entry: MockConfigEntry,
) -> None:
    """Test native_value returns coordinator data via the state machine."""

    assert _state(hass, entity_registry, "visitorsOnline") == "12"
    assert _state(hass, entity_registry, "timeTotal") == "345"
    assert _state(hass, entity_registry, "visitors") == "144"
    assert _state(hass, entity_registry, "actions") == "149"
    assert _state(hass, entity_registry, "bounceRate") == "97"


@pytest.mark.asyncio
async def test_disabled_sensor_can_be_enabled(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    setup_entry: MockConfigEntry,
) -> None:
    """Test that a sensor that is off by default reports once enabled."""

    for key in REPORT_TYPES:
        entity_id = entity_registry.async_get_entity_id(
            "sensor", DOMAIN, f"12345_{key}"
        )
        assert entity_id is not None
        entity_registry.async_update_entity(entity_id, disabled_by=None)

    assert await hass.config_entries.async_reload(setup_entry.entry_id)
    await hass.async_block_till_done()

    for key, report_type in REPORT_TYPES.items():
        assert _state(hass, entity_registry, key) == str(DEFAULT_VALUES[report_type])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("values", "visitors_state", "time_state"),
    [
        ({"visitors-online": None}, "0", "345"),
        ({"time-total": None}, "12", "0"),
    ],
    ids=["visitors_online_empty", "time_total_empty"],
)
async def test_sensor_empty_report(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    setup_entry: MockConfigEntry,
    visitors_state: str,
    time_state: str,
) -> None:
    """Test that a report without a value is published as zero, not unknown."""

    assert _state(hass, entity_registry, "visitorsOnline") == visitors_state
    assert _state(hass, entity_registry, "timeTotal") == time_state


@pytest.mark.asyncio
async def test_sensor_attributes(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    setup_entry: MockConfigEntry,
) -> None:
    """Test static sensor attributes via the entity registry."""

    entity_id = entity_registry.async_get_entity_id(
        "sensor", DOMAIN, "12345_visitorsOnline"
    )
    entry = entity_registry.entities[entity_id]

    assert entry.unique_id == "12345_visitorsOnline"
    assert entry.original_name == "Visitors Online"

    for key, name, unit in (
        ("timeTotal", "Total Time Spent", "s"),
        ("visitors", "Visitors Today", None),
        ("bounceRate", "Bounce Rate", "%"),
        ("timeAverage", "Average Time per Visitor", "s"),
    ):
        entity_id = entity_registry.async_get_entity_id(
            "sensor", DOMAIN, f"12345_{key}"
        )
        entry = entity_registry.entities[entity_id]
        assert entry.original_name == name
        assert entry.unit_of_measurement == unit
