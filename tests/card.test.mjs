// Run with: node --test tests/card.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";

const CARD = new URL(
  "../custom_components/fannconfig/frontend/fannconfig-card.js",
  import.meta.url
);

// Just enough of the DOM for the card to render into.
class FakeElement {
  constructor() {
    this.children = new Map();
    this.style = {};
    this.options = [];
    this.attributes = {};
    this.className = "";
    this.listeners = {};
    const classes = new Set();
    this.classList = {
      add: (name) => classes.add(name),
      remove: (name) => classes.delete(name),
      toggle: (name, on) => (on ? classes.add(name) : classes.delete(name)),
      contains: (name) => classes.has(name),
    };
  }
  attachShadow() {
    this.shadowRoot = new FakeElement();
  }
  // Like in a browser, new markup replaces the elements inside.
  get innerHTML() {
    return this.html ?? "";
  }
  set innerHTML(html) {
    this.html = html;
    this.children = new Map();
  }
  getElementById(id) {
    if (!this.children.has(id)) this.children.set(id, new FakeElement());
    return this.children.get(id);
  }
  setAttribute(name, value) {
    this.attributes[name] = value;
  }
  addEventListener(type, listener) {
    (this.listeners[type] ??= []).push(listener);
  }
  fire(type, event = {}) {
    for (const listener of this.listeners[type] ?? []) {
      listener({ type, preventDefault() {}, ...event });
    }
  }
}

function renderCard({
  connection = "Connected",
  status = "Status ok",
  schedule = "Standard",
  sleep = "off",
  device = {},
  config = {},
  network,
  soundOptions,
  language,
  pageLanguage,
  warning,
  ids = {},
} = {}) {
  const registry = new Map();
  const timers = new Map();
  let now = 0;
  let nextTimer = 1;
  const context = vm.createContext({
    HTMLElement: FakeElement,
    console: { info() {} },
    customElements: { define: (name, cls) => registry.set(name, cls) },
    window: {},
    setTimeout: (fn, ms) => {
      timers.set(nextTimer, { fn, at: now + ms });
      return nextTimer++;
    },
    clearTimeout: (id) => timers.delete(id),
    setInterval: (fn, ms) => {
      timers.set(nextTimer, { fn, at: now + ms, every: ms });
      return nextTimer++;
    },
    clearInterval: (id) => timers.delete(id),
    ...(pageLanguage ? { document: { documentElement: { lang: pageLanguage } } } : {}),
  });
  vm.runInContext(readFileSync(CARD, "utf8"), context);

  const values = {
    "sensor.fann_bb5_b00000_connection_status": connection,
    "sensor.fann_bb5_b00000_status_info": status,
    "sensor.fann_bb5_b00000_active_run_schedule": schedule,
    "switch.fann_bb5_b00000_sleep_mode": sleep,
    ...(network === undefined ? {} : { "sensor.fann_bb5_b00000_wifi_network": network }),
    ...(warning === undefined ? {} : { "binary_sensor.fann_bb5_b00000_warning": warning }),
  };
  const entities = {};
  const states = {};
  for (const [englishId, state] of Object.entries(values)) {
    const [id, translationKey] = ids[englishId] ?? [englishId];
    entities[id] = { device_id: "dev", ...(translationKey ? { translation_key: translationKey } : {}) };
    states[id] = { entity_id: id, state, attributes: {} };
  }
  if (soundOptions) {
    const [id, translationKey] = ids["select.fann_bb5_b00000_sound"] ?? ["select.fann_bb5_b00000_sound"];
    entities[id] = { device_id: "dev", ...(translationKey ? { translation_key: translationKey } : {}) };
    states[id] = { entity_id: id, state: "Auto", attributes: { options: soundOptions } };
  }
  const rowsOf = (root) =>
    root.getElementById("lcd").attributes["aria-label"]?.split("\n");
  const card = new (registry.get("fannconfig-card"))();
  card.setConfig(config);
  const calls = [];
  const hass = {
    callService: (...args) => calls.push(args.slice(0, 2).join(".")),
    devices: { dev: { id: "dev", manufacturer: "FANN VA-teknik", ...device } },
    entities,
    states,
    ...(language ? { language, locale: { language } } : {}),
  };
  card.hass = hass;
  card.connectedCallback();
  const root = card.shadowRoot;
  return {
    registry,
    root,
    hass,
    context,
    rowsNow: () => rowsOf(root),
    timers: () => timers.size,
    calls,
    card,
    sleepButton: root.getElementById("btn-sleep"),
    wait(ms) {
      const end = now + ms;
      for (;;) {
        const due = [...timers].filter(([, t]) => t.at <= end).sort((a, b) => a[1].at - b[1].at);
        if (!due.length) break;
        const [id, timer] = due[0];
        now = timer.at;
        if (timer.every) timer.at += timer.every;
        else timers.delete(id);
        timer.fn();
      }
      now = end;
    },
    rows: rowsOf(root),
    dots: root.getElementById("lcd-dots").attributes.d,
    led: root.getElementById("led-wifi").className,
    idLabel: root.getElementById("label-id-type").textContent,
    id: root.getElementById("label-id").textContent,
    model: root.getElementById("label-model").textContent,
  };
}

