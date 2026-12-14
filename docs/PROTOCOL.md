# FANNconfig (`fannconfig.se`) Protocol Specification

## 1. Architecture Overview

`fannconfig.se` is a server-rendered Java JSP application behind `nginx/1.14.2`. There is no JSON REST API; instead, the frontend relies on:
1. Form-encoded `POST` requests for authentication and configuration updates.
2. `GET /dynamic.jsp` returning a JSON envelope containing raw HTML fragments for DOM injection.
3. `GET /zzz.jsp` for instant sleep/wake state toggles.

Session state is tracked via standard Java servlet cookies (`JSESSIONID`). No CSRF token is used.

---

## 2. Endpoints

### 2.1 Authentication — `POST /login.jsp`
- **Headers:** `Content-Type: application/x-www-form-urlencoded`
- **Payload:**
  ```text
  serial=<url_encoded_email_or_serial>&key=<url_encoded_password_or_key>
  ```
- **Success Response:** `HTTP 302 Found` with `Location: /list.jsp` and `Set-Cookie: JSESSIONID=...`
- **Failure Response:** `HTTP 200 OK` re-rendering the login HTML form (`id="login_password_text"`).

### 2.2 Live Status Polling — `GET /dynamic.jsp`
- **Query String:** `?dbid=null&ha=null&type=user&hash=null`
- **Response (`application/json` or `text/html` containing JSON):**
  ```json
  [
    {
      "id": "dynamiclist",
      "data": "<div class=\"dynamiclistDevice\"><div class=\"dynamiclistDeviceLine\"><div id=\"banner_im\"><img alt='' src=\"static/img/bb5.svg\"></div><div class=\"dynamiclistDeviceLeft\"><div class=\"dynamiclistDeviceNickname\">B00000</div><div class=\"dynamiclistDeviceConnect\">Connected</div><div class=\"dynamiclistDeviceStatus\">Status ok</div><div class=\"dynamiclistDeviceInfo\">Run schedule:Standard</div><form method=\"GET\" action=\"settings.jsp\"><input type=\"hidden\" name=\"dbid\" value=\"123456\" ><input type=\"hidden\" name=\"ha\" value=\"null\" ><input class=\"settings_button\" type=\"submit\" value=\"Settings\" /></form></div><div class=\"dynamiclistDeviceRight\"><img id='i_status_123456' class='statusImg' src=\"/static/img/green.svg\"><a href='#'><img class='zzzImg' id='i_zzz_123456' src='/static/img/onButton.svg' onclick='zzz(123456)'></a></div></div></div>"
    }
  ]
  ```
- **Key Extracted Fields:**
  - `dbid`: Hidden input `name="dbid"` (e.g., `"123456"`)
  - `nickname`: `.dynamiclistDeviceNickname`. The serial number (e.g., `"B00000"`) until the user names the device on the site. The integration treats one to three letters followed by five or more digits as a serial number.
  - `model`: Derived from `#banner_im img[src]` (e.g., `bb5.svg` -> `"BB5"`)
  - `connection`: `.dynamiclistDeviceConnect` (`"Connected"`, etc.)
  - `status_text`: `.dynamiclistDeviceStatus` (`"Status ok"`, `"Changes pending"`, or warning string)
  - `run_schedule`: `.dynamiclistDeviceInfo` (strips `"Run schedule:"` prefix -> `"Standard"`)
  - `status_icon`: `#i_status_<dbid>` `src`:
    - `green.svg`: Normal operation
    - `greenZ.svg`: Sleep mode active, no warnings
    - `yellow.svg`: Connected, changes pending sync to device
    - `red.svg`: Active warning/fault
    - `grey.svg`: Offline / unknown
  - `is_sleeping`: `True` if `status_icon` contains `greenZ.svg` or `zzzImg` indicates sleep state.

#### Wi-Fi network: `GET /dynamic.jsp?type=wifi`
- **Query String:** `?dbid=<dbid>&ha=null&type=wifi&hash=<hash>`. This is the call `wifi.jsp` makes every second.
- **Response:** JSON like above, with `id` `wifiDynamic` and this HTML in `data`:
  ```html
  <img id='wifi_Status_im' alt='' src='static/img/wifi_green.png'>
  <div id="wifiStatus">
    <div id="wifiStatus1">Connected to set network (1):</div>
    <div id="wifiStatus2"> HomeNet</div>
  </div>
  ```
- `wifi_network`: `#wifiStatus2`, used only when `#wifiStatus1` starts with `Connected`. The texts for other states have not been seen.
- `hash` comes from the page. The integration sends `0`.

