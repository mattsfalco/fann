/**
 * FANN Biobed Control Unit: custom Lovelace card
 * Bundled with the FANNconfig Home Assistant integration
 */

const CARD_VERSION = "1.1.0";

const SLEEP_HOLD_MS = 3000;

const RUN_MODES = ["Standard", "Day", "Night", "Service", "Manual"];

// Texts around the unit. The display and the printed label stay in English, like on the unit.
// Letters outside ASCII are written as \u escapes, so the file reads the same in any encoding.
const CARD_STRINGS = {
  en: {
    wifiLed: "Wi-Fi connection",
    statusLed: "Operating status",
    alarmLed: "Alarm",
    previous: "Previous run schedule",
    next: "Next run schedule",
    sleepHold: "Hold 3 seconds to turn sleep mode on or off",
    runSchedule: "Run schedule",
    alarmSound: "Alarm sound",
    delayStart: "Delay start",
    operatingState: "Operating state",
    awake: "Active (Awake)",
    asleep: "Sleep Mode (Zzz)",
    drawer: "Configuration & Limits",
    timeZone: "Time zone",
    runtimeLimit: "Runtime limit",
    minPower: "Min power limit",
    maxPower: "Max power limit",
    advancedMode: "Advanced mode",
    unavailable: "Unavailable",
    noDevice: "No FANNconfig device selected. Edit this card to choose your device.",
    alarm: "ALARM",
    syncing: "SYNCING...",
    sleeping: "SLEEP (ZZZ)",
    device: "FANN Device",
    noDevices: "No FANNconfig devices found",
    cardTitle: "Card Title (optional)",
    showControls: "Show settings & schedule dropdowns below control unit",
    description: "Interactive FANN Biobed 5 Control Unit card with live LEDs, LCD display, and settings.",
  },
  sv: {
    wifiLed: "WiFi-anslutning",
    statusLed: "Driftstatus",
    alarmLed: "Larm",
    previous: "F\u00f6reg\u00e5ende driftschema",
    next: "N\u00e4sta driftschema",
    sleepHold: "H\u00e5ll in i 3 sekunder f\u00f6r att sl\u00e5 p\u00e5 eller av vilol\u00e4get",
    runSchedule: "Driftschema",
    alarmSound: "Larmljud",
    delayStart: "F\u00f6rdr\u00f6jd start",
    operatingState: "Driftl\u00e4ge",
    awake: "Aktiv",
    asleep: "Vilol\u00e4ge (Zzz)",
    drawer: "Inst\u00e4llningar och gr\u00e4nser",
    timeZone: "Tidszon",
    runtimeLimit: "G\u00e5ngtidsgr\u00e4ns",
    minPower: "L\u00e4gsta effektgr\u00e4ns",
    maxPower: "H\u00f6gsta effektgr\u00e4ns",
    advancedMode: "Avancerat l\u00e4ge",
    unavailable: "Ej tillg\u00e4nglig",
    noDevice: "Ingen FANNconfig-enhet vald. Redigera kortet f\u00f6r att v\u00e4lja din styrenhet.",
    alarm: "LARM",
    syncing: "SYNKAR...",
    sleeping: "VILOL\u00c4GE (ZZZ)",
    device: "FANN-enhet",
    noDevices: "Inga FANNconfig-enheter hittades",
    cardTitle: "Kortets rubrik (valfritt)",
    showControls: "Visa inst\u00e4llningar och driftschema under styrenheten",
    description: "Interaktivt kort f\u00f6r styrenheten till FANN Biob\u00e4dd 5, med lampor, display och inst\u00e4llningar.",
  },
  nb: {
    wifiLed: "WiFi-tilkobling",
    statusLed: "Driftsstatus",
    alarmLed: "Alarm",
    previous: "Forrige driftsprogram",
    next: "Neste driftsprogram",
    sleepHold: "Hold inne i 3 sekunder for \u00e5 sl\u00e5 hvilemodus av eller p\u00e5",
    runSchedule: "Driftsprogram",
    alarmSound: "Alarmlyd",
    delayStart: "Forsinket start",
    operatingState: "Driftsmodus",
    awake: "Aktiv",
    asleep: "Hvilemodus (Zzz)",
    drawer: "Innstillinger og grenser",
    timeZone: "Tidssone",
    runtimeLimit: "Driftstidsgrense",
    minPower: "Laveste effektgrense",
    maxPower: "H\u00f8yeste effektgrense",
    advancedMode: "Avansert modus",
    unavailable: "Utilgjengelig",
    noDevice: "Ingen FANNconfig-enhet valgt. Rediger kortet for \u00e5 velge styreenheten din.",
    alarm: "ALARM",
    syncing: "SYNKRONISERER...",
    sleeping: "HVILEMODUS (ZZZ)",
    device: "FANN-enhet",
    noDevices: "Fant ingen FANNconfig-enheter",
    cardTitle: "Korttittel (valgfritt)",
    showControls: "Vis innstillinger og driftsprogram under styreenheten",
    description: "Interaktivt kort for styreenheten til FANN Biobed 5, med lamper, display og innstillinger.",
  },
};

// Nynorsk falls back to Bokmal, every other language to English.
function cardLanguage(code) {
  const base = String(code || "").toLowerCase().split(/[-_]/)[0];
  const language = base === "nn" || base === "no" ? "nb" : base;
  return CARD_STRINGS[language] ? language : "en";
}

const hassLanguage = (hass) =>
  cardLanguage(hass && ((hass.locale && hass.locale.language) || hass.language));

// The entities of the integration, by the translation key they have in any language.
const ENTITY_KEYS = {
  "binary_sensor.warning": "warning",
  "binary_sensor.changes_pending": "changes_pending",
  "sensor.connection_status": "connection_status",
  "sensor.status_info": "status_info",
  "sensor.active_run_schedule": "active_run_schedule",
  "sensor.wifi_network": "wifi_network",
  "switch.sleep_mode": "sleep_mode",
  "select.run_schedule": "run_schedule",
  "select.sound": "sound",
  "select.delay_start": "delay_start",
  "select.advanced_mode": "advanced_mode",
  "select.min_limit": "min_limit",
  "select.max_limit": "max_limit",
  "select.runtime_limit": "runtime_limit",
  "select.time_zone": "time_zone",
};

