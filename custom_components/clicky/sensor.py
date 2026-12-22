"""Sensors for Clicky Web Analytics."""

from typing import override

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_SITE_ID, DOMAIN
from .coordinator import ClickyConfigEntry, ClickyCoordinator

# Each key must have an entry in const.REPORT_TYPES (the Clicky report it reads)
# and a name under entity.sensor.<translation_key> in translations/en.json.
# The less commonly wanted statistics are created disabled; users enable them
# from the device page.
SENSOR_TYPES: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="visitorsOnline",
        translation_key="visitors_online",
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key="timeTotal",
        translation_key="time_total",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfTime.SECONDS,
    ),
    SensorEntityDescription(
        key="visitors",
        translation_key="visitors",
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    SensorEntityDescription(
        key="visitorsUnique",
        translation_key="visitors_unique",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="visitorsNew",
        translation_key="visitors_new",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="actions",
        translation_key="actions",
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    SensorEntityDescription(
        key="actionsPageviews",
        translation_key="actions_pageviews",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="actionsDownloads",
        translation_key="actions_downloads",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="actionsOutbounds",
        translation_key="actions_outbounds",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="actionsClicks",
        translation_key="actions_clicks",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="actionsAverage",
        translation_key="actions_average",
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="timeAverage",
        translation_key="time_average",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        entity_registry_enabled_default=False,
    ),
    SensorEntityDescription(
        key="bounceRate",
        translation_key="bounce_rate",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ClickyConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Clicky Web Analytics platform."""
    coordinator = entry.runtime_data
    site_id = entry.data[CONF_SITE_ID]

    async_add_entities(
        ClickySensor(
            coordinator=coordinator,
            description=description,
            site_id=site_id,
        )
        for description in SENSOR_TYPES
    )


class ClickySensor(CoordinatorEntity[ClickyCoordinator], SensorEntity):
    """A Clicky sensor entity."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ClickyCoordinator,
        description: SensorEntityDescription,
        site_id: str,
    ) -> None:
        """Initialise the platform with a data instance."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{site_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, site_id)},
            entry_type=DeviceEntryType.SERVICE,
            name=f"Clicky: {site_id}",
            manufacturer="Clicky Web Analytics",
        )

    @property
    @override
    def native_value(self) -> StateType | None:
        """Return the state."""
        return self.coordinator.data[self.entity_description.key]