### 2.3 Sleep / Wake Toggle — `GET /zzz.jsp`
- **Query String:** `?id=<dbid>&state=<Z|W>`
  - `state=Z`: Put device to sleep
  - `state=W`: Wake device up
- **Behavior:** Immediate state toggle; does not require submitting `settings.jsp`.

### 2.4 Read Settings — `GET /settings.jsp`
- **Query String:** `?dbid=<dbid>&ha=NULL`
- **Behavior:** Returns full HTML page with `<form method="POST" action="settings.jsp">`, hidden inputs (`dbid`, `ha`, `isSave`, `s38`, `s39`), and `<select name="sXX">` elements where the active value has the `selected` attribute.

### 2.5 Write Settings — `POST /settings.jsp`
- **Headers:** `Content-Type: application/x-www-form-urlencoded`
- **Behavior:** **Full state overwrite.** All 43 form parameters must be posted together; omitted parameters may reset or corrupt device state. After a successful `POST`, `status_text` changes to `Changes pending` (`yellow.svg`) until the BB5 controller checks in and applies the configuration.
- **Integration:** Reads `settings.jsp` right before every write, and posts back exactly what it read, with only the changed settings replaced. If the page leaves out a parameter of the table below, or a `<select>` has no `selected` option, the integration posts nothing and reports an error. It never fills in a value it did not read.

---

## 3. Complete `settings.jsp` Parameter Map

| Parameter | Label | Option Map |
| :--- | :--- | :--- |
| `dbid` | Device DB ID | e.g. `"123456"` |
| `ha` | Hardware/HA flag | `"null"` |
| `isSave` | Save trigger | `"true"` |
| `s38` | `Override_ECT_MINLIMIT` | Hidden input, e.g. `"A"`. Posted back as read |
| `s39` | `Override_ECT_MAXLIMIT` | Hidden input, e.g. `"J"`. Posted back as read |
| `s54` | Time zone | `A`: Western, `B`: Central, `C`: Eastern, `D`: Manual |
| `s33` | Delay start | `A`: NA, `B`: No delay, `C`: 24h, `D`: 48h, `E`: 72h, `F`: 1 week |
| `s55` | Sound | `A`: Auto, `B`: On, `C`: Off |
| `s35` | Run schedule | `A`: Standard, `B`: Day, `C`: Night, `D`: Service, `E`: Manual |
| `s59` | Advanced mode | `A`: On, `B`: Off |
| `s57` | HTTPS | `A`: On, `B`: Off |
| `s24` | Min limit | `A`: NA, `B`: 100W, `C`: 150W, `D`: 200W, `E`: 250W, `F`: 300W |
| `s25` | Max limit | `A`: 200W, `B`: 250W, `C`: 300W, `D`: 350W, `E`: 400W, `F`: 425W, `G`: 450W, `H`: 500W, `I`: NA |
| `s26` | Sensor 1 | `A`: Off, `B`: Normally closed, `C`: Normally open |
| `s27` | Sensor 2 | `A`: Off, `B`: Normally closed, `C`: Normally open |
| `s28` | Sensor 3 | `A`: Off, `B`: Normally closed, `C`: Normally open |
| `s30` | Sensor 3 Limit | `A`: 1, `B`: 2, `C`: 3, `D`: 4, `E`: 5 |
| `s29` | Sensor 4 | `A`: Off, `B`: Normally closed, `C`: Normally open |
| `s31` | Sensor 4 Limit | `A`: 1, `B`: 2, `C`: 3, `D`: 4, `E`: 5 |
| `s32` | Out 1 on | `A`: Never, `B`: Any warning, `C`: No warning, `D`–`K`: Sensor 1–4 closed/open |
| `s34` | Runtime limit | `A` *(rendered as `<` in raw HTML)*: Off, `B`: 2h, `C`: 2h30min, `D`: 3h, `E`: 3h30min, `F`: 4h, `G`: 5h |
| `s0`–`s23` | Hourly slots (`00:00`–`24:00`) | `A`: Off, `B`: 15 min on 45 min off, `C`: 30 min on 30 min off, `D`: 45 min on 15 min off, `E`: On |

> **Important Parser Note (`s34`):** In the raw server HTML for `s34` (Runtime limit), option `"Off"` has `value="<"`. When posting back to `settings.jsp`, normalize `"<"` to `"A"` (or pass through the parsed `<option value="...">` directly while accepting `"A"` as canonical `"Off"`).