for (const connection of ["Connected", "connected"]) {
  test(`"${connection}" shows the controller as online`, () => {
    const { rows, led } = renderCard({ connection });
    assert.deepEqual(rows, ["   Status ok    ", "Standard WiFi OK"]);
    assert.equal(led, "led-dot blue-on");
  });
}

for (const connection of ["Disconnected", "Not connected", "Unknown", "unavailable"]) {
  test(`"${connection}" shows the controller as offline`, () => {
    const { rows, led } = renderCard({ connection });
    assert.equal(rows[1], "Standard Offline");
    assert.equal(led, "led-dot");
  });
}

test("sleep mode replaces the status on the display", () => {
  assert.equal(renderCard({ sleep: "on" }).rows[0], "   Sleep mode   ");
});

test("a status longer than one row wraps and keeps every word", () => {
  const { rows } = renderCard({ status: "Pump current too high, check the pump" });
  assert.deepEqual(rows, [
    "Pump current too",
    "high, check the ",
    "      pump      ",
    "Standard WiFi OK",
  ]);
});

test("a word longer than one row is split and keeps every letter", () => {
  const { rows } = renderCard({ status: "Kommunikationsproblem" });
  assert.deepEqual(rows.slice(0, 2), ["Kommunikationspr", "     oblem      "]);
});

test("a long schedule name never pushes the connection off the display", () => {
  const { rows } = renderCard({ schedule: "Summer weekends" });
  assert.equal(rows[1], "Summer w WiFi OK");
});

test("every row is exactly 16 characters wide", () => {
  for (const status of ["", "x", "Changes pending", "a b c d e f g h i j k l m n o p q"]) {
    for (const row of renderCard({ status, schedule: "Day" }).rows) {
      assert.equal(row.length, 16, JSON.stringify(row));
    }
  }
});

test("different text draws different dots", () => {
  const a = renderCard({ status: "Status ok" }).dots;
  const b = renderCard({ status: "Warning" }).dots;
  assert.match(a, /^M/);
  assert.notEqual(a, b);
});

test("every letter, digit, and Swedish letter has its own shape", () => {
  const chars =
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789" +
    ".,:;!?%/+-=()\u00e5\u00e4\u00f6\u00c5\u00c4\u00d6";
  const shapes = new Map();
  for (const char of chars) {
    const { dots } = renderCard({ status: char });
    assert.ok(!shapes.has(dots), `${char} looks like ${shapes.get(dots)}`);
    shapes.set(dots, char);
  }
});

test("a character without a shape is drawn as a question mark", () => {
  const { dots } = renderCard({ status: "\u4e2d" });
  assert.match(dots, /^M/);
  assert.equal(dots, renderCard({ status: "?" }).dots);
});

test("the bottom row alternates with the Wi-Fi network", () => {
  const { rows, rowsNow, wait } = renderCard({ network: "HomeNet" });
  assert.deepEqual(rows, ["   Status ok    ", "Standard WiFi OK"]);
  wait(4000);
  assert.deepEqual(rowsNow(), ["   Status ok    ", "    HomeNet     "]);
  wait(4000);
  assert.deepEqual(rowsNow(), rows);
});

