---
title: PicoProxima
date: 2026-07-19
tags: [micropython, pico-w, ble, wifi, waveshare, foxhunt]
---

**Note: I was playing around with claude code functionality using `mpremote` to see how well it performs, I ended up vibe-coding this entire project. Turned out pretty cool.**
# PicoProxima (vibe-coded)

A handheld WiFi + BLE proximity locator on a Raspberry Pi Pico W with a
Waveshare Pico-LCD-1.14 (ST7789, 240×135). Scan nearby WiFi access points or
BLE advertisers, focus one, then walk it down with a live signal meter that
climbs as you approach, a simple foxhunt / direction-finding tool.

> [!warning] Scope
> MicroPython on the Pico W has **no WiFi monitor/promiscuous mode**. You see
> access points only, not client devices or probe requests. BLE sees only
> devices that are actively advertising. This is a scanner/locator, not a
> sniffer.

## Hardware

Board: Pico-LCD-1.14 **V2** (with joystick). Pin map in `config.py`.

| Function | GPIO | | Function | GPIO |
|---|---|---|---|---|
| CLK  | 10 | | Key A (back) | 15 |
| MOSI | 11 | | Key B (enter)| 17 |
| CS   | 9  | | Joy up    | 2  |
| DC   | 8  | | Joy down  | 18 |
| RST  | 12 | | Joy left  | 16 |
| BL   | 13 | | Joy right | 20 |
| SPI  | 1  | | Joy ctrl  | 3  |

## Setup

Firmware: MicroPython **Pico W** build (has `network` + `bluetooth`).

Install aioble (needed for BLE) and push the project:

```sh
mpremote mip install aioble
mpremote cp -r . :
```

`main.py` autostarts on power-up.

> [!tip] Warm vs cold
> `mpremote run main.py` only tests **warm** — it never proves the display at a
> true cold boot. Always confirm display changes with a real USB power-cycle.

## Controls

Two buttons sit to the right of the panel; on-screen corner legends map to
them: **`B`** top-right (Key A = Back), **`E`** bottom-right (Key B = Enter).
The joystick centre press (`*`) is the secondary action.

| Screen       | Joystick              | `E` (btnB)                          | `*` centre     | `B` (btnA)    |
|--------------|-----------------------|-------------------------------------|----------------|---------------|
| **Home**     | L/R pick `Wi` \| `Bt` | start scan                          | open Settings  | —             |
| **Settings** | U/D change accent     | back                                | back           | back          |
| **Scan**     | U/D move cursor       | **hold** = live / release = freeze  | focus target   | back to Home  |
| **Locator**  | —                     | reset peak                          | —              | back to list  |

## Flow

1. **Home** — pick `Wi` or `Bt`, press `E` to start scanning.
2. **Scan** — a live list sorted by signal strength. **Hold `E`** to keep it
   `LIVE`; release to `HOLD` a frozen snapshot so rows stop reshuffling and you
   can land the cursor on a target. Press `*` to focus it.
3. **Locator** — a live signal meter for that target: bar fill, dBm, peak, and a
   `CLOSER` / `FARTHER` trend. Walk around; the bar climbs as you near the
   source. `E` resets the peak, `B` returns to the list.
4. **Settings** (`*` from Home) — change the device **accent colour** (default
   White). Every prominent element recolours, so the change is easy to see.

## Files

- `main.py`     — boot + asyncio orchestration; logs breadcrumbs to `boot.log`
- `lib/lcd.py`  — ST7789 framebuf driver (**locked**, see below)
- `config.py`   — pin map + scan tunables
- `theme.py`    — accent colour presets + current selection
- `state.py`    — shared app state (mode, scanning, focused target)
- `inputs.py`   — IRQ-driven buttons/joystick with `held()` level query
- `scanners.py` — async WiFi + BLE scan tasks, address-keyed store
- `ui.py`       — screen state machine + rendering

> [!note] Inputs use hardware IRQs, not polling
> `WLAN.scan()` blocks the asyncio loop ~1–2 s and a polling loop drops presses
> in that window. Falling-edge pin IRQs latch presses regardless; the handler
> only increments a preallocated counter (no allocation in a hard IRQ) and the
> async loop drains it.

> [!bug] Do not touch the display driver
> `lib/lcd.py` is the verbatim Waveshare ST7789 init. The cold-boot black screen
> that cost hours was a missing **`miso=None`** on the `SPI()` call: SPI1 else
> claims its default MISO GPIO, colliding with a control line (DC/RST) and
> stealing that pin's function. Warm runs survive on retained config; a true
> power-cycle does not. `miso=None` is mandatory; reset/sleep-out delays are not
> needed.

## Known limitations

- `WLAN.scan()` is blocking (~1–2 s) and briefly hitches rendering each pass —
  shared antenna on the CYW43439. Tune `WIFI_SCAN_PERIOD_MS` in `config.py`.
- The 63 KB framebuffer is the largest allocation; on `MemoryError`, reduce
  features or move to a smaller partial-refresh buffer.
- Accent colour is not persisted across reboots yet (in-memory only).
