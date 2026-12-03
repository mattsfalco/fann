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
  });
  vm.runInContext(readFileSync(CARD, "utf8"), context);

  const values = {
    "sensor.fann_bb5_b00000_connection_status": connection,
    "sensor.fann_bb5_b00000_status_info": status,
    "sensor.fann_bb5_b00000_active_run_schedule": schedule,
    "switch.fann_bb5_b00000_sleep_mode": sleep,
    ...(network === undefined ? {} : { "sensor.fann_bb5_b00000_wifi_network": network }),
  };
  const entities = {};
  const states = {};
  for (const [id, state] of Object.entries(values)) {
    entities[id] = { device_id: "dev" };
    states[id] = { entity_id: id, state, attributes: {} };
  }
  if (soundOptions) {
    const id = "select.fann_bb5_b00000_sound";
    entities[id] = { device_id: "dev" };
    states[id] = { entity_id: id, state: "Auto", attributes: { options: soundOptions } };
  }
  const rowsOf = (root) =>
    root.getElementById("lcd").attributes["aria-label"]?.split("\n");
  const card = new (registry.get("fannconfig-card"))();
  card.setConfig(config);
  const calls = [];
  card.hass = {
    callService: (...args) => calls.push(args.slice(0, 2).join(".")),
    devices: { dev: { id: "dev", manufacturer: "FANN VA-teknik", ...device } },
    entities,
    states,
  };
  card.connectedCallback();
  const root = card.shadowRoot;
  return {
    registry,
    root,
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

function renderEditor({ config = {}, device = {} }) {
  const { registry } = renderCard();
  const editor = new (registry.get("fannconfig-card-editor"))();
  editor.setConfig(config);
  editor.hass = { devices: { dev: { id: "dev", manufacturer: "FANN VA-teknik", ...device } } };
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
