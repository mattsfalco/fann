"""Test the Swedish and Norwegian translations of FANNconfig."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.fannconfig.const import DOMAIN, SERVICE_SET_HOURLY_SCHEDULE

from .conftest import DBID, USER_INPUT, mock_site
from .test_init import ENTITIES

TRANSLATIONS = (
    Path(__file__).parent.parent / "custom_components/fannconfig/translations"
)
LANGUAGES = ["sv", "nb"]
DEVICE = "FANN BB5 (B00000)"


def _load(language: str) -> dict[str, Any]:
    return json.loads((TRANSLATIONS / f"{language}.json").read_text(encoding="utf-8"))


def _flatten(tree: dict[str, Any], prefix: str = "") -> dict[str, str]:
    flat: dict[str, str] = {}
    for key, value in tree.items():
        if isinstance(value, dict):
            flat |= _flatten(value, f"{prefix}{key}.")
        else:
            flat[f"{prefix}{key}"] = value
    return flat


@pytest.mark.parametrize("language", LANGUAGES)
def test_translation_has_every_english_text(language: str) -> None:
    """Every text in English is translated, and nothing else."""
    assert _flatten(_load(language)).keys() == _flatten(_load("en")).keys()


@pytest.mark.parametrize("language", LANGUAGES)
def test_translation_keeps_the_placeholders(language: str) -> None:
    """A translation fills in the same values as the English text."""
    english = _flatten(_load("en"))
    for key, text in _flatten(_load(language)).items():
        assert set(re.findall(r"{\w+}", text)) == set(
            re.findall(r"{\w+}", english[key])
        ), key


@pytest.mark.parametrize("language", LANGUAGES)
def test_translation_is_not_english(language: str) -> None:
    """The entity names are really translated."""
    english = _flatten(_load("en"))
    same = [
        key
        for key, text in _flatten(_load(language)).items()
        if key.startswith("entity.") and text == english[key]
    ]
    assert same == []


@pytest.mark.parametrize(
    ("language", "names"),
    [
        (
            "en",
            {
                ("select", "run_schedule"): "Run schedule",
                ("switch", "sleep_mode"): "Sleep mode",
                ("sensor", "wifi_network"): "WiFi network",
                ("binary_sensor", "problem"): "Warning",
            },
        ),
        (
            "sv",
            {
                ("select", "run_schedule"): "Driftschema",
                ("switch", "sleep_mode"): "Viloläge",
                ("sensor", "wifi_network"): "WiFi-nätverk",
                ("binary_sensor", "problem"): "Varning",
            },
        ),
        (
            "nb",
            {
                ("select", "run_schedule"): "Driftsprogram",
                ("switch", "sleep_mode"): "Hvilemodus",
                ("sensor", "wifi_network"): "WiFi-nettverk",
                ("binary_sensor", "problem"): "Advarsel",
            },
        ),
    ],
)
async def test_entities_are_named_in_the_language_of_home_assistant(
    hass: HomeAssistant,
    fann_site: AiohttpClientMocker,
    language: str,
    names: dict[tuple[str, str], str],
) -> None:
    """Entity names follow the language that Home Assistant is set to."""
    hass.config.language = language
    config_entry = MockConfigEntry(
        domain=DOMAIN, data=USER_INPUT, unique_id="user@example.com"
    )
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    registry = er.async_get(hass)
    assert len(hass.states.async_entity_ids()) == len(ENTITIES)
    for (platform, key), name in names.items():
        entity_id = registry.async_get_entity_id(
            platform, DOMAIN, f"fannconfig_{DBID}_{key}"
        )
        friendly_name = hass.states.get(entity_id).attributes["friendly_name"]
        assert friendly_name == f"{DEVICE} {name}"
        assert registry.async_get(entity_id).translation_key is not None


async def test_entity_ids_stay_after_an_update(
    hass: HomeAssistant, fann_site: AiohttpClientMocker
) -> None:
    """Entities set up before the translations keep their entity IDs."""
    hass.config.language = "sv"
    config_entry = MockConfigEntry(
        domain=DOMAIN, data=USER_INPUT, unique_id="user@example.com"
    )
    config_entry.add_to_hass(hass)
    registry = er.async_get(hass)
    for entity_id in ENTITIES:
        platform, object_id = entity_id.split(".")
        key = object_id.removeprefix("fann_bb5_b00000_")
        registry.async_get_or_create(
            platform,
            DOMAIN,
            f"fannconfig_{DBID}_{'problem' if key == 'warning' else key}",
            suggested_object_id=object_id,
            config_entry=config_entry,
        )
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert sorted(hass.states.async_entity_ids()) == sorted(ENTITIES)
    assert (
        hass.states.get("select.fann_bb5_b00000_run_schedule").attributes[
            "friendly_name"
        ]
        == f"{DEVICE} Driftschema"
    )


@pytest.mark.parametrize(
    ("data", "key", "message"),
    [
        (
            {"hours": {"x": "on"}},
            "invalid_hour",
            "Hour x is not a whole number from 0 to 23",
        ),
        (
            {"hours": {"24": "on"}},
            "invalid_hour",
            "Hour 24 is not a whole number from 0 to 23",
        ),
        (
            {"hours": {"1": "sometimes"}},
            "invalid_duty_cycle",
            "sometimes is not a duty cycle for hour 1. Use off, 15m, 30m, 45m, or on",
        ),
        (
            {"dbid": "999", "hours": {"1": "on"}},
            "device_not_found",
            "No FANNconfig device has the ID 999",
        ),
    ],
)
async def test_action_errors_can_be_translated(
    hass: HomeAssistant, entry, data: dict[str, Any], key: str, message: str
) -> None:
    """Errors of the action carry a translation, shown in English here."""
    with pytest.raises(HomeAssistantError) as error:
        await hass.services.async_call(
            DOMAIN, SERVICE_SET_HOURLY_SCHEDULE, data, blocking=True
        )
    assert error.value.translation_domain == DOMAIN
    assert error.value.translation_key == key
    assert str(error.value) == message


async def test_failed_change_error_can_be_translated(
    hass: HomeAssistant, entry, aioclient_mock: AiohttpClientMocker
) -> None:
    """A change the site refuses names the device in a translatable error."""
    aioclient_mock.clear_requests()
    aioclient_mock.get("https://fannconfig.se/zzz.jsp", status=500)
    mock_site(aioclient_mock)
    with pytest.raises(HomeAssistantError) as error:
        await hass.services.async_call(
            "switch",
            "turn_on",
            {"entity_id": "switch.fann_bb5_b00000_sleep_mode"},
            blocking=True,
        )
    assert error.value.translation_domain == DOMAIN
    assert error.value.translation_key == "change_failed"
    assert str(error.value).startswith(f"Could not change {DEVICE}: ")
    assert "500" in str(error.value)


def test_every_error_has_a_text() -> None:
    """Each error the code raises has a text, and no text is left unused."""
    source = "\n".join(
        path.read_text(encoding="utf-8") for path in TRANSLATIONS.parent.glob("*.py")
    )
    raised = set(re.findall(r'_error\(\s*"(\w+)"', source)) | set(
        re.findall(r'translation_domain=DOMAIN,\s*translation_key="(\w+)"', source)
    )
    assert raised
    assert raised == set(_load("en")["exceptions"])
