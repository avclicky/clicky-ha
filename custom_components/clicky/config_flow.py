"""Config flow for the Clicky Web Analytics integration."""

import asyncio
from collections.abc import Mapping
from typing import Any, override

from aiohttp import ClientError
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from pyclicky import (
    AuthenticationError,
    ClickyAPIError,
    ClickyClient,
    ConnectionError,
    InvalidEndpoint,
    ServiceUnavailable,
)
import voluptuous as vol

from .const import CONF_SITE_ID, CONF_SITEKEY, DOMAIN, REQUEST_TIMEOUT

SITEKEY_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_SITE_ID): TextSelector(),
        vol.Required(CONF_SITEKEY): SITEKEY_SELECTOR,
    }
)

STEP_REAUTH_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_SITEKEY): SITEKEY_SELECTOR,
    }
)


class ClickyConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Clicky Web Analytics."""

    VERSION = 1

    async def _async_validate_credentials(
        self, site_id: str, sitekey: str
    ) -> dict[str, str]:
        """Check the credentials against the Clicky API, returning any errors."""
        client = ClickyClient(
            site_id=site_id,
            sitekey=sitekey,
            session=async_get_clientsession(self.hass),
        )
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                await client.visitors_online()
        except AuthenticationError:
            return {"base": "invalid_auth"}
        except (
            ConnectionError,
            InvalidEndpoint,
            ServiceUnavailable,
            ClientError,
            TimeoutError,
        ):
            return {"base": "cannot_connect"}
        except ClickyAPIError:
            return {"base": "api_error"}
        return {}

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step (website name and API credentials)."""
        errors: dict[str, str] = {}
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_SITE_ID])
            self._abort_if_unique_id_configured()

            errors = await self._async_validate_credentials(
                user_input[CONF_SITE_ID], user_input[CONF_SITEKEY]
            )
            if not errors:
                return self.async_create_entry(
                    title=user_input[CONF_SITE_ID], data=user_input
                )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start reauthentication after the API rejected the stored sitekey."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a new sitekey, validate it, and update the config entry."""
        reauth_entry = self._get_reauth_entry()
        site_id = reauth_entry.data[CONF_SITE_ID]
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = await self._async_validate_credentials(
                site_id, user_input[CONF_SITEKEY]
            )
            if not errors:
                return self.async_update_reload_and_abort(
                    reauth_entry,
                    data_updates={CONF_SITEKEY: user_input[CONF_SITEKEY]},
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=STEP_REAUTH_DATA_SCHEMA,
            description_placeholders={"site_id": site_id},
            errors=errors,
        )
