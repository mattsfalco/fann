"""Test that FANNconfig only writes back the settings it read from the site."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.fannconfig.const import (
    DOMAIN,
    SERVICE_SET_HOURLY_SCHEDULE,
    SETTINGS_FIELD_ORDER,
)

from .conftest import DBID, USER_INPUT, mock_site, settings_page
from .test_init import ENTITIES

SOUND_OFF = (
    "select",
    "select_option",
    {"entity_id": "select.fann_bb5_b00000_sound", "option": "Off"},
)
HOUR_OFF = (
    DOMAIN,
    SERVICE_SET_HOURLY_SCHEDULE,
    {"dbid": DBID, "hours": {"10": "off"}},
)

# Values that differ from what the integration used to fill in
READ_VALUES = {
    "s38": "C",
    "s39": "H",
    "s59": "B",
    "s25": "E",
    "s24": "D",
    "s35": "C",
    "s34": "F",
    "s0": "D",
    "s10": "E",
    "s23": "B",
}


# A settings page saved from fannconfig.se, with the dbid and serial number of the tests
REAL_PAGE = (Path(__file__).parent / "fixtures" / "settings.html").read_text(
    encoding="utf-8"
)
REAL_VALUES = {
    "dbid": DBID,
    "ha": "null",
    "isSave": "true",
    "s38": "A",
    "s39": "J",
    "s54": "B",
    "s33": "A",
    "s55": "C",
    "s35": "A",
    "s59": "A",
    "s57": "A",
    "s24": "B",
    "s25": "I",
    "s26": "A",
    "s27": "A",
    "s28": "A",
    "s30": "C",
    "s29": "A",
    "s31": "C",
    "s32": "A",
    "s34": "F",
    **{
        f"s{hour}": "A" if 7 <= hour <= 9 or 15 <= hour <= 19 else "B"
        for hour in range(24)
    },
}


async def _setup(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, page: str):
    mock_site(aioclient_mock, settings=page)
    entry = MockConfigEntry(domain=DOMAIN, data=USER_INPUT)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _posts(site: AiohttpClientMocker) -> list[list[tuple[str, str]]]:
    return [
        data
        for method, url, data, _ in site.mock_calls
        if method.upper() == "POST" and url.path == "/settings.jsp"
    ]


@pytest.mark.parametrize(
    ("action", "changed"),
    [
        pytest.param(SOUND_OFF, {"s55": "C"}, id="select"),
        pytest.param(HOUR_OFF, {"s10": "A"}, id="hourly schedule"),
    ],
)
async def test_write_sends_back_what_was_read(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    action: tuple[str, str, dict[str, Any]],
    changed: dict[str, str],
) -> None:
    """Every setting but the changed one is posted as the site showed it."""
    await _setup(hass, aioclient_mock, settings_page(READ_VALUES))
    await hass.services.async_call(*action, blocking=True)

    [body] = _posts(aioclient_mock)
    expected = (
        dict.fromkeys(SETTINGS_FIELD_ORDER, "A")
        | {"dbid": DBID, "ha": "null", "isSave": "true", "s39": "J"}
        | READ_VALUES
        | changed
    )
    assert body == [(key, expected[key]) for key in SETTINGS_FIELD_ORDER]


@pytest.mark.parametrize(
    "page",
    [
        pytest.param(settings_page({"s38": None}), id="s38 left out"),
        pytest.param(settings_page({"s39": None}), id="s39 left out"),
        pytest.param(settings_page({"s38": None, "s39": None}), id="s38 and s39"),
        pytest.param(settings_page({"s57": None}), id="select left out"),
        pytest.param(settings_page({"s10": None}), id="hour left out"),
        pytest.param(settings_page(unselected={"s59"}), id="s59 not selected"),
        pytest.param(settings_page(unselected={"s25"}), id="s25 not selected"),
        pytest.param(
            settings_page({"s27": "B"}).replace('value="B" selected', "selected"),
            id="selected option without value",
        ),
    ],
)
@pytest.mark.parametrize(
    "action", [pytest.param(SOUND_OFF, id="select"), pytest.param(HOUR_OFF, id="hour")]
)
async def test_write_is_refused_when_a_setting_is_unknown(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    page: str,
    action: tuple[str, str, dict[str, Any]],
) -> None:
    """Nothing is posted when the site did not show every setting."""
    await _setup(hass, aioclient_mock, page)
    with pytest.raises(HomeAssistantError, match="nothing was saved"):
        await hass.services.async_call(*action, blocking=True)
    assert _posts(aioclient_mock) == []


async def test_error_names_the_unknown_settings(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The error says which settings the site did not show."""
    await _setup(hass, aioclient_mock, settings_page({"s38": None}, unselected={"s25"}))
    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(*SOUND_OFF, blocking=True)
    assert str(err.value) == (
        "Could not change FANN BB5 (B00000): fannconfig.se did not show the "
        "current value of s38, s25, so nothing was saved"
    )


async def test_real_settings_page(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The page of the site is read whole, and written back with one change."""
    await _setup(hass, aioclient_mock, REAL_PAGE)
    states = {
        "run_schedule": "Standard",
        "advanced_mode": "On",
        "sound": "Off",
        "delay_start": "NA",
        "min_limit": "100W",
        "max_limit": "NA",
        "runtime_limit": "4h",
        "time_zone": "Central",
    }
    for key, state in states.items():
        assert hass.states.get(f"select.fann_bb5_b00000_{key}").state == state

    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.fann_bb5_b00000_sound", "option": "Auto"},
        blocking=True,
    )
    [body] = _posts(aioclient_mock)
    assert body == [
        (key, "A" if key == "s55" else REAL_VALUES[key]) for key in SETTINGS_FIELD_ORDER
    ]


async def test_real_settings_page_with_runtime_limit_off(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The site shows Off as '<', which is read as Off."""
    page = REAL_PAGE.replace(
        '<option value="<" > Off', '<option value="<" selected > Off'
    ).replace('<option value="F" selected > 4h', '<option value="F" > 4h')
    await _setup(hass, aioclient_mock, page)
    assert hass.states.get("select.fann_bb5_b00000_runtime_limit").state == "Off"

    await hass.services.async_call(*HOUR_OFF, blocking=True)
    [body] = _posts(aioclient_mock)
    assert dict(body) == REAL_VALUES | {"s34": "A", "s10": "A"}


async def test_unknown_setting_is_shown_as_unknown(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A select without a selected option is not guessed, and the rest works."""
    await _setup(hass, aioclient_mock, settings_page(unselected={"s59", "s25"}))

    expected = ENTITIES | {
        "select.fann_bb5_b00000_advanced_mode": "unknown",
        "select.fann_bb5_b00000_max_limit": "unknown",
    }
    assert {e: hass.states.get(e).state for e in ENTITIES} == expected