test("a long Wi-Fi network name takes more than one turn", () => {
  const { rowsNow, wait } = renderCard({ network: "Summer house upstairs" });
  const seen = [];
  for (let i = 0; i < 4; i++) {
    seen.push(rowsNow()[1]);
    assert.equal(rowsNow().length, 2);
    wait(4000);
  }
  assert.deepEqual(seen, [
    "Standard WiFi OK",
    "  Summer house  ",
    "    upstairs    ",
    "Standard WiFi OK",
  ]);
});

for (const network of [undefined, "unknown", "unavailable", ""]) {
  test(`the bottom row stays the same when the network is ${network}`, () => {
    const { rowsNow, wait } = renderCard({ network });
    wait(4000);
    assert.equal(rowsNow()[1], "Standard WiFi OK");
  });
}

test("an offline controller does not show a network", () => {
  const { rowsNow, wait } = renderCard({ network: "HomeNet", connection: "Disconnected" });
  wait(4000);
  assert.equal(rowsNow()[1], "Standard Offline");
});

test("the display stops changing when the card leaves the dashboard", () => {
  const { card, timers } = renderCard({ network: "HomeNet" });
  assert.equal(timers(), 1);
  card.disconnectedCallback();
  assert.equal(timers(), 0);
  card.connectedCallback();
  card.connectedCallback();
  assert.equal(timers(), 1);
});

test("a card without a device does not break when the display changes", () => {
  const { card, wait } = renderCard();
  card.hass = { devices: {}, entities: {}, states: {} };
  wait(8000);
});

test("the label shows the serial number and model", () => {
  const { idLabel, id, model } = renderCard({
    device: { serial_number: "B00000", model: "BB5", name: "FANN BB5 (B00000)" },
  });
  assert.deepEqual([idLabel, id, model], ["Serial:", "B00000", "BB5"]);
});

for (const [what, device, name] of [
  ["its name on the site", { name: "FANN BB5 (Cabin)" }, "Cabin"],
  ["a name with brackets", { name: "FANN BB5 (Cabin (old))" }, "Cabin (old)"],
  ["a name without a model", { name: "FANN (Cabin)" }, "Cabin"],
  ["its name in Home Assistant", { name: "FANN BB5 (Cabin)", name_by_user: "Sewage" }, "Sewage"],
  ["any other name", { name: "Something" }, "Something"],
  ["a dash when it has no name", {}, "-"],
]) {
  test(`without a serial number the label shows ${what}`, () => {
    const { idLabel, id } = renderCard({ device: { serial_number: null, ...device } });
    assert.deepEqual([idLabel, id], ["Name:", name]);
  });
}

test("the label shows a dash for an unknown model", () => {
  assert.equal(renderCard({ device: { model: null } }).model, "-");
});

const PRESSES = {
  touch: ["pointerdown", "pointerup", { button: 0 }],
  Space: ["keydown", "keyup", { key: " " }],
  Enter: ["keydown", "keyup", { key: "Enter" }],
};

for (const [name, [down, up, event]] of Object.entries(PRESSES)) {
  test(`holding sleep for 3 seconds toggles it once (${name})`, () => {
    const { calls, sleepButton, wait } = renderCard();
    sleepButton.fire(down, event);
    wait(2999);
    assert.deepEqual(calls, []);
    wait(1);
    assert.deepEqual(calls, ["switch.toggle"]);
    wait(10000);
    sleepButton.fire(up, event);
    assert.deepEqual(calls, ["switch.toggle"]);
  });

  test(`letting go of sleep early does nothing (${name})`, () => {
    const { calls, sleepButton, wait } = renderCard();
    sleepButton.fire(down, event);
    wait(2900);
    sleepButton.fire(up, event);
    sleepButton.fire("click");
    wait(10000);
    assert.deepEqual(calls, []);
  });
}

test("key repeat while holding sleep does not restart the 3 seconds", () => {
  const { calls, sleepButton, wait } = renderCard();
  sleepButton.fire("keydown", { key: " " });
  for (let i = 0; i < 6; i++) {
    wait(500);
    sleepButton.fire("keydown", { key: " ", repeat: true });
  }
  assert.deepEqual(calls, ["switch.toggle"]);
});

for (const type of ["pointerleave", "pointercancel", "blur"]) {
  test(`${type} cancels the hold`, () => {
    const { calls, sleepButton, wait } = renderCard();
    sleepButton.fire("pointerdown", { button: 0 });
    wait(1000);
    sleepButton.fire(type);
    wait(10000);
    assert.deepEqual(calls, []);
  });
}

