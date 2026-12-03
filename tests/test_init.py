"""Test setup, entities, the card, and the action of FANNconfig."""

from __future__ import annotations

import logging
from pathlib import Path
import threading
from unittest.mock import patch

import aiohttp
import pytest
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator

from custom_components.fannconfig.const import (
    DOMAIN,
    SERVICE_SET_HOURLY_SCHEDULE,
    SETTINGS_FIELD_ORDER,
)

from .conftest import (
    DBID,
    DEVICE_CARD,
    USER_INPUT,
    WIFI_STATUS,
    mock_site,
    wifi_response,
)

ENTITIES = {
    "binary_sensor.fann_bb5_b00000_warning": "off",
    "binary_sensor.fann_bb5_b00000_changes_pending": "off",
    "select.fann_bb5_b00000_run_schedule": "Standard",
    "select.fann_bb5_b00000_advanced_mode": "On",
    "select.fann_bb5_b00000_sound": "Auto",
    "select.fann_bb5_b00000_delay_start": "NA",
    "select.fann_bb5_b00000_min_limit": "NA",
    "select.fann_bb5_b00000_max_limit": "200W",
    "select.fann_bb5_b00000_runtime_limit": "Off",
    "select.fann_bb5_b00000_time_zone": "Western",
    "sensor.fann_bb5_b00000_connection_status": "Connected",
    "sensor.fann_bb5_b00000_status_info": "Status ok",
    "sensor.fann_bb5_b00000_active_run_schedule": "Standard",
    "sensor.fann_bb5_b00000_wifi_network": "HomeNet",
    "switch.fann_bb5_b00000_sleep_mode": "off",
}


def _last_post(site: AiohttpClientMocker) -> list[tuple[str, str]]:
    """Return the body of the last settings.jsp write."""
    return [
        data
        for method, url, data, _ in site.mock_calls
        if method.upper() == "POST" and url.path == "/settings.jsp"
    ][-1]


async def test_device_shows_what_the_site_reports(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The serial number and model on the card come from the site."""
    mock_site(
        aioclient_mock,
        DEVICE_CARD.replace("B00000", "C12345").replace("bb5.svg", "bb7.svg"),
    )
    entry = MockConfigEntry(domain=DOMAIN, data=USER_INPUT)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    [device] = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert (device.serial_number, device.model) == ("C12345", "BB7")


@pytest.mark.parametrize(
    ("nickname", "serial_number"),
    [
        ("B00000", "B00000"),
        ("E12345", "E12345"),
        ("e12345", "e12345"),
        ("Summer house", None),
        ("B000000", "B000000"),
        ("B1234567890", "B1234567890"),
        ("EM12345", "EM12345"),
        ("ETM123456", "ETM123456"),
        ("B0000", None),
        ("Cabin12345", None),
        ("B00000B", None),
        ("B00000 cabin", None),
        ("12345", None),
        ("", None),
    ],
)
async def test_a_given_name_is_not_a_serial_number(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    nickname: str,
    serial_number: str | None,
) -> None:
    """Users can name a device on the site, which hides its serial number."""
    mock_site(aioclient_mock, DEVICE_CARD.replace("B00000", nickname))
    entry = MockConfigEntry(domain=DOMAIN, data=USER_INPUT)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    [device] = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert device.serial_number == serial_number
    assert device.name == f"FANN BB5 ({nickname or DBID})"


async def test_renaming_a_device_removes_the_old_serial_number(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A name saved as serial number by an earlier version goes away."""
    mock_site(aioclient_mock, DEVICE_CARD.replace("B00000", "Cabin"))
    entry = MockConfigEntry(domain=DOMAIN, data=USER_INPUT)
    entry.add_to_hass(hass)
    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, DBID)},
        serial_number="Cabin",
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    [device] = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert device.serial_number is None


