"""Test signing in again after the password changed, and the options flow."""

from __future__ import annotations

from datetime import timedelta

import pytest
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.fannconfig.const import BASE_URL, DOMAIN

from .conftest import LOGIN_PAGE, USER_INPUT, mock_site


@pytest.fixture
async def rejected_entry(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> MockConfigEntry:
    """Set up an entry with a password the site no longer accepts."""
    aioclient_mock.post(f"{BASE_URL}/login.jsp", text=LOGIN_PAGE)
    entry = MockConfigEntry(
        domain=DOMAIN, data=USER_INPUT, unique_id="user@example.com"
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    return entry


def _reauth_flow_id(hass: HomeAssistant) -> str:
    """Return the ID of the only flow, which has to ask for the password."""
    flows = hass.config_entries.flow.async_progress()
    assert [(flow["context"]["source"], flow["step_id"]) for flow in flows] == [
        (SOURCE_REAUTH, "reauth_confirm")
    ]
    return flows[0]["flow_id"]


async def test_new_password_recovers_entry(
    hass: HomeAssistant,
    rejected_entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """After a failed setup, a new password is saved and the entry loads."""
    flow_id = _reauth_flow_id(hass)
    aioclient_mock.clear_requests()
    mock_site(aioclient_mock)

    result = await hass.config_entries.flow.async_configure(flow_id, {"key": "new"})
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert rejected_entry.data == {**USER_INPUT, "key": "new"}
    assert rejected_entry.state is ConfigEntryState.LOADED


async def test_wrong_new_password_keeps_the_old_one(
    hass: HomeAssistant, rejected_entry: MockConfigEntry
) -> None:
    """A password the site rejects shows an error and is not saved."""
    result = await hass.config_entries.flow.async_configure(
        _reauth_flow_id(hass), {"key": "still wrong"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}
    assert rejected_entry.data == USER_INPUT


async def test_unreachable_site_is_not_a_wrong_password(
    hass: HomeAssistant,
    rejected_entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """When the site is down, the user is told that instead."""
    flow_id = _reauth_flow_id(hass)
    aioclient_mock.clear_requests()
    aioclient_mock.post(f"{BASE_URL}/login.jsp", status=500)
    result = await hass.config_entries.flow.async_configure(flow_id, {"key": "new"})
    assert result["errors"] == {"base": "cannot_connect"}


async def test_password_change_while_running(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A running entry asks for the password, and reloads only once with it."""
    aioclient_mock.clear_requests()
    aioclient_mock.post(f"{BASE_URL}/login.jsp", text=LOGIN_PAGE)
    aioclient_mock.get(f"{BASE_URL}/dynamic.jsp", text=LOGIN_PAGE)
    await hass.data[DOMAIN][entry.entry_id].async_refresh()
    await hass.async_block_till_done()
    flow_id = _reauth_flow_id(hass)

    aioclient_mock.clear_requests()
    mock_site(aioclient_mock)
    result = await hass.config_entries.flow.async_configure(flow_id, {"key": "new"})
    await hass.async_block_till_done()

    assert result["reason"] == "reauth_successful"
    assert entry.state is ConfigEntryState.LOADED
    assert "has an update listener" not in caplog.text


async def test_options_change_polling_interval(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """A new polling interval is used right away."""
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"scan_interval": 120}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    coordinator = hass.data[DOMAIN][entry.entry_id]
    assert coordinator.update_interval == timedelta(seconds=120)
