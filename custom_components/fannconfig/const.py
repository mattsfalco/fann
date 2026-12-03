"""Constants for the FANNconfig integration."""

from __future__ import annotations

DOMAIN = "fannconfig"
BASE_URL = "https://fannconfig.se"

CONF_SERIAL = "serial"
CONF_KEY = "key"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_SCAN_INTERVAL = 60
# Every update is one request plus two per device, so don't ask the site more often.
MIN_SCAN_INTERVAL = 60

ATTR_DBID = "dbid"
ATTR_HOURS = "hours"
SERVICE_SET_HOURLY_SCHEDULE = "set_hourly_schedule"

# Exact parameter order matching POST /settings.jsp
SETTINGS_FIELD_ORDER: list[str] = [
    "dbid",
    "ha",
    "isSave",
    "s38",
    "s39",
    "s54",
    "s33",
    "s55",
    "s35",
    "s59",
    "s57",
    "s24",
    "s25",
    "s26",
    "s27",
    "s28",
    "s30",
    "s29",
    "s31",
    "s32",
    "s34",
    *[f"s{h}" for h in range(24)],
]

RUN_SCHEDULE_MAP: dict[str, str] = {
    "A": "Standard",
    "B": "Day",
    "C": "Night",
    "D": "Service",
    "E": "Manual",
}
RUN_SCHEDULE_REV: dict[str, str] = {v: k for k, v in RUN_SCHEDULE_MAP.items()}

ADVANCED_MODE_MAP: dict[str, str] = {
    "A": "On",
    "B": "Off",
}
ADVANCED_MODE_REV: dict[str, str] = {v: k for k, v in ADVANCED_MODE_MAP.items()}

SOUND_MAP: dict[str, str] = {
    "A": "Auto",
    "B": "On",
    "C": "Off",
}
SOUND_REV: dict[str, str] = {v: k for k, v in SOUND_MAP.items()}

DELAY_START_MAP: dict[str, str] = {
    "A": "NA",
    "B": "No delay",
    "C": "24h",
    "D": "48h",
    "E": "72h",
    "F": "1 week",
}
DELAY_START_REV: dict[str, str] = {v: k for k, v in DELAY_START_MAP.items()}

TIME_ZONE_MAP: dict[str, str] = {
    "A": "Western",
    "B": "Central",
    "C": "Eastern",
    "D": "Manual",
}
TIME_ZONE_REV: dict[str, str] = {v: k for k, v in TIME_ZONE_MAP.items()}

MIN_LIMIT_MAP: dict[str, str] = {
    "A": "NA",
    "B": "100W",
    "C": "150W",
    "D": "200W",
    "E": "250W",
    "F": "300W",
}
MIN_LIMIT_REV: dict[str, str] = {v: k for k, v in MIN_LIMIT_MAP.items()}

MAX_LIMIT_MAP: dict[str, str] = {
    "A": "200W",
    "B": "250W",
    "C": "300W",
    "D": "350W",
    "E": "400W",
    "F": "425W",
    "G": "450W",
    "H": "500W",
    "I": "NA",
}
MAX_LIMIT_REV: dict[str, str] = {v: k for k, v in MAX_LIMIT_MAP.items()}

RUNTIME_LIMIT_MAP: dict[str, str] = {
    "A": "Off",
    "<": "Off",  # Raw HTML quirk on settings.jsp
    "B": "2h",
    "C": "2h30min",
    "D": "3h",
    "E": "3h30min",
    "F": "4h",
    "G": "5h",
}
RUNTIME_LIMIT_REV: dict[str, str] = {
    "Off": "A",
    "2h": "B",
    "2h30min": "C",
    "3h": "D",
    "3h30min": "E",
    "4h": "F",
    "5h": "G",
}

HOURLY_DUTY_MAP: dict[str, str] = {
    "A": "Off",
    "B": "15 min on 45 min off",
    "C": "30 min on 30 min off",
    "D": "45 min on 15 min off",
    "E": "On",
}

HOURLY_DUTY_ALIASES: dict[str, str] = {
    "a": "A",
    "off": "A",
    "0": "A",
    "b": "B",
    "15": "B",
    "15m": "B",
    "15 min on 45 min off": "B",
    "c": "C",
    "30": "C",
    "30m": "C",
    "30 min on 30 min off": "C",
    "d": "D",
    "45": "D",
    "45m": "D",
    "45 min on 15 min off": "D",
    "e": "E",
    "on": "E",
    "60": "E",
    "60m": "E",
}