async def test_model_is_not_guessed(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Without a product picture the model is unknown and left out of the name."""
    mock_site(
        aioclient_mock,
        DEVICE_CARD.replace("<img alt='' src=\"static/img/bb5.svg\">", ""),
    )
    entry = MockConfigEntry(domain=DOMAIN, data=USER_INPUT)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    [device] = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert (device.model, device.name) == (None, "FANN (B00000)")


@pytest.mark.parametrize(
    "wifi",
    [
        pytest.param(
            {"text": wifi_response(WIFI_STATUS.replace("Connected", "Not connected"))},
            id="not connected",
        ),
        pytest.param(
            {"text": wifi_response(WIFI_STATUS.replace(" HomeNet", " "))}, id="no name"
        ),
        pytest.param({"text": wifi_response("")}, id="empty status"),
        pytest.param({"text": "[]"}, id="no status"),
        pytest.param({"text": '{"id": "wifiDynamic"}'}, id="other json"),
        pytest.param({"text": "<html>error</html>"}, id="no json"),
        pytest.param({"status": 500}, id="server error"),
        pytest.param({"exc": aiohttp.ClientError()}, id="no answer"),
        pytest.param({"exc": TimeoutError()}, id="timeout"),
    ],
)
async def test_unknown_wifi_network_breaks_nothing(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, wifi
) -> None:
    """Without a Wi-Fi network only that sensor is unknown."""
    mock_site(aioclient_mock, wifi=wifi)
    entry = MockConfigEntry(domain=DOMAIN, data=USER_INPUT)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    expected = ENTITIES | {"sensor.fann_bb5_b00000_wifi_network": "unknown"}
    for entity_id, state in expected.items():
        assert hass.states.get(entity_id).state == state


async def test_wifi_network_name_is_unescaped(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A name with special characters is shown as the user knows it."""
    status = WIFI_STATUS.replace("HomeNet", "Tom &amp; J\u00f6rgen 5 &lt; 6")
    mock_site(aioclient_mock, wifi={"text": wifi_response(status)})
    entry = MockConfigEntry(domain=DOMAIN, data=USER_INPUT)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get("sensor.fann_bb5_b00000_wifi_network")
    assert state.state == "Tom & J\u00f6rgen 5 < 6"


async def test_entities_and_unload(hass: HomeAssistant, entry) -> None:
    """Every entity is created with the expected state, and the entry unloads."""
    registry = er.async_get(hass)
    entity_ids = {
        item.entity_id
        for item in er.async_entries_for_config_entry(registry, entry.entry_id)
    }
    assert entity_ids == set(ENTITIES)
    for entity_id, state in ENTITIES.items():
        assert hass.states.get(entity_id).state == state

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED
    assert not hass.services.has_service(DOMAIN, SERVICE_SET_HOURLY_SCHEDULE)


async def test_select_writes_all_settings(
    hass: HomeAssistant, entry, fann_site: AiohttpClientMocker
) -> None:
    """Changing one setting posts the whole form, because the site overwrites it."""
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.fann_bb5_b00000_sound", "option": "Off"},
        blocking=True,
    )
    body = _last_post(fann_site)
    assert [key for key, _ in body] == SETTINGS_FIELD_ORDER
    values = dict(body)
    assert values["s55"] == "C"
    assert values["s34"] == "A"
    assert values["dbid"] == DBID


async def test_sleep_switch(
    hass: HomeAssistant, entry, fann_site: AiohttpClientMocker
) -> None:
    """The switch puts the device to sleep."""
    await hass.services.async_call(
        "switch",
        "turn_on",
        {"entity_id": "switch.fann_bb5_b00000_sleep_mode"},
        blocking=True,
    )
    assert any(
        url.path == "/zzz.jsp" and dict(url.query) == {"id": DBID, "state": "Z"}
        for _, url, _, _ in fann_site.mock_calls
    )


async def test_set_hourly_schedule(
    hass: HomeAssistant, entry, fann_site: AiohttpClientMocker
) -> None:
    """Only the given hours change."""
    await hass.services.async_call(
        DOMAIN,
        SERVICE_SET_HOURLY_SCHEDULE,
        {"dbid": DBID, "hours": {"0": "off", "10": "15m", "18": "on"}},
        blocking=True,
    )
    values = dict(_last_post(fann_site))
    assert (values["s0"], values["s10"], values["s18"]) == ("A", "B", "E")


