"""Test that the integration never asks fannconfig.se too often."""

from __future__ import annotations

from datetime import timedelta

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import InvalidData
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.fannconfig.const import DOMAIN

from .conftest import USER_INPUT


async def _setup(hass: HomeAssistant, data: dict, options: dict) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, data=USER_INPUT | data, options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.mark.parametrize("interval", [0, 1, 15, 59])
async def test_setup_rejects_a_short_interval(
    hass: HomeAssistant, fann_site: AiohttpClientMocker, interval: int
) -> None:
    """Nothing is sent to the site when the interval is too short."""
    flow = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    with pytest.raises(InvalidData):
        await hass.config_entries.flow.async_configure(
            flow["flow_id"], USER_INPUT | {"scan_interval": interval}
        )
    assert fann_site.call_count == 0


@pytest.mark.parametrize("interval", [0, 1, 15, 59])
async def test_options_reject_a_short_interval(
    hass: HomeAssistant, fann_site: AiohttpClientMocker, interval: int
) -> None:
    """The options can't go below the minimum either."""
    entry = await _setup(hass, {}, {})
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    with pytest.raises(InvalidData):
        await hass.config_entries.options.async_configure(
            flow["flow_id"], {"scan_interval": interval}
        )


@pytest.mark.parametrize(
    ("data", "options", "seconds"),
    [
        ({"scan_interval": 15}, {}, 60),
        ({}, {"scan_interval": 15}, 60),
        ({}, {"scan_interval": 60}, 60),
        ({}, {"scan_interval": 300}, 300),
        ({"scan_interval": 15}, {"scan_interval": 300}, 300),
    ],
)
async def test_a_saved_interval_is_never_below_the_minimum(
    hass: HomeAssistant,
    fann_site: AiohttpClientMocker,
    data: dict,
    options: dict,
    seconds: int,
) -> None:
    """A short interval saved by an earlier version is raised, others are kept."""
    entry = await _setup(hass, data, options)
    coordinator = hass.data[DOMAIN][entry.entry_id]
    assert coordinator.update_interval == timedelta(seconds=seconds)


async def test_options_offer_a_valid_interval_for_an_old_entry(
    hass: HomeAssistant, fann_site: AiohttpClientMocker
) -> None:
    """Saving the options unchanged works when the saved interval was too short."""
    entry = await _setup(hass, {}, {"scan_interval": 15})
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(flow["flow_id"], {})
    assert result["data"] == {"scan_interval": 60}


async def test_requests_per_update(
    hass: HomeAssistant, fann_site: AiohttpClientMocker
) -> None:
    """An old entry set to 15 seconds is quiet for a minute, then asks three times."""
    await _setup(hass, {}, {"scan_interval": 15})
    start = dt_util.utcnow()
    fann_site.mock_calls.clear()

    async_fire_time_changed(hass, start + timedelta(seconds=50))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(fann_site.mock_calls) == 0

    async_fire_time_changed(hass, start + timedelta(seconds=65))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert [url.path for _, url, _, _ in fann_site.mock_calls] == [
        "/dynamic.jsp",
        "/settings.jsp",
        "/dynamic.jsp",
    ]
