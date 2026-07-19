---
title: Pico Proximity Scanner
date: 2026-07-19
tags: [micropython, pico-w, ble, wifi, waveshare]
---

# Pico Proximity Scanner

WiFi + BLE proximity scanner on a Raspberry Pi Pico W with a Waveshare
Pico-LCD-1.14 (ST7789, 240×135). Lists nearby WiFi access points and BLE
advertisers, sorted by RSSI (signal strength = rough proximity).

> [!warning] Scope
> MicroPython on the Pico W has **no WiFi monitor/promiscuous mode**. You see
> access points only — not client devices or probe requests. BLE sees only
> devices that are actively advertising. This is a scanner, not a sniffer.

## Hardware

Board: Pico-LCD-1.14 **V2** (with joystick).

| Function | GPIO | | Function | GPIO |
|---|---|---|---|---|
| CLK  | 10 | | Key A (back) | 15 |
| MOSI | 11 | | Key B (ok)   | 17 |
| CS   | 9  | | Joy up    | 2  |
| DC   | 8  | | Joy down  | 18 |
| RST  | 12 | | Joy left  | 16 |
| BL   | 13 | | Joy right | 20 |
| SPI  | 1  | | Joy ctrl  | 3  |

## Files

- `config.py`   — pin map + scan tunables
- `lib/lcd.py`  — ST7789 framebuf driver
- `inputs.py`   — async debounced button/joystick polling
- `scanners.py` — async WiFi + BLE scan tasks, shared RSSI store
- `ui.py`       — menu state machine + rendering
- `main.py`     — asyncio entry point

## Setup

Firmware: MicroPython **Pico W** build (has `network` + `bluetooth`).

Install aioble (needed for BLE) and push the project:

```sh
mpremote mip install aioble
mpremote cp -r . :
```

Or in VSCode MicroPico: `Upload project to Pico`, then `Run`.

Run / watch output:

```sh
mpremote run main.py     # run once with REPL output
mpremote                 # open REPL; Ctrl-D soft-reset boots main.py
```

## Controls

- **Menu**: joystick up/down to move, **B** to select.
- **List**: up/down to scroll, **A** to go back.

## Known limitations

- `WLAN.scan()` is blocking (~1–2 s) and briefly hitches the UI each pass —
  shared antenna on the CYW43439. Tune `WIFI_SCAN_PERIOD_MS` in `config.py`.
- 63 KB framebuffer is the largest allocation; if you hit `MemoryError`,
  reduce features or drop to a smaller partial-refresh buffer.
