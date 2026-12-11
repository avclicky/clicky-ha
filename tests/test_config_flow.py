"""Test the Clicky Web Analytics config flow."""

import asyncio
from typing import Any
from unittest.mock import AsyncMock, patch

from aiohttp import ClientError
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pyclicky import (
    AuthenticationError,
    ClickyAPIError,
    ConnectionError,
    InvalidEndpoint,
    ServiceUnavailable,
)
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.clicky.const import CONF_SITE_ID, CONF_SITEKEY, DOMAIN

from .const import TEST_SITE_ID, TEST_SITEKEY


async def test_form(hass: HomeAssistant, mock_setup_entry: AsyncMock) -> None:
    """Test that we get the form."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {}

    with patch("custom_components.clicky.config_flow.ClickyClient", autospec=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_SITE_ID: TEST_SITE_ID,
                CONF_SITEKEY: TEST_SITEKEY,
            },
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == TEST_SITE_ID
    assert result["result"].unique_id == TEST_SITE_ID
    assert result["data"] == {
        CONF_SITE_ID: TEST_SITE_ID,
        CONF_SITEKEY: TEST_SITEKEY,
    }
    assert len(mock_setup_entry.mock_calls) == 1


@pytest.mark.parametrize(
    ("side_effect", "expected_error"),
    [
        (AuthenticationError(), "invalid_auth"),
        (ConnectionError(), "cannot_connect"),
        (InvalidEndpoint(), "cannot_connect"),
        (ServiceUnavailable(), "cannot_connect"),
        (ClientError(), "cannot_connect"),
        (TimeoutError(), "cannot_connect"),
        (ClickyAPIError("Some API error"), "api_error"),
    ],
)
async def test_form_errors(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    side_effect: Exception,
    expected_error: str,
) -> None:
    """Test that errors are shown and the flow can recover."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    with patch(
        "custom_components.clicky.config_flow.ClickyClient", autospec=True
    ) as mock_lib:
        client = mock_lib.return_value
        client.visitors_online.side_effect = side_effect

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_SITE_ID: TEST_SITE_ID,
                CONF_SITEKEY: TEST_SITEKEY,
            },
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": expected_error}
    assert len(mock_setup_entry.mock_calls) == 0

    with patch("custom_components.clicky.config_flow.ClickyClient", autospec=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_SITE_ID: TEST_SITE_ID,
                CONF_SITEKEY: TEST_SITEKEY,
            },
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == TEST_SITE_ID
    assert result["result"].unique_id == TEST_SITE_ID
    assert result["data"] == {
        CONF_SITE_ID: TEST_SITE_ID,
        CONF_SITEKEY: TEST_SITEKEY,
    }
    assert len(mock_setup_entry.mock_calls) == 1


async def test_form_request_timeout(
    hass: HomeAssistant, mock_setup_entry: AsyncMock
) -> None:
    """Test that a hanging request times out and the flow can recover."""

    async def _hang(**kwargs: Any) -> None:
        await asyncio.Event().wait()

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    with (
        patch(
            "custom_components.clicky.config_flow.ClickyClient", autospec=True
        ) as mock_lib,
        patch("custom_components.clicky.config_flow.REQUEST_TIMEOUT", 0),
    ):
        mock_lib.return_value.visitors_online.side_effect = _hang

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_SITE_ID: TEST_SITE_ID,
                CONF_SITEKEY: TEST_SITEKEY,
            },
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}
    assert len(mock_setup_entry.mock_calls) == 0

    with patch("custom_components.clicky.config_flow.ClickyClient", autospec=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_SITE_ID: TEST_SITE_ID,
                CONF_SITEKEY: TEST_SITEKEY,
            },
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == TEST_SITE_ID
    assert result["result"].unique_id == TEST_SITE_ID
    assert result["data"] == {
        CONF_SITE_ID: TEST_SITE_ID,
        CONF_SITEKEY: TEST_SITEKEY,
    }
    assert len(mock_setup_entry.mock_calls) == 1


async def test_form_duplicate_site_id(hass: HomeAssistant) -> None:
    """Test that duplicate site IDs abort the config flow."""

    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=TEST_SITE_ID,
        data={
            CONF_SITE_ID: TEST_SITE_ID,
            CONF_SITEKEY: "different_sitekey",
        },
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_USER},
    )

    with patch("custom_components.clicky.config_flow.ClickyClient", autospec=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_SITE_ID: TEST_SITE_ID,
                CONF_SITEKEY: TEST_SITEKEY,
            },
        )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


NEW_SITEKEY = "fghij67890"


@pytest.fixture
def reauth_entry(hass: HomeAssistant) -> MockConfigEntry:
    """Add a config entry whose stored sitekey needs replacing."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=TEST_SITE_ID,
        data={
            CONF_SITE_ID: TEST_SITE_ID,
            CONF_SITEKEY: TEST_SITEKEY,
        },
    )
    entry.add_to_hass(hass)
    return entry


async def test_reauth(
    hass: HomeAssistant, mock_setup_entry: AsyncMock, reauth_entry: MockConfigEntry
) -> None:
    """Test that reauthentication stores the new sitekey and reloads the entry."""
    result = await reauth_entry.start_reauth_flow(hass)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"
    assert result["description_placeholders"]["site_id"] == TEST_SITE_ID
    assert result["errors"] == {}

    with patch(
        "custom_components.clicky.config_flow.ClickyClient", autospec=True
    ) as mock_lib:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_SITEKEY: NEW_SITEKEY}
        )
        await hass.async_block_till_done()

    mock_lib.assert_called_once()
    assert mock_lib.call_args.kwargs["site_id"] == TEST_SITE_ID
    assert mock_lib.call_args.kwargs["sitekey"] == NEW_SITEKEY

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert reauth_entry.data == {
        CONF_SITE_ID: TEST_SITE_ID,
        CONF_SITEKEY: NEW_SITEKEY,
    }
    assert len(mock_setup_entry.mock_calls) == 1


@pytest.mark.parametrize(
    ("side_effect", "expected_error"),
    [
        (AuthenticationError(), "invalid_auth"),
        (ConnectionError(), "cannot_connect"),
        (InvalidEndpoint(), "cannot_connect"),
        (ServiceUnavailable(), "cannot_connect"),
        (ClientError(), "cannot_connect"),
        (TimeoutError(), "cannot_connect"),
        (ClickyAPIError("Some API error"), "api_error"),
    ],
)
async def test_reauth_errors(
    hass: HomeAssistant,
    mock_setup_entry: AsyncMock,
    reauth_entry: MockConfigEntry,
    side_effect: Exception,
    expected_error: str,
) -> None:
    """Test that reauthentication errors are shown and the flow can recover."""
    result = await reauth_entry.start_reauth_flow(hass)

    with patch(
        "custom_components.clicky.config_flow.ClickyClient", autospec=True
    ) as mock_lib:
        mock_lib.return_value.visitors_online.side_effect = side_effect

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_SITEKEY: NEW_SITEKEY}
        )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"
    assert result["errors"] == {"base": expected_error}
    assert reauth_entry.data[CONF_SITEKEY] == TEST_SITEKEY

    with patch("custom_components.clicky.config_flow.ClickyClient", autospec=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_SITEKEY: NEW_SITEKEY}
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert reauth_entry.data[CONF_SITEKEY] == NEW_SITEKEY
