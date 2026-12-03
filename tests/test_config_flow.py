"""Test the FANNconfig config flow."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.fannconfig.const import BASE_URL, DOMAIN

from .conftest import LOGIN_PAGE, USER_INPUT


async def _submit(hass: HomeAssistant) -> dict:
    """Open the user step and submit the form."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    await hass.async_block_till_done()
    return result


async def test_user_flow(hass: HomeAssistant, fann_site: AiohttpClientMocker) -> None:
    """A valid login creates an entry."""
    result = await _submit(hass)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == USER_INPUT


async def test_invalid_auth(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Being sent back to the login page is an authentication error."""
    aioclient_mock.post(f"{BASE_URL}/login.jsp", text=LOGIN_PAGE)
    result = await _submit(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}


async def test_cannot_connect(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A server error is a connection error."""
    aioclient_mock.post(f"{BASE_URL}/login.jsp", status=500)
    result = await _submit(hass)
    assert result["errors"] == {"base": "cannot_connect"}


async def test_already_configured(hass: HomeAssistant, entry) -> None:
    """The same account can not be added twice."""
    result = await _submit(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
