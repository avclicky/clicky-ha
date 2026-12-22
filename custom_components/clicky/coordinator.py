"""Coordinator to handle Clicky API access."""

import asyncio
import logging
from typing import Any, override

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from pyclicky import AuthenticationError, ClickyAPIError, ClickyClient, ConnectionError

from .const import DOMAIN, REPORT_TYPES, REQUEST_TIMEOUT, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)

type ClickyConfigEntry = ConfigEntry[ClickyCoordinator]


class ClickyCoordinator(DataUpdateCoordinator):
    """Handle fetching Clicky data and updating sensors."""

    config_entry: ClickyConfigEntry

    def __init__(
        self, hass: HomeAssistant, config_entry: ClickyConfigEntry, client: ClickyClient
    ) -> None:
        """Initialize the data handler."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )

        self.client = client

    @override
    async def _async_update_data(
        self,
    ) -> dict[str, Any]:
        """Fetch data from API endpoint."""
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT), self.client:
                # One request for every statistic: Clicky allows only one
                # simultaneous request per IP address per site.
                reports = await self.client.query_many(
                    REPORT_TYPES.values(), date="today"
                )
        except AuthenticationError as error:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN,
                translation_key="invalid_auth",
            ) from error
        except (ConnectionError, TimeoutError) as error:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="cannot_connect",
            ) from error
        except ClickyAPIError as error:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="api_error",
            ) from error

        # A report without a value (no data yet today) is published as zero.
        return {
            key: value if (value := reports[report_type].value) is not None else 0
            for key, report_type in REPORT_TYPES.items()
        }