// The display is a 16-column dot matrix. Each character is five columns of eight
// dots, one byte per column, with the top dot in the lowest bit.
const LCD_COLUMNS = 16;
const LCD_TURN_MS = 4000;
const LCD_FONT = {
  " ": "0000000000", "!": "00005f0000", '"': "0007000700", "#": "147f147f14",
  "$": "242a7f2a12", "%": "2313086462", "&": "3649562050", "'": "0005030000",
  "(": "001c224100", ")": "0041221c00", "*": "2a1c7f1c2a", "+": "08083e0808",
  ",": "0050300000", "-": "0808080808", ".": "0060600000", "/": "2010080402",
  "0": "3e5149453e", "1": "00427f4000", "2": "4261514946", "3": "2141454b31",
  "4": "1814127f10", "5": "2745454539", "6": "3c4a494930", "7": "0171090503",
  "8": "3649494936", "9": "064949291e", ":": "0036360000", ";": "0056360000",
  "<": "0814224100", "=": "1414141414", ">": "0041221408", "?": "0201510906",
  "@": "324979413e", "[": "007f414100", "\\": "0204081020", "]": "0041417f00",
  "^": "0402010204", "_": "4040404040", "`": "0001020400", "{": "0008364100",
  "|": "00007f0000", "}": "0041360800", "~": "0804081008",
  A: "7e1111117e", B: "7f49494936", C: "3e41414122", D: "7f4141221c",
  E: "7f49494941", F: "7f09090901", G: "3e4149497a", H: "7f0808087f",
  I: "00417f4100", J: "2040413f01", K: "7f08142241", L: "7f40404040",
  M: "7f020c027f", N: "7f0408107f", O: "3e4141413e", P: "7f09090906",
  Q: "3e4151215e", R: "7f09192946", S: "4649494931", T: "01017f0101",
  U: "3f4040403f", V: "1f2040201f", W: "3f4038403f", X: "6314081463",
  Y: "0708700807", Z: "6151494543",
  a: "2054545478", b: "7f48444438", c: "3844444420", d: "384444487f",
  e: "3854545418", f: "087e090102", g: "0c5252523e", h: "7f08040478",
  i: "00447d4000", j: "2040443d00", k: "7f10284400", l: "00417f4000",
  m: "7c04180478", n: "7c08040478", o: "3844444438", p: "7c14141408",
  q: "081414187c", r: "7c08040408", s: "4854545420", t: "043f444020",
  u: "3c4040207c", v: "1c2040201c", w: "3c4030403c", x: "4428102844",
  y: "0c5050503c", z: "4464544c44",
  "\u00e5": "2054555478", "\u00e4": "2055545578", "\u00f6": "3845444538",
  "\u00c5": "7814151478", "\u00c4": "7915141579", "\u00d6": "3d4242423d",
};

function lcdCenter(text) {
  const left = Math.floor((LCD_COLUMNS - text.length) / 2);
  return text.padStart(text.length + left).padEnd(LCD_COLUMNS);
}

function lcdWrap(text) {
  const rows = [""];
  for (let word of text.split(/\s+/)) {
    const row = rows[rows.length - 1];
    if (row && row.length + 1 + word.length <= LCD_COLUMNS) {
      rows[rows.length - 1] = `${row} ${word}`;
      continue;
    }
    if (row) rows.push("");
    while (word.length > LCD_COLUMNS) {
      rows[rows.length - 1] = word.slice(0, LCD_COLUMNS);
      rows.push("");
      word = word.slice(LCD_COLUMNS);
    }
    rows[rows.length - 1] = word;
  }
  return rows.map(lcdCenter);
}

function lcdPaths(rows) {
  let cells = "";
  let dots = "";
  rows.forEach((row, y) => {
    for (let x = 0; x < LCD_COLUMNS; x++) {
      const left = 3 + x * 6;
      const top = 3 + y * 9;
      cells += `M${left} ${top}h5v8h-5z`;
      const glyph = LCD_FONT[row[x]] || LCD_FONT["?"];
      for (let col = 0; col < 5; col++) {
        const bits = parseInt(glyph.substr(col * 2, 2), 16);
        for (let bit = 0; bit < 8; bit++) {
          if (bits & (1 << bit)) dots += `M${left + col} ${top + bit}h.9v.9h-.9z`;
        }
      }
    }
  });
  return { cells, dots, width: LCD_COLUMNS * 6 + 5, height: rows.length * 9 + 5 };
}

const SCREW = `
  <svg class="screw" viewBox="0 0 24 24" aria-hidden="true">
    <circle cx="12" cy="12" r="11.5" fill="#8f8e8b"/>
    <circle cx="12" cy="12.4" r="10" fill="#34332f"/>
    <circle cx="12" cy="12.2" r="8" fill="#b9b8b4"/>
    <circle cx="11.2" cy="11" r="5.4" fill="#d9d8d5"/>
    <path d="M7.2 9.4 L10.6 10.6 L11.8 7 L13.6 7.6 L12.4 11.2 L16.8 12.8 L16.2 14.6 L11.8 13 L10.6 16.8 L8.8 16.2 L10 12.4 L6.6 11.2 Z" fill="#4b4a47"/>
  </svg>`;