test("a right click or another key never starts the hold", () => {
  const { calls, sleepButton, wait } = renderCard();
  sleepButton.fire("pointerdown", { button: 2 });
  sleepButton.fire("keydown", { key: "Tab" });
  wait(10000);
  assert.deepEqual(calls, []);
});

test("leaving the dashboard cancels the hold", () => {
  const { calls, card, sleepButton, wait } = renderCard();
  sleepButton.fire("pointerdown", { button: 0 });
  card.disconnectedCallback();
  wait(10000);
  assert.deepEqual(calls, []);
});

test("the button shows that it is being held", () => {
  const { sleepButton, wait } = renderCard();
  sleepButton.fire("pointerdown", { button: 0 });
  assert.equal(sleepButton.classList.contains("holding"), true);
  wait(3000);
  assert.equal(sleepButton.classList.contains("holding"), false);
});

// Symbols outside ASCII turn into garbage if the file is read in another encoding.
const MARKUP = '"><img src=x onerror=alert(1)>&\'';
const ESCAPED = "&quot;&gt;&lt;img src=x onerror=alert(1)&gt;&amp;&#39;";

function renderEditor({ config = {}, device = {}, language, devices }) {
  const { registry } = renderCard();
  const editor = new (registry.get("fannconfig-card-editor"))();
  editor.setConfig(config);
  editor.hass = {
    devices: devices ?? { dev: { id: "dev", manufacturer: "FANN VA-teknik", ...device } },
    ...(language ? { locale: { language } } : {}),
  };
  return editor.shadowRoot.innerHTML;
}

for (const [what, input] of Object.entries({
  "the title": { config: { title: MARKUP } },
  "a device name": { device: { name: MARKUP } },
  "a device name given by the user": { device: { name: "FANN", name_by_user: MARKUP } },
  "a device ID": { device: { id: MARKUP } },
})) {
  test(`${what} is shown as text in the editor`, () => {
    const html = renderEditor(input);
    assert.ok(!html.includes(MARKUP));
    assert.ok(html.includes(ESCAPED));
  });
}

test("the editor shows a normal title and device name", () => {
  const html = renderEditor({ config: { title: "Well" }, device: { name: "FANN BB5 (B00000)" } });
  assert.match(html, /value="Well"/);
  assert.match(html, /<option value="dev" selected>FANN BB5 \(B00000\)<\/option>/);
});

test("the options of a setting are shown as text", () => {
  const { root } = renderCard({ soundOptions: ["Auto", MARKUP] });
  const html = root.getElementById("sel-sound").innerHTML;
  assert.ok(html.includes('<option value="Auto">Auto</option>'));
  assert.ok(html.includes(`<option value="${ESCAPED}">${ESCAPED}</option>`));
});

test("the card file is plain ASCII", () => {
  const bad = readFileSync(CARD, "utf8").match(/[^\x00-\x7f]/g) ?? [];
  assert.deepEqual([...new Set(bad)], []);
});

// Swedish and Norwegian. The unit prints its display and label in English, so they stay.
const CARD_TEXT = {
  en: ['title="Wi-Fi connection"', ">Run schedule</label>", ">Configuration &amp; Limits<",
    'aria-label="Hold 3 seconds to turn sleep mode on or off"', ">Sleep Mode (Zzz)</option>"],
  sv: ['title="WiFi-anslutning"', ">Driftschema</label>", ">Inst\u00e4llningar och gr\u00e4nser<",
    'aria-label="H\u00e5ll in i 3 sekunder f\u00f6r att sl\u00e5 p\u00e5 eller av vilol\u00e4get"',
    ">Vilol\u00e4ge (Zzz)</option>"],
  nb: ['title="WiFi-tilkobling"', ">Driftsprogram</label>", ">Innstillinger og grenser<",
    'aria-label="Hold inne i 3 sekunder for \u00e5 sl\u00e5 hvilemodus av eller p\u00e5"',
    ">Hvilemodus (Zzz)</option>"],
};