@pytest.mark.parametrize("hours", [{"24": "on"}, {"x": "on"}, {"1": "sometimes"}])
async def test_set_hourly_schedule_rejects_bad_input(
    hass: HomeAssistant, entry, hours: dict[str, str]
) -> None:
    """Bad hours and duty cycles raise an error instead of being sent."""
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            DOMAIN, SERVICE_SET_HOURLY_SCHEDULE, {"hours": hours}, blocking=True
        )


async def test_card_is_served(
    hass: HomeAssistant, entry, hass_client: ClientSessionGenerator
) -> None:
    """The bundled card is available over HTTP."""
    client = await hass_client()
    response = await client.get("/fannconfig/fannconfig-card.js")
    assert response.status == 200
    assert "fannconfig-card" in await response.text()


async def test_card_is_loaded_by_the_frontend(hass: HomeAssistant, entry) -> None:
    """Dashboards find the card without a dashboard resource."""
    assert "/fannconfig/fannconfig-card.js" in hass.data[DATA_EXTRA_MODULE_URL].urls


async def test_dashboard_resources_are_left_alone(hass: HomeAssistant, entry) -> None:
    """The resources belong to the user."""
    resources = hass.data["lovelace"].resources
    await resources.async_get_info()
    assert resources.async_items() == []


async def test_setup_does_not_block_on_the_disk(
    hass: HomeAssistant, fann_site: AiohttpClientMocker
) -> None:
    """The card file is not looked at in the event loop."""
    looked_at = []
    real_is_file = Path.is_file

    def is_file(self: Path, *args, **kwargs) -> bool:
        if threading.get_ident() == hass.loop_thread_id:
            looked_at.append(self.name)
        return real_is_file(self, *args, **kwargs)

    entry = MockConfigEntry(domain=DOMAIN, data=USER_INPUT)
    entry.add_to_hass(hass)
    with patch.object(Path, "is_file", is_file):
        assert await hass.config_entries.async_setup(entry.entry_id)
    assert "fannconfig-card.js" not in looked_at


async def test_device_missing_from_the_site(
    hass: HomeAssistant,
    entry,
    aioclient_mock: AiohttpClientMocker,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Entities are unavailable while the site leaves out the device."""
    coordinator = hass.data[DOMAIN][entry.entry_id]

    aioclient_mock.clear_requests()
    mock_site(aioclient_mock, device_card="")
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert {hass.states.get(entity_id).state for entity_id in ENTITIES} == {
        "unavailable"
    }
    assert not [r for r in caplog.records if r.levelno >= logging.ERROR]

    aioclient_mock.clear_requests()
    mock_site(aioclient_mock)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert {e: hass.states.get(e).state for e in ENTITIES} == ENTITIES


@pytest.mark.parametrize(
    ("domain", "action", "entity_id", "data", "method", "path"),
    [
        ("switch", "turn_on", "switch.fann_bb5_b00000_sleep_mode", {}, "get", "zzz"),
        ("switch", "turn_off", "switch.fann_bb5_b00000_sleep_mode", {}, "get", "zzz"),
        (
            "select",
            "select_option",
            "select.fann_bb5_b00000_run_schedule",
            {"option": "Night"},
            "post",
            "settings",
        ),
    ],
)
async def test_failed_change_is_reported(
    hass: HomeAssistant,
    entry,
    aioclient_mock: AiohttpClientMocker,
    domain: str,
    action: str,
    entity_id: str,
    data: dict[str, str],
    method: str,
    path: str,
) -> None:
    """A change the site does not accept shows up as an error in Home Assistant."""
    aioclient_mock.clear_requests()
    getattr(aioclient_mock, method)(f"https://fannconfig.se/{path}.jsp", status=500)
    mock_site(aioclient_mock)
    with pytest.raises(HomeAssistantError, match="500"):
        await hass.services.async_call(
            domain, action, {"entity_id": entity_id, **data}, blocking=True
        )