// The integration names a device "FANN <model> (<name on the site>)".
function siteName(deviceName) {
  const match = /^FANN[^(]*\((.*)\)$/.exec(deviceName || "");
  return match ? match[1] : deviceName;
}

const HTML_ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const escapeHtml = (text) => String(text).replace(/[&<>"']/g, (char) => HTML_ESCAPES[char]);

class FannConfigCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._hass = null;
    this._showSettings = false;
    this._rendered = false;
    this._holdTimer = null;
    this._lcdTimer = null;
    this._lcdTurn = 0;
    this._lcdTop = [];
    this._lcdBottom = [];
  }

  static getConfigElement() {
    return document.createElement("fannconfig-card-editor");
  }

  static getStubConfig(hass) {
    // Auto-select first FANNconfig device if available
    if (hass && hass.devices) {
      const fannDevice = Object.values(hass.devices).find(
        (d) =>
          (d.manufacturer && d.manufacturer.toLowerCase().includes("fann")) ||
          (d.identifiers &&
            d.identifiers.some((pair) => Array.isArray(pair) && pair[0] === "fannconfig"))
      );
      if (fannDevice) {
        return { device_id: fannDevice.id, title: "" };
      }
    }
    return { device_id: "", title: "" };
  }

  setConfig(config) {
    if (!config) {
      throw new Error("Invalid configuration");
    }
    this._config = {
      device_id: config.device_id || "",
      title: config.title || "",
      show_controls: config.show_controls !== false,
    };
    if (this._rendered) {
      this._updateView();
    }
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._rendered || this._language !== hassLanguage(hass)) {
      this._renderBase();
      this._rendered = true;
    }
    this._updateView();
  }

  connectedCallback() {
    if (this._lcdTimer) return;
    this._lcdTimer = setInterval(() => {
      this._lcdTurn += 1;
      this._renderLcd();
    }, LCD_TURN_MS);
  }

  disconnectedCallback() {
    this._cancelHold();
    clearInterval(this._lcdTimer);
    this._lcdTimer = null;
  }

  getCardSize() {
    return this._config.show_controls ? 14 : 10;
  }

  _resolveDeviceAndEntities() {
    if (!this._hass) return { device: null, entities: {} };

    const devices = this._hass.devices || {};
    const entityRegistry = this._hass.entities || {};

    let targetDevice = null;
    if (this._config.device_id && devices[this._config.device_id]) {
      targetDevice = devices[this._config.device_id];
    } else {
      targetDevice = Object.values(devices).find(
        (d) =>
          (d.manufacturer && d.manufacturer.toLowerCase().includes("fann")) ||
          (d.identifiers &&
            d.identifiers.some((pair) => Array.isArray(pair) && pair[0] === "fannconfig"))
      );
    }

    const mapped = {};
    if (targetDevice) {
      for (const [entityId, reg] of Object.entries(entityRegistry)) {
        if (reg.device_id !== targetDevice.id) continue;
        const stateObj = this._hass.states[entityId];
        if (!stateObj) continue;

        // The translation key stays the same in every language, the entity ID does not.
        const byKey = reg.translation_key && ENTITY_KEYS[`${entityId.split(".")[0]}.${reg.translation_key}`];
        if (byKey) {
          mapped[byKey] = stateObj;
          continue;
        }

        // Entities from before the translations: match the end of the entity ID.
        if (entityId.startsWith("binary_sensor.")) {
          if (entityId.endsWith("_warning") || stateObj.attributes.device_class === "problem") {
            mapped.warning = stateObj;
          } else if (
            entityId.endsWith("_changes_pending") ||
            stateObj.attributes.device_class === "update"
          ) {
            mapped.changes_pending = stateObj;
          }
        } else if (entityId.startsWith("sensor.")) {
          if (entityId.endsWith("_connection_status")) {
            mapped.connection_status = stateObj;
          } else if (entityId.endsWith("_status_info")) {
            mapped.status_info = stateObj;
          } else if (entityId.endsWith("_active_run_schedule")) {
            mapped.active_run_schedule = stateObj;
          } else if (entityId.endsWith("_wifi_network")) {
            mapped.wifi_network = stateObj;
          }
        } else if (entityId.startsWith("switch.")) {
          if (entityId.endsWith("_sleep_mode")) {
            mapped.sleep_mode = stateObj;
          }
        } else if (entityId.startsWith("select.")) {
          if (entityId.endsWith("_run_schedule")) mapped.run_schedule = stateObj;
          else if (entityId.endsWith("_sound")) mapped.sound = stateObj;
          else if (entityId.endsWith("_delay_start")) mapped.delay_start = stateObj;
          else if (entityId.endsWith("_advanced_mode")) mapped.advanced_mode = stateObj;
          else if (entityId.endsWith("_min_limit")) mapped.min_limit = stateObj;
          else if (entityId.endsWith("_max_limit")) mapped.max_limit = stateObj;
          else if (entityId.endsWith("_runtime_limit")) mapped.runtime_limit = stateObj;
          else if (entityId.endsWith("_time_zone")) mapped.time_zone = stateObj;
        }
      }
    }

    return { device: targetDevice, entities: mapped };
  }

  _callService(domain, service, data) {
    if (!this._hass) return;
    this._hass.callService(domain, service, data);
  }

  _cycleRunSchedule(delta) {
    const { entities } = this._resolveDeviceAndEntities();
    const sel = entities.run_schedule;
    if (!sel) return;
    const options = sel.attributes.options || RUN_MODES;
    const idx = options.indexOf(sel.state);
    const nextIdx = idx === -1 ? 0 : (idx + delta + options.length) % options.length;
    this._callService("select", "select_option", {
      entity_id: sel.entity_id,
      option: options[nextIdx],
    });
  }

  _toggleSleepMode() {
    const { entities } = this._resolveDeviceAndEntities();
    const sw = entities.sleep_mode;
    if (!sw) return;
    this._callService("switch", "toggle", {
      entity_id: sw.entity_id,
    });
  }

  _startHold() {
    const button = this.shadowRoot.getElementById("btn-sleep");
    if (button.disabled || this._holdTimer) return;
    button.classList.add("holding");
    this._holdTimer = setTimeout(() => {
      this._cancelHold();
      this._toggleSleepMode();
    }, SLEEP_HOLD_MS);
  }

  _cancelHold() {
    if (!this._holdTimer) return;
    clearTimeout(this._holdTimer);
    this._holdTimer = null;
    this.shadowRoot.getElementById("btn-sleep").classList.remove("holding");
  }

  // Like on the real unit, sleep takes a hold, so an accidental tap does nothing.
  _bindSleepButton(button) {
    button.addEventListener("pointerdown", (ev) => {
      if (ev.button === 0) this._startHold();
    });
    button.addEventListener("keydown", (ev) => {
      if ((ev.key === " " || ev.key === "Enter") && !ev.repeat) this._startHold();
    });
    for (const type of ["pointerup", "pointerleave", "pointercancel", "keyup", "blur"]) {
      button.addEventListener(type, () => this._cancelHold());
    }
    // A long touch would open the browser menu and end the hold.
    button.addEventListener("contextmenu", (ev) => ev.preventDefault());
  }

  _renderBase() {
    this._language = hassLanguage(this._hass);
    const text = (key) => escapeHtml(CARD_STRINGS[this._language][key]);
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          font-family: var(--paper-font-body1_-_font-family, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif);
        }
        ha-card {
          padding: 16px;
          overflow: hidden;
          background: var(--ha-card-background, var(--card-background-color, #fff));
          color: var(--primary-text-color);
        }
        .header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-bottom: 14px;
        }
        .header-title {
          font-size: 16px;
          font-weight: 600;
          letter-spacing: 0.2px;
        }
        .header-badge {
          font-size: 11px;
          font-weight: 600;
          padding: 3px 8px;
          border-radius: 12px;
          background: var(--secondary-background-color, rgba(127,127,127,0.14));
          color: var(--secondary-text-color);
        }
        .header-badge.syncing {
          background: rgba(245, 158, 11, 0.18);
          color: #d97706;
        }
        .header-badge.alarm {
          background: rgba(239, 68, 68, 0.18);
          color: #dc2626;
        }

        /* Control unit */
        .unit-wrap {
          container-type: inline-size;
        }
        @container (max-width: 270px) {
          .unit {
            zoom: 0.78;
          }
        }
        @container (max-width: 215px) {
          .unit {
            zoom: 0.6;
          }
        }
        .unit {
          --ink: #1d1e20;
          --plastic: #e9e8e5;
          max-width: 310px;
          margin: 4px auto 18px;
          color: var(--ink);
          font-family: "Helvetica Neue", Roboto, Arial, sans-serif;
          filter: drop-shadow(0 6px 9px rgba(0, 0, 0, 0.28));
        }
        .cap {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 8px;
          padding: 0 8px;
          border: 1px solid #c4c3bf;
          background: var(--plastic);
        }
        .cap-top {
          height: 46px;
          padding-bottom: 11px;
          border-radius: 14px 14px 2px 2px;
          background: linear-gradient(180deg, #f6f5f3 0, var(--plastic) 10px, var(--plastic) 45px, #c9c8c5 46px, #bdbcb9 100%);
        }
        .cap-bottom {
          height: 44px;
          padding-top: 8px;
          border-radius: 2px 2px 14px 14px;
          background: linear-gradient(180deg, #f8f8f6 0, #f1f0ee 14px, var(--plastic) 16px, #dddcd9 100%);
        }
        .screw {
          flex: none;
          width: 24px;
          height: 24px;
        }
        .badge {
          display: flex;
          flex: 1;
          max-width: 190px;
          height: 28px;
          margin-top: 4px;
          border-radius: 7px;
          overflow: hidden;
          background: #0d0e10;
          color: #e6e7e8;
          box-shadow: 0 1px 2px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.45);
        }
        .badge-mark {
          flex: none;
          display: flex;
          align-items: center;
          justify-content: center;
          width: 38px;
          border-right: 2px solid #d5d8d8;
          background: linear-gradient(180deg, #2aa08e 0, #0c7a6b 45%, #0a6a5d 100%);
        }
        .badge-mark svg {
          height: 19px;
        }
        .badge-text {
          flex: 1;
          align-self: center;
          text-align: center;
          font-size: 14px;
          letter-spacing: 0.2px;
          white-space: nowrap;
        }
        .body {
          margin: 0 4px;
          padding: 4px 8px 0;
          background: linear-gradient(90deg, #cfcecb 0, #efeeec 3px, #d8d7d4 7px, #d8d7d4 calc(100% - 7px), #efeeec calc(100% - 3px), #c6c5c2 100%);
        }
        .faceplate {
          display: grid;
          grid-template-columns: 58px minmax(0, 1fr);
          column-gap: 8px;
          padding: 24px 8px 54px 12px;
          background: linear-gradient(160deg, #e9e7e2 0%, #e0ded8 100%);
          border: 1px solid #b9b8b4;
          border-bottom-color: #f4f3f1;
        }

        /* Lights */
        .leds {
          display: flex;
          flex-direction: column;
          gap: 12px;
        }
        .led-item {
          display: flex;
          align-items: center;
          gap: 9px;
          height: 26px;
        }
        .led-icon {
          flex: none;
          width: 26px;
          height: 26px;
        }
        .led-dot {
          flex: none;
          width: 13px;
          height: 13px;
          border-radius: 50%;
          background: #a9b4bf;
          box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.25);
        }
        .led-dot.blue-on {
          background: radial-gradient(circle, #d8f4ff 0 18%, #27a3ff 48%, #0a35f5 100%);
          box-shadow: 0 0 4px 2px #1c46ff, 0 0 13px 5px rgba(40, 80, 255, 0.5);
        }
        .led-dot.green-on {
          background: radial-gradient(circle, #efffe6 0 18%, #4cf02c 50%, #12c400 100%);
          box-shadow: 0 0 4px 2px #35e01a, 0 0 13px 5px rgba(60, 225, 30, 0.5);
        }
        .led-dot.red-on {
          background: radial-gradient(circle, #fff0ec 0 18%, #ff4530 50%, #e00c00 100%);
          box-shadow: 0 0 4px 2px #f5200e, 0 0 13px 5px rgba(245, 40, 20, 0.5);
        }
        .led-dot.blink-green {
          color: #35e01a;
          animation: led-blink 1.4s infinite steps(1);
        }
        .led-dot.blink-red {
          color: #f5200e;
          animation: led-blink 1.4s infinite steps(1);
        }
        @keyframes led-blink {
          0% { background: currentColor; box-shadow: 0 0 4px 2px currentColor; }
          50% { background: #a9b4bf; box-shadow: none; }
        }
        @media (prefers-reduced-motion: reduce) {
          .led-dot.blink-green,
          .led-dot.blink-red {
            animation: none;
            background: currentColor;
          }
        }

        /* Display */
        .panel {
          padding-top: 20px;
        }
        .lcd {
          display: block;
          width: 100%;
          background: #3f97ff;
          box-shadow: 0 0 5px rgba(63, 151, 255, 0.55);
        }
        .lcd-cells {
          fill: #64b0ff;
        }
        .lcd-dots {
          fill: #08247a;
        }
        .lcd.sleeping {
          background: #3b6496;
          box-shadow: none;
        }
        .lcd.sleeping .lcd-cells {
          fill: #486f9f;
        }
        .lcd.sleeping .lcd-dots {
          fill: #061638;
        }

        /* Label */
        .label {
          margin-top: 20px;
          padding: 9px 11px 10px;
          border-radius: 4px;
          background: #f9f9f8;
          box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.1), 0 1px 2px rgba(0, 0, 0, 0.15);
          font-size: 12px;
          line-height: 1.25;
        }
        .label-site {
          text-align: center;
        }
        .label-site strong {
          display: block;
          font-size: 15px;
          font-weight: 400;
        }
        .label-ids {
          display: flex;
          flex-wrap: wrap;
          justify-content: space-between;
          gap: 4px 8px;
          margin: 7px 0 0;
        }
        .label-ids div {
          min-width: 0;
        }
        .label-ids dt {
          margin: 0;
        }
        .label-ids dd {
          margin: 1px 0 0;
          font-size: 21px;
          line-height: 1.15;
          overflow-wrap: anywhere;
        }

        /* Buttons */
        .keys {
          grid-column: 1 / -1;
          display: grid;
          grid-template-columns: repeat(3, 1fr);
          justify-items: center;
          row-gap: 10px;
          margin: 34px 4px 0 0;
        }
        .hw-btn {
          width: 46px;
          height: 46px;
          padding: 0;
          border: 3px solid var(--ink);
          border-radius: 50%;
          background: transparent;
          color: inherit;
          cursor: pointer;
          -webkit-tap-highlight-color: transparent;
        }
        .hw-btn svg {
          display: block;
          margin: auto;
        }
        .hw-btn:hover {
          background: rgba(255, 255, 255, 0.45);
        }
        .hw-btn:active {
          background: rgba(0, 0, 0, 0.12);
        }
        .hw-btn:focus-visible {
          outline: 3px solid #1c6dff;
          outline-offset: 2px;
        }
        .hw-btn:disabled {
          opacity: 0.4;
          cursor: not-allowed;
        }
        #btn-sleep {
          position: relative;
          touch-action: none;
          user-select: none;
          -webkit-user-select: none;
          -webkit-touch-callout: none;
        }
        #btn-sleep::before {
          content: "";
          position: absolute;
          inset: 0;
          border-radius: 50%;
          background: rgba(12, 122, 107, 0.55);
          transform: scale(0);
        }
        #btn-sleep.holding::before {
          transform: scale(1);
          transition: transform ${SLEEP_HOLD_MS}ms linear;
        }
        #btn-sleep svg {
          position: relative;
        }
        .key-bracket {
          grid-column: 1 / 3;
          display: flex;
          align-items: flex-end;
          gap: 7px;
          font-size: 17px;
          line-height: 1;
        }
        .key-bracket::before,
        .key-bracket::after {
          content: "";
          width: 20px;
          height: 19px;
          margin-bottom: 6px;
          border: solid var(--ink);
          border-width: 0 0 3px 3px;
        }
        .key-bracket::after {
          border-width: 0 3px 3px 0;
        }
        .key-sleep {
          display: flex;
          align-items: center;
          gap: 6px;
          font-size: 17px;
          line-height: 1;
        }

        /* Quick Controls & Settings Drawer */
        .controls-section {
          border-top: 1px solid var(--divider-color, rgba(127, 127, 127, 0.2));
          padding-top: 12px;
          display: flex;
          flex-direction: column;
          gap: 10px;
        }
        .control-grid {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 10px;
        }
        .field {
          display: flex;
          flex-direction: column;
          gap: 4px;
        }
        .field label {
          font-size: 11px;
          font-weight: 600;
          color: var(--secondary-text-color);
        }
        .field select {
          width: 100%;
          padding: 7px 8px;
          border-radius: 8px;
          border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.35));
          background: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
          color: var(--primary-text-color);
          font-size: 13px;
          font-family: inherit;
          cursor: pointer;
        }
        .drawer-toggle {
          background: none;
          border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.28));
          color: var(--primary-text-color);
          border-radius: 8px;
          padding: 6px 10px;
          font-size: 12px;
          font-weight: 600;
          cursor: pointer;
          display: flex;
          align-items: center;
          justify-content: space-between;
          width: 100%;
        }
        .drawer-toggle:hover {
          background: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
        }
        .drawer-arrow {
          width: 7px;
          height: 7px;
          margin: -4px 4px 0 0;
          border: solid currentColor;
          border-width: 0 2px 2px 0;
          transform: rotate(45deg);
        }
        .drawer-arrow.open {
          margin-top: 4px;
          transform: rotate(225deg);
        }
        .advanced-box {
          display: none;
          flex-direction: column;
          gap: 10px;
          padding-top: 4px;
        }
        .advanced-box.open {
          display: flex;
        }
        .empty-state {
          padding: 16px;
          text-align: center;
          color: var(--secondary-text-color);
          font-size: 13px;
        }
      </style>

      <ha-card>
        <div class="header">
          <div class="header-title" id="card-title">FANN Biobed Control Unit</div>
          <div class="header-badge" id="header-badge"></div>
        </div>

        <div id="empty-state" class="empty-state" style="display:none;">
          ${text("noDevice")}
        </div>

        <div id="main-content">
          <div class="unit-wrap"><div class="unit">
            <div class="cap cap-top">
              ${SCREW}
              <div class="badge">
                <span class="badge-mark">
                  <svg viewBox="62 34 132 188" fill="#ffffff" aria-hidden="true">
                    <path d="M128 34 C128 34 62 108 62 156 A66 66 0 0 0 194 156 C194 108 128 34 128 34 Z"/>
                    <g fill="none" stroke="#0c7a6b" stroke-width="14" stroke-linecap="round">
                      <path d="M92 148 A51 51 0 0 1 164 148"/>
                      <path d="M108 168 A28 28 0 0 1 148 168"/>
                    </g>
                    <circle cx="128" cy="189" r="10" fill="#0c7a6b"/>
                  </svg>
                </span>
                <span class="badge-text">biobed control unit</span>
              </div>
              ${SCREW}
            </div>

            <div class="body">
              <div class="faceplate">
                <div class="leds">
                  <div class="led-item" title="${text("wifiLed")}">
                    <svg class="led-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" aria-hidden="true">
                      <path d="M1.6 8.6 A14.5 14.5 0 0 1 22.4 8.6"/>
                      <path d="M4.9 12.2 A10 10 0 0 1 19.1 12.2"/>
                      <path d="M8.1 15.6 A5.5 5.5 0 0 1 15.9 15.6"/>
                      <circle cx="12" cy="20" r="2.2" fill="currentColor" stroke="none"/>
                    </svg>
                    <span class="led-dot" id="led-wifi"></span>
                  </div>
                  <div class="led-item" title="${text("statusLed")}">
                    <svg class="led-icon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                      <path d="M1.2 12.6 L4.6 11.2 L10.4 18.2 L22.2 0.8 L23.4 1.6 L11 23 Z"/>
                    </svg>
                    <span class="led-dot" id="led-status"></span>
                  </div>
                  <div class="led-item" title="${text("alarmLed")}">
                    <svg class="led-icon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                      <path d="M9.2 1 H14.8 L13.2 17 H10.8 Z"/>
                      <circle cx="12" cy="21.2" r="1.8"/>
                    </svg>
                    <span class="led-dot" id="led-alarm"></span>
                  </div>
                </div>

                <div class="panel">
                  <svg class="lcd" id="lcd" role="img">
                    <path class="lcd-cells" id="lcd-cells"/>
                    <path class="lcd-dots" id="lcd-dots"/>
                  </svg>
                  <div class="label">
                    <div class="label-site">Log in to configure<strong>www.fannconfig.se</strong></div>
                    <dl class="label-ids">
                      <div><dt id="label-id-type"></dt><dd id="label-id"></dd></div>
                      <div><dt>Model:</dt><dd id="label-model"></dd></div>
                    </dl>
                  </div>
                </div>

                <div class="keys">
                  <button class="hw-btn" id="btn-prev" type="button" title="${text("previous")}" aria-label="${text("previous")}">
                    <svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                      <path d="M17 4 V20 L3.5 12 Z"/>
                    </svg>
                  </button>
                  <button class="hw-btn" id="btn-next" type="button" title="${text("next")}" aria-label="${text("next")}">
                    <svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                      <path d="M7 4 V20 L20.5 12 Z"/>
                    </svg>
                  </button>
                  <button class="hw-btn" id="btn-sleep" type="button" title="${text("sleepHold")}" aria-label="${text("sleepHold")}">
                    <svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                      <path d="M12 2.8 L21.2 12 L12 21.2 L2.8 12 Z"/>
                    </svg>
                  </button>
                  <div class="key-bracket">MODE</div>
                  <div class="key-sleep">
                    3s
                    <svg width="25" height="25" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true">
                      <path d="M7 4.2 A9.4 9.4 0 1 0 17 4.2"/>
                      <path d="M12 1.8 V11"/>
                    </svg>
                  </div>
                </div>
              </div>
            </div>

            <div class="cap cap-bottom">
              ${SCREW}
              ${SCREW}
            </div>
          </div></div>

          <div class="controls-section" id="controls-section">
            <div class="control-grid">
              <div class="field">
                <label for="sel-run-schedule">${text("runSchedule")}</label>
                <select id="sel-run-schedule"></select>
              </div>
              <div class="field">
                <label for="sel-sound">${text("alarmSound")}</label>
                <select id="sel-sound"></select>
              </div>
              <div class="field">
                <label for="sel-delay-start">${text("delayStart")}</label>
                <select id="sel-delay-start"></select>
              </div>
              <div class="field">
                <label for="sel-sleep">${text("operatingState")}</label>
                <select id="sel-sleep">
                  <option value="off">${text("awake")}</option>
                  <option value="on">${text("asleep")}</option>
                </select>
              </div>
            </div>

            <button class="drawer-toggle" id="btn-drawer" type="button">
              <span>${text("drawer")}</span>
              <span class="drawer-arrow" id="drawer-arrow"></span>
            </button>

            <div class="advanced-box" id="advanced-box">
              <div class="control-grid">
                <div class="field">
                  <label for="sel-time-zone">${text("timeZone")}</label>
                  <select id="sel-time-zone"></select>
                </div>
                <div class="field">
                  <label for="sel-runtime-limit">${text("runtimeLimit")}</label>
                  <select id="sel-runtime-limit"></select>
                </div>
                <div class="field">
                  <label for="sel-min-limit">${text("minPower")}</label>
                  <select id="sel-min-limit"></select>
                </div>
                <div class="field">
                  <label for="sel-max-limit">${text("maxPower")}</label>
                  <select id="sel-max-limit"></select>
                </div>
                <div class="field">
                  <label for="sel-advanced-mode">${text("advancedMode")}</label>
                  <select id="sel-advanced-mode"></select>
                </div>
              </div>
            </div>
          </div>
        </div>
      </ha-card>
    `;

    const root = this.shadowRoot;
    root.getElementById("btn-prev").addEventListener("click", () => this._cycleRunSchedule(-1));
    root.getElementById("btn-next").addEventListener("click", () => this._cycleRunSchedule(1));
    this._bindSleepButton(root.getElementById("btn-sleep"));

    // A new render, after a change of language, keeps the settings open or closed.
    const showSettings = () => {
      root.getElementById("advanced-box").classList.toggle("open", this._showSettings);
      root.getElementById("drawer-arrow").classList.toggle("open", this._showSettings);
    };
    showSettings();
    root.getElementById("btn-drawer").addEventListener("click", () => {
      this._showSettings = !this._showSettings;
      showSettings();
    });

    const bindSelect = (domId, entityKey) => {
      root.getElementById(domId).addEventListener("change", (ev) => {
        const { entities } = this._resolveDeviceAndEntities();
        const ent = entities[entityKey];
        if (!ent) return;
        this._callService("select", "select_option", {
          entity_id: ent.entity_id,
          option: ev.target.value,
        });
      });
    };

    bindSelect("sel-run-schedule", "run_schedule");
    bindSelect("sel-sound", "sound");
    bindSelect("sel-delay-start", "delay_start");
    bindSelect("sel-time-zone", "time_zone");
    bindSelect("sel-runtime-limit", "runtime_limit");
    bindSelect("sel-min-limit", "min_limit");
    bindSelect("sel-max-limit", "max_limit");
    bindSelect("sel-advanced-mode", "advanced_mode");

    root.getElementById("sel-sleep").addEventListener("change", (ev) => {
      const { entities } = this._resolveDeviceAndEntities();
      const sw = entities.sleep_mode;
      if (!sw) return;
      const service = ev.target.value === "on" ? "turn_on" : "turn_off";
      this._callService("switch", service, { entity_id: sw.entity_id });
    });
  }

  _populateSelect(domId, entityState) {
    const sel = this.shadowRoot.getElementById(domId);
    if (!sel) return;
    if (!entityState) {
      sel.disabled = true;
      sel.innerHTML = `<option>${escapeHtml(CARD_STRINGS[this._language].unavailable)}</option>`;
      return;
    }
    sel.disabled = entityState.state === "unavailable";
    const options = entityState.attributes.options || [];
    const current = entityState.state;

    // Only rebuild options if changed to avoid interrupting active focus
    const existing = Array.from(sel.options).map((o) => o.value);
    if (existing.length !== options.length || existing.some((v, i) => v !== options[i])) {
      sel.innerHTML = options
        .map((opt) => `<option value="${escapeHtml(opt)}">${escapeHtml(opt)}</option>`)
        .join("");
    }
    if (options.includes(current)) {
      sel.value = current;
    }
  }

  _renderLcd() {
    if (!this._lcdBottom.length) return;
    const root = this.shadowRoot;
    const rows = [...this._lcdTop, this._lcdBottom[this._lcdTurn % this._lcdBottom.length]];
    const { cells, dots, width, height } = lcdPaths(rows);
    const lcd = root.getElementById("lcd");
    lcd.setAttribute("viewBox", `0 0 ${width} ${height}`);
    lcd.setAttribute("aria-label", rows.join("\n"));
    root.getElementById("lcd-cells").setAttribute("d", cells);
    root.getElementById("lcd-dots").setAttribute("d", dots);
  }

  _updateView() {
    if (!this._hass || !this._rendered) return;
    const root = this.shadowRoot;
    const { device, entities } = this._resolveDeviceAndEntities();

    const emptyEl = root.getElementById("empty-state");
    const mainEl = root.getElementById("main-content");
    if (!device) {
      emptyEl.style.display = "block";
      mainEl.style.display = "none";
      return;
    }
    emptyEl.style.display = "none";
    mainEl.style.display = "block";

    // Title
    const titleEl = root.getElementById("card-title");
    titleEl.textContent =
      this._config.title || device.name_by_user || device.name || "FANN Biobed Control Unit";

    // States
    const isConnected =
      entities.connection_status &&
      entities.connection_status.state &&
      entities.connection_status.state.toLowerCase().startsWith("connected");
    const isSleeping = entities.sleep_mode && entities.sleep_mode.state === "on";
    const isWarning = entities.warning && entities.warning.state === "on";
    const isPending = entities.changes_pending && entities.changes_pending.state === "on";

    const statusText = entities.status_info ? entities.status_info.state : "Status OK";
    const activeSchedule =
      (entities.active_run_schedule && entities.active_run_schedule.state) ||
      (entities.run_schedule && entities.run_schedule.state) ||
      "Standard";
    const connText = entities.connection_status ? entities.connection_status.state : "Offline";

    // Header Badge
    const badgeEl = root.getElementById("header-badge");
    badgeEl.className = "header-badge";
    const strings = CARD_STRINGS[this._language];
    if (isWarning) {
      badgeEl.textContent = strings.alarm;
      badgeEl.classList.add("alarm");
    } else if (isPending) {
      badgeEl.textContent = strings.syncing;
      badgeEl.classList.add("syncing");
    } else if (isSleeping) {
      badgeEl.textContent = strings.sleeping;
    } else {
      badgeEl.textContent = connText;
    }

    // LEDs (matches FANN Biobed Control Unit manual behavior)
    const ledWifi = root.getElementById("led-wifi");
    const ledStatus = root.getElementById("led-status");
    const ledAlarm = root.getElementById("led-alarm");

    ledWifi.className = "led-dot" + (isConnected ? " blue-on" : "");

    ledStatus.className = "led-dot";
    ledAlarm.className = "led-dot";

    if (isWarning) {
      ledAlarm.classList.add("red-on");
      if (!isSleeping) ledStatus.classList.add("green-on");
    } else if (isSleeping) {
      // Manual p.2: In Sleep mode, green and red LEDs blink alternatingly/together
      ledStatus.classList.add("blink-green");
      ledAlarm.classList.add("blink-red");
    } else {
      ledStatus.classList.add("green-on");
    }

    // LCD Screen
    const network = entities.wifi_network ? entities.wifi_network.state : "";
    const hasNetwork = isConnected && network && !["unknown", "unavailable"].includes(network);
    this._lcdTop = lcdWrap(isSleeping ? "Sleep mode" : statusText);
    // Like the real unit, the bottom row takes turns.
    this._lcdBottom = [
      activeSchedule.slice(0, LCD_COLUMNS - 8).padEnd(LCD_COLUMNS - 7) +
        (isConnected ? "WiFi OK" : "Offline"),
      ...(hasNetwork ? lcdWrap(network) : []),
    ];
    root.getElementById("lcd").classList.toggle("sleeping", Boolean(isSleeping));
    this._renderLcd();

    // Label
    const [idType, id] = device.serial_number
      ? ["Serial:", device.serial_number]
      : ["Name:", device.name_by_user || siteName(device.name) || "-"];
    root.getElementById("label-id-type").textContent = idType;
    root.getElementById("label-id").textContent = id;
    root.getElementById("label-model").textContent = device.model || "-";

    // Hardware buttons
    const disableScheduleBtns = !entities.run_schedule || entities.run_schedule.state === "unavailable";
    root.getElementById("btn-prev").disabled = disableScheduleBtns;
    root.getElementById("btn-next").disabled = disableScheduleBtns;
    root.getElementById("btn-sleep").disabled =
      !entities.sleep_mode || entities.sleep_mode.state === "unavailable";

    // Controls section
    const controlsEl = root.getElementById("controls-section");
    controlsEl.style.display = this._config.show_controls ? "flex" : "none";

    this._populateSelect("sel-run-schedule", entities.run_schedule);
    this._populateSelect("sel-sound", entities.sound);
    this._populateSelect("sel-delay-start", entities.delay_start);
    this._populateSelect("sel-time-zone", entities.time_zone);
    this._populateSelect("sel-runtime-limit", entities.runtime_limit);
    this._populateSelect("sel-min-limit", entities.min_limit);
    this._populateSelect("sel-max-limit", entities.max_limit);
    this._populateSelect("sel-advanced-mode", entities.advanced_mode);

    const sleepSel = root.getElementById("sel-sleep");
    if (entities.sleep_mode) {
      sleepSel.disabled = entities.sleep_mode.state === "unavailable";
      sleepSel.value = entities.sleep_mode.state === "on" ? "on" : "off";
    } else {
      sleepSel.disabled = true;
    }
  }
}

class FannConfigCardEditor extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._hass = null;
  }

  setConfig(config) {
    this._config = { ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  _emitConfig(newConfig) {
    this._config = newConfig;
    this.dispatchEvent(
      new CustomEvent("config-changed", {
        detail: { config: this._config },
        bubbles: true,
        composed: true,
      })
    );
  }

  _render() {
    if (!this._hass) return;
    const devices = Object.values(this._hass.devices || {}).filter(
      (d) =>
        (d.manufacturer && d.manufacturer.toLowerCase().includes("fann")) ||
        (d.identifiers &&
          d.identifiers.some((pair) => Array.isArray(pair) && pair[0] === "fannconfig"))
    );

    const text = (key) => escapeHtml(CARD_STRINGS[hassLanguage(this._hass)][key]);
    const selectedDevice = this._config.device_id || (devices[0] ? devices[0].id : "");
    const titleVal = this._config.title || "";
    const showControls = this._config.show_controls !== false;

    this.shadowRoot.innerHTML = `
      <style>
        .editor {
          display: flex;
          flex-direction: column;
          gap: 14px;
          padding: 8px 0;
          font-family: inherit;
        }
        .row {
          display: flex;
          flex-direction: column;
          gap: 5px;
        }
        label {
          font-size: 12px;
          font-weight: 600;
          color: var(--secondary-text-color);
        }
        select, input[type="text"] {
          padding: 8px 10px;
          border-radius: 6px;
          border: 1px solid var(--divider-color, #ccc);
          background: var(--card-background-color, #fff);
          color: var(--primary-text-color);
          font-size: 14px;
        }
        .check-row {
          display: flex;
          align-items: center;
          gap: 8px;
          font-size: 14px;
        }
      </style>
      <div class="editor">
        <div class="row">
          <label>${text("device")}</label>
          <select id="ed-device">
            ${
              devices.length === 0
                ? `<option value="">${text("noDevices")}</option>`
                : devices
                    .map(
                      (d) =>
                        `<option value="${escapeHtml(d.id)}" ${
                          d.id === selectedDevice ? "selected" : ""
                        }>${escapeHtml(d.name_by_user || d.name || d.id)}</option>`
                    )
                    .join("")
            }
          </select>
        </div>

        <div class="row">
          <label>${text("cardTitle")}</label>
          <input id="ed-title" type="text" value="${escapeHtml(titleVal)}" placeholder="FANN Biobed Control Unit" />
        </div>

        <label class="check-row">
          <input id="ed-controls" type="checkbox" ${showControls ? "checked" : ""} />
          <span>${text("showControls")}</span>
        </label>
      </div>
    `;

    this.shadowRoot.getElementById("ed-device").addEventListener("change", (ev) => {
      this._emitConfig({ ...this._config, device_id: ev.target.value });
    });
    this.shadowRoot.getElementById("ed-title").addEventListener("input", (ev) => {
      this._emitConfig({ ...this._config, title: ev.target.value });
    });
    this.shadowRoot.getElementById("ed-controls").addEventListener("change", (ev) => {
      this._emitConfig({ ...this._config, show_controls: ev.target.checked });
    });
  }
}

customElements.define("fannconfig-card", FannConfigCard);
customElements.define("fannconfig-card-editor", FannConfigCardEditor);

window.customCards = window.customCards || [];
window.customCards.push({
  type: "fannconfig-card",
  name: "FANN Biobed Control Unit",
  description: CARD_STRINGS[
    cardLanguage(typeof document === "undefined" ? "" : document.documentElement.lang)
  ].description,
  preview: true,
});

console.info(
  `%c FANNCONFIG-CARD %c v${CARD_VERSION} `,
  "color: #ffffff; background: #0c7a6b; font-weight: 700;",
  "color: #0c7a6b; background: #e2e8f0; font-weight: 700;"
);
