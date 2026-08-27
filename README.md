# ESPHome Cinema Room Panel — Waveshare ESP32-S3-Touch-LCD-4.3

A wall-mounted LVGL touch panel for a home cinema room, running on
[ESPHome](https://esphome.io/) and integrated with
[Home Assistant](https://www.home-assistant.io/).

It displays indoor/outdoor temperatures and a light-control grid, and falls back
to a dimmed clock screen that doubles as a screensaver. The panel wakes on touch
or on motion (PIR), and turns its backlight off when the room is empty.

The UI is designed visually in [SquareLine Studio](https://squareline.io/) and
compiled to ESPHome YAML through a small build pipeline (see
[UI build pipeline](#ui-build-pipeline)).

|            | |
|------------|--|
| **Board**  | [Waveshare ESP32-S3-Touch-LCD-4.3](https://www.waveshare.com/esp32-s3-touch-lcd-4.3b.htm?sku=28141) — 800 × 480 RGB, capacitive touch |
| **Enclosure** | 3D-printable wall mount — [MakerWorld](https://makerworld.com/fr/models/3225995-waveshare-esp32-s3-4-3-wall-enclosure) |
| **License** | [MIT](LICENSE) |

---

## Table of contents

- [Screenshots](#screenshots)
- [Features](#features)
- [How it works](#how-it-works)
  - [Screen state machine](#screen-state-machine)
  - [Data flow](#data-flow)
- [Hardware](#hardware)
  - [Pin / peripheral map](#pin--peripheral-map)
- [Repository layout](#repository-layout)
- [Setup](#setup)
  - [1. Secrets](#1-secrets)
  - [2. Home Assistant entities](#2-home-assistant-entities)
  - [3. Build and flash](#3-build-and-flash)
  - [VS Code tasks](#vs-code-tasks)
- [UI build pipeline](#ui-build-pipeline)
  - [What `post_process.py` does](#what-post_processpy-does)
- [MQTT](#mqtt)
- [Customising](#customising)
- [Troubleshooting](#troubleshooting)
- [Credits](#credits)

---

## Screenshots

| Screen 1 — temperatures & lights | Screen 2 — clock / screensaver |
|---|---|
| ![Screen 1](docs/screen1.jpg) | ![Screen 2](docs/screen2.jpg) |

---

## Features

- **Screen 1 — dashboard**
  - Three temperature readouts: outdoor, cinema (local sensor), dining room.
  - Cinema tile also shows relative humidity.
  - 6-tile light grid. Each tile has a Material Design icon whose colour
    reflects the live Home Assistant state (amber = on, dim blue = off) and
    toggles the matching entity on tap.
  - Tile 6 is a red "all lights off" action.
- **Screen 2 — screensaver**
  - Large clock, localised date and cinema temperature on a near-black
    background.
  - The temperature colour shifts blue → green → red with the value.
  - Tap anywhere to return to Screen 1.
- **Presence & power saving**
  - After 60 s without interaction the panel switches to Screen 2.
  - After 80 s it turns the backlight off entirely.
  - A PIR sensor or any touch wakes it back up.
- **Local sensing** — on-board SHT3x reports cinema temperature and humidity.
- **Home Assistant native API** (encrypted), time sync, entity state
  subscriptions and service calls. No cloud dependency.
- **MQTT** publish of the cinema temperature for other consumers.

---

## How it works

### Screen state machine

Two global counters drive everything (`globals:` in `panneau-cinema.yaml`):

| Global | Meaning |
|--------|---------|
| `total_seconds` | free-running seconds since boot (incremented by a 1 s `interval`) |
| `last_touch_seconds` | value of `total_seconds` at the last touch / wake |
| `screen_on` | whether the backlight is currently on |

Every second:

```
idle = total_seconds - last_touch_seconds
if idle >= 60                     -> show Screen 2
if screen_on and idle >= 80       -> backlight off, screen_on = false
```

Wake sources:

| Event | Action |
|-------|--------|
| Touch (`touchscreen.on_touch`) | reset `last_touch_seconds`; if screen was off → backlight on, show Screen 1 |
| PIR rising edge (`binary_sensor.on_press`) | only if `total_seconds > 60` and screen off → backlight on, show Screen 2 |

On boot the panel runs the LCD reset sequence, enables the backlight and shows
Screen 2.

### Data flow

```
Home Assistant ──native API──> ESPHome
     sensors / climate / switch / light / group states
        │
        ├─ homeassistant sensors  ─> lvgl.label.update (temperatures)
        ├─ homeassistant text_sensors ─> icon colour (light on/off)
        └─ time (Europe/Paris)   ─> clock / date labels

SHT3x ──I²C──> temp_cinema / hum_cinema
        ├─> lvgl.label.update
        └─> mqtt.publish  panneau_cinema/temperature

Touch tile ──lvgl on_click──> homeassistant.action (toggle / turn_off)
```

Temperature labels are refreshed both on sensor change and by a 60 s `interval`
that also rebuilds the date/time strings.

---

## Hardware

| Part | Detail |
|------|--------|
| Board | [Waveshare ESP32-S3-Touch-LCD-4.3](https://www.waveshare.com/esp32-s3-touch-lcd-4.3b.htm?sku=28141) |
| MCU config | `esp32-s3-devkitc-1`, variant `esp32s3`, 16 MB flash, ESP-IDF framework |
| PSRAM | octal, 80 MHz |
| Display | 800 × 480 RGB, ESPHome `mipi_rgb` platform, model `ESP32-S3-TOUCH-LCD-4.3` |
| Touch | GT911 (capacitive) |
| IO expander | CH422G — drives backlight, resets and reads the PIR |
| Temp / humidity | Sensirion SHT3x on I²C address `0x44` |
| Motion | PIR module on CH422G digital input DI1 |

### Pin / peripheral map

| Function | Bus / expander | Line |
|----------|----------------|------|
| I²C SDA / SCL | ESP32-S3 GPIO | `GPIO8` / `GPIO9` |
| Backlight enable | CH422G | channel `2` |
| LCD reset | CH422G | channel `3` |
| Touch reset | CH422G | channel `1` |
| Touch interrupt | CH422G | channel `0` |
| PIR input | CH422G | channel `5` (DI1), active-low, 500 ms debounce |

---

## Repository layout

| Path | Purpose |
|------|---------|
| `panneau-cinema.yaml` | Main ESPHome config: hardware, Wi-Fi/API/OTA, sensors, HA wiring, screen logic, fonts |
| `panneau-cinema-lvgl.yaml` | Generated LVGL UI (pages / widgets), merged in via `lvgl: <<: !include` |
| `post_process.py` | Patches the generated UI after conversion (see below) |
| `squareline_convert.bat` | One-shot pipeline: SquareLine export → `post_process.py` → `esphome run` |
| `secrets.yaml.example` | Template for the local, git-ignored `secrets.yaml` |
| `.vscode/tasks.json` | VS Code tasks wrapping the ESPHome CLI (run / upload / logs / compile / clean / pipeline) |
| `LVGL-design/SquareLine_Project.spj` | SquareLine Studio project (source of the UI) |
| `LVGL-design/SquareLine_Project.sll` | SquareLine component library |
| `LVGL-design/SquareLine_Project_events.py` | SquareLine event stubs |
| `LVGL-design/Themes.slt` | SquareLine theme |
| `docs/` | Screenshots and images for this README |

Not tracked (see `.gitignore`): `secrets.yaml`, `.esphome/` build cache,
SquareLine auto-backups and `Export/` output, and local editor state.

---

## Setup

### 1. Secrets

Copy the template and fill in your values:

```bash
cp secrets.yaml.example secrets.yaml
```

| Key | Notes |
|-----|-------|
| `wifi_ssid`, `wifi_password` | Wi-Fi credentials |
| `wifi_bssid`, `wifi_channel` | optional — pin the panel to one AP (commented out by default) |
| `wifi_static_ip`, `wifi_gateway`, `wifi_subnet` | static addressing (`manual_ip`) |
| `api_key` | Home Assistant API encryption key — generate at <https://esphome.io/components/api.html> or `openssl rand -base64 32` |
| `ota_password` | password for OTA updates |
| `mqtt_broker` | broker IP / hostname |

`secrets.yaml` is listed in `.gitignore` and must never be committed.

### 2. Home Assistant entities

`panneau-cinema.yaml` and `post_process.py` reference entities from the
author's Home Assistant instance. Replace them with your own.

**Temperatures** — `sensor:` blocks in `panneau-cinema.yaml`:

| Role | Entity in this repo | Where |
|------|---------------------|-------|
| Outdoor temperature | `sensor.415_1` | `sensor` → `temp_exterieure` |
| Dining-room temperature | `climate.salle_a_manger` (`current_temperature` attribute) | `sensor` → `temp_salon` |

**Light state feedback** — `text_sensor:` blocks in `panneau-cinema.yaml`
(icon colour only):

| Tile | Entity |
|------|--------|
| 1 | `switch.grand_lustre` |
| 2 | `light.suspensions_cinema` |
| 3 | `switch.couloir_cinema` |
| 4 | `group.exterieur` |
| 5 | `switch.niches` |

**Tap actions** — the `actions` list in `post_process.py`:

| Tile | Service | Entity |
|------|---------|--------|
| 1 — Grand Lustre | `switch.toggle` | `switch.grand_lustre` |
| 2 — Cinema pendants | `light.toggle` | `light.suspensions_cinema` |
| 3 — Hallway | `switch.toggle` | `switch.couloir_cinema` |
| 4 — Outdoor | `homeassistant.toggle` | `group.exterieur` |
| 5 — Niches | `homeassistant.toggle` | `group.niches` |
| 6 — All off | `homeassistant.turn_off` | `group.toutes_les_lumieres` |

Keep each tile's state entity (`text_sensor`) and action entity
(`post_process.py`) pointing at the same device.

### 3. Build and flash

First flash over USB:

```bash
esphome run panneau-cinema.yaml
```

Subsequent updates can go over the network (OTA) using `ota_password`.

### VS Code tasks

`.vscode/tasks.json` provides ready-made tasks that call the ESPHome CLI on the
currently open YAML file (`${fileBasename}`):

| Task | Command |
|------|---------|
| `ESPHome: run (OTA)` *(default build task)* | `esphome run` |
| `ESPHome: run (USB)` / `ESPHome: upload USB` | `esphome run` / `upload` `--device COM6` |
| `ESPHome: upload OTA` | `esphome upload` |
| `ESPHome: logs` | `esphome logs` |
| `ESPHome: compile` / `config` / `clean` / `wizard` | corresponding `esphome` sub-command |
| `SquareLine to flash` | runs `squareline_convert.bat` (full pipeline) |

They require the `esphome` CLI on `PATH` (`pip install esphome` or
`pipx install esphome`). Change the `COM6` port in the USB tasks to match your
board. Run with **Terminal → Run Task…** or bind the default build task to a
shortcut.

---

## UI build pipeline

The interface is **not** hand-written YAML. It is drawn in SquareLine Studio and
converted:

```
LVGL-design/SquareLine_Project.spj
        │  SquarelineToEsphome  (github.com/gpambrozio/SquarelineToEsphome)
        ▼
panneau-cinema-lvgl.yaml   (raw conversion)
        │  post_process.py
        ▼
panneau-cinema-lvgl.yaml   (patched, ready to include)
        │  lvgl: <<: !include …
        ▼
panneau-cinema.yaml  →  esphome run
```

`squareline_convert.bat` runs the whole chain on Windows. It needs an
environment variable pointing at the converter checkout:

```bat
setx SQUARELINE_TO_ESPHOME "C:\path\to\SquarelineToEsphome"
```

The serial port is hard-coded as `COM6` in the script — check yours in Windows
Device Manager (*Ports (COM & LPT)*) and edit it, or remove the `--device`
argument so ESPHome prompts for a target.

### What `post_process.py` does

The raw conversion is close but not complete; the script applies these fixes:

1. Strips the top-level `lvgl:` key and re-indents, so the file can be
   `!include`-d under a hand-written `lvgl:` block.
2. Restores French accents in labels (`TEMPERATURES` → `TEMPÉRATURES`, …).
3. Remaps Montserrat font sizes to the project's `font_*` definitions.
4. Normalises opacity values (`1.0` → `100%`).
5. Replaces the thermometer placeholder with a Material Design Icons glyph.
6. Injects the per-tile light icons (chandelier, ceiling light, sconce,
   outdoor lamp, power…) by widget ID.
7. Adds `clickable: true` + an `on_click` → `homeassistant.action` to every
   light tile.
8. Makes Screen 2 tappable (returns to Screen 1) and darkens its background.

If you restyle the UI in SquareLine, re-run the pipeline; if you add or rename
widgets, update the ID lists in `post_process.py` to match.

---

## MQTT

| Topic | Direction | Payload |
|-------|-----------|---------|
| `panneau_cinema/temperature` | published, retained | cinema temperature × 10, integer (e.g. `213` = 21.3 °C) |
| `cinema/temperature_ambiante` | `state_topic` of the local sensor | standard ESPHome state |

MQTT discovery is disabled (`discovery: false`); the panel is primarily an API
device and only uses MQTT for the temperature feed.

---

## Customising

- **Timeouts** — change the `60` / `80` second thresholds in the 1 s `interval`
  in `panneau-cinema.yaml`.
- **Colours / layout** — edit in SquareLine Studio and re-run the pipeline. The
  dark theme background is `0x1a1a2e` (dashboard) / `0x080808` (screensaver).
- **Fonts** — `font:` section of `panneau-cinema.yaml`. Latin text uses Roboto
  via `gfonts://`; icons use the Material Design Icons web font. Adjust the
  `glyphs:` lists if you add characters or icons.
- **Number of light tiles** — add/remove widgets in SquareLine, then extend the
  `icon_data` and `actions` lists in `post_process.py` and the `text_sensor`
  blocks in `panneau-cinema.yaml`.

---

## Troubleshooting

| Symptom | Check |
|---------|-------|
| Blank / white screen at boot | PSRAM mode/speed, and the `on_boot` reset sequence timing |
| No touch response | GT911 reset/interrupt lines on the CH422G, `long_press_time` |
| Labels show `--` forever | the referenced Home Assistant entities exist and are exposed to the API |
| Icons render as boxes | the glyph is missing from the `glyphs:` list of `font_icons` / `font_icons_light` |
| Panel never sleeps | PIR wiring / `inverted:` flag; watch `total_seconds` vs `last_touch_seconds` in logs |
| `squareline_convert.bat` fails immediately | `SQUARELINE_TO_ESPHOME` not set, or `uv` not installed |

---

## Credits

- [ESPHome](https://esphome.io/) and its LVGL component.
- [SquareLine Studio](https://squareline.io/) for the visual UI design.
- [SquarelineToEsphome](https://github.com/gpambrozio/SquarelineToEsphome) by
  Gustavo Ambrozio — SquareLine → ESPHome converter.
- [Material Design Icons](https://pictogrammers.com/library/mdi/).
- Enclosure model on
  [MakerWorld](https://makerworld.com/fr/models/3225995-waveshare-esp32-s3-4-3-wall-enclosure).

## License

Released under the [MIT License](LICENSE).