for (const [language, expected] of Object.entries({
  en: "en", sv: "sv", nb: "nb", nn: "nb", "sv-FI": "sv", de: "en", undefined: "en",
})) {
  test(`the card in language ${language} is shown in ${expected}`, () => {
    const { root } = renderCard({ language: language === "undefined" ? undefined : language });
    for (const text of CARD_TEXT[expected]) assert.ok(root.innerHTML.includes(text), text);
  });
}

test("the display and the printed label stay in English like on the unit", () => {
  const { root, rows } = renderCard({ language: "sv", sleep: "on", device: { serial_number: "B00000" } });
  assert.deepEqual(rows, ["   Sleep mode   ", "Standard WiFi OK"]);
  assert.ok(root.innerHTML.includes("Log in to configure<strong>www.fannconfig.se</strong>"));
  assert.equal(root.getElementById("label-id-type").textContent, "Serial:");
});

test("the header shows the alarm in the language of the user", () => {
  const { root } = renderCard({ language: "sv", warning: "on" });
  assert.equal(root.getElementById("header-badge").textContent, "LARM");
});

test("the card follows a change of language", () => {
  const { root, card, hass } = renderCard({ language: "sv" });
  card.hass = { ...hass, language: "nb", locale: { language: "nb" } };
  for (const text of CARD_TEXT.nb) assert.ok(root.innerHTML.includes(text), text);
});

test("the editor is shown in the language of the user", () => {
  const html = renderEditor({ language: "sv" });
  assert.ok(html.includes("<label>FANN-enhet</label>"));
  assert.ok(html.includes("Kortets rubrik (valfritt)"));
  assert.ok(renderEditor({ language: "nb", devices: {} }).includes("Fant ingen FANNconfig-enheter"));
});

test("the card picker describes the card in the language of the page", () => {
  const sv = renderCard({ pageLanguage: "sv" }).context.window.customCards[0];
  assert.equal(sv.name, "FANN Biobed Control Unit");
  assert.match(sv.description, /^Interaktivt kort/);
  const en = renderCard().context.window.customCards[0];
  assert.match(en.description, /^Interactive FANN Biobed 5 Control Unit card/);
});

// Home Assistant names new entity IDs in Swedish or Norwegian when that is its language.
const SWEDISH_IDS = {
  "sensor.fann_bb5_b00000_connection_status": ["sensor.fann_bb5_b00000_anslutningsstatus", "connection_status"],
  "sensor.fann_bb5_b00000_status_info": ["sensor.fann_bb5_b00000_statusinformation", "status_info"],
  "sensor.fann_bb5_b00000_active_run_schedule": ["sensor.fann_bb5_b00000_aktivt_driftschema", "active_run_schedule"],
  "sensor.fann_bb5_b00000_wifi_network": ["sensor.fann_bb5_b00000_wifi_natverk", "wifi_network"],
  "switch.fann_bb5_b00000_sleep_mode": ["switch.fann_bb5_b00000_vilolage", "sleep_mode"],
  "binary_sensor.fann_bb5_b00000_warning": ["binary_sensor.fann_bb5_b00000_varning", "warning"],
  "select.fann_bb5_b00000_sound": ["select.fann_bb5_b00000_ljud", "sound"],
};

test("the card finds entities with Swedish entity IDs", () => {
  const { root, rows, led } = renderCard({
    ids: SWEDISH_IDS, language: "sv", schedule: "Night", network: "HomeNet",
    warning: "on", soundOptions: ["Auto", "On", "Off"],
  });
  assert.deepEqual(rows, ["   Status ok    ", "Night    WiFi OK"]);
  assert.equal(led, "led-dot blue-on");
  assert.equal(root.getElementById("header-badge").textContent, "LARM");
  assert.ok(root.getElementById("sel-sound").innerHTML.includes('<option value="Auto">Auto</option>'));
});

test("the card finds a sleeping unit with Swedish entity IDs", () => {
  const { rows } = renderCard({ ids: SWEDISH_IDS, sleep: "on" });
  assert.equal(rows[0], "   Sleep mode   ");
});

test("the settings stay open when the language changes", () => {
  const { root, card, hass } = renderCard({ language: "sv" });
  root.getElementById("btn-drawer").fire("click");
  card.hass = { ...hass, language: "nb", locale: { language: "nb" } };
  assert.ok(root.getElementById("advanced-box").classList.contains("open"));
  assert.ok(root.getElementById("drawer-arrow").classList.contains("open"));
});
