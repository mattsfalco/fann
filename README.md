# FANNconfig for Home Assistant

Monitor and control FANN Wi-Fi wastewater controllers from Home Assistant, through your [fannconfig.se](https://fannconfig.se) account.

![The FANNconfig dashboard card in the light and dark theme of Home Assistant. On the left, the controller is running and the settings are open. On the right, it is in sleep mode.](https://raw.githubusercontent.com/mattsfalco/fann/main/docs/images/card.png)

*The dashboard card that comes with the integration, in the light and the dark theme. Left: running, with the settings open. Right: in sleep mode.*

Tested with the FANN BB5 WiFi controller. Other models that show up in your fannconfig.se account may work too. If yours does, or does not, please [open an issue](https://github.com/mattsfalco/fann/issues).

The controllers are made by FANN VA-teknik. Their manuals are on [fann.se](https://fann.se) in Sweden and [fann-norge.no](https://fann-norge.no) in Norway.

This is an unofficial integration. It is not made, endorsed, or supported by FANN VA-teknik. The FANN name belongs to its owner, and is only used to say which controllers this works with. It reads the fannconfig.se website, so a change to that site can break it.

## What you get

Every controller in your account becomes a device with these entities:

| Entity | Type | What it does |
| --- | --- | --- |
| Sleep mode | Switch | Put the controller to sleep, or wake it up |
| Run schedule | Select | Standard, Day, Night, Service, or Manual |
| Advanced mode | Select | On or Off |
| Sound | Select | Auto, On, or Off |
| Delay start | Select | NA, No delay, 24h, 48h, 72h, or 1 week |
| Min limit | Select | NA, or 100W to 300W |
| Max limit | Select | 200W to 500W, or NA |
| Runtime limit | Select | Off, or 2h to 5h |
| Time zone | Select | Western, Central, Eastern, or Manual |
| Connection status | Sensor | The connection status shown on fannconfig.se |
| Status info | Sensor | The status text shown on fannconfig.se |
| Active run schedule | Sensor | The run schedule the controller reports |
| WiFi network | Sensor | The name of the network the controller is connected to |
| Warning | Binary sensor | On when the controller has an active warning |
| Changes pending | Binary sensor | On while settings wait to reach the controller |

It also adds an action to change the hourly schedule, and a dashboard card.

The integration and the card follow the language of Home Assistant, and are available in English, Swedish, and Norwegian (Bokmål). Settings like Standard, Day, and Night stay in English, as on the display of the controller and on fannconfig.se.

<!-- ha-marketplace:exclude-start -->
## Installation

Needs Home Assistant 2026.11 or newer.

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=mattsfalco&repository=fann&category=integration)

1. In Home Assistant, open the **Marketplace**, and search for **FANNconfig**. Or select the badge above to go straight to it.
2. Download **FANNconfig**, and restart Home Assistant.

To install it by hand, copy `custom_components/fannconfig` to the `custom_components` folder in your Home Assistant configuration folder, and restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Set up

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fannconfig)

Or go to **Settings** > **Devices & services** > **Add integration**, and search for **FANNconfig**.

| Field | What to enter |
| --- | --- |
| Serial number or email | Your fannconfig.se email, or the serial number on the sticker of your controller |
| Key or password | Your fannconfig.se password, or the key on the sticker |
| Polling interval | How often to check fannconfig.se, in seconds. 60 is recommended, and the shortest allowed. 3600 at most |

You can change the polling interval later in the options of the integration. If your password changes, Home Assistant asks for the new one.

## Dashboard card

The integration comes with a card that looks like the control unit, with live LEDs, the display, and the settings, as in the picture at the top. Edit a dashboard, select **Add card**, and search for **FANN Biobed Control Unit**.

The buttons don't do the same as on the real unit: the arrows change the run schedule, and holding the diamond for 3 seconds turns sleep mode on or off.

```yaml
type: custom:fannconfig-card
device_id: ""          # optional, the first FANN device when empty
title: ""              # optional
show_controls: true    # optional, hide the settings with false
```

Home Assistant loads the card by itself, so there is no dashboard resource to add.

## Action: set hourly schedule

`fannconfig.set_hourly_schedule` changes the duty cycle of one or more hours, and leaves every other setting as it is. Use it to run less during hours with a high electricity price or a peak tariff.

| Field | Required | What it does |
| --- | --- | --- |
| `hours` | Yes | Hours from 0 to 23, each with a duty cycle |
| `dbid` | No | The ID of the controller on fannconfig.se. Without it, **every** controller is changed |

You find the ID in the address of the settings page of your controller on fannconfig.se, after `dbid=`.

| Duty cycle | Runs |
| --- | --- |
| `off` | Not at all |
| `15m` | 15 minutes on, 45 minutes off |
| `30m` | 30 minutes on, 30 minutes off |
| `45m` | 45 minutes on, 15 minutes off |
| `on` | All the time |

```yaml
action: fannconfig.set_hourly_schedule
data:
  dbid: "123456"
  hours:
    "0": "off"
    "10": "15m"
    "18": "off"
    "22": "30m"
```

## Good to know

- Settings are sent to fannconfig.se, and the controller picks them up the next time it checks in. Until then, **Changes pending** is on.
- fannconfig.se saves all settings of a controller at once. The integration reads the current settings right before every change, so it keeps what you set elsewhere.
- If fannconfig.se does not show the current value of a setting, the integration does not guess it: the setting shows as unknown, and changes are not sent, with an error that names the setting. This keeps a change from resetting other settings.
- How the site works is described in [docs/PROTOCOL.md](https://github.com/mattsfalco/fann/blob/main/docs/PROTOCOL.md).

## Remove

Remove the integration from **Settings** > **Devices & services**, and then remove it in the Marketplace. If you used the card, also remove it from your dashboards.
