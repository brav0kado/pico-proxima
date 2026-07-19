# Async button/joystick handling with edge detection + debounce.
# Exposes an asyncio.Event-style queue of button names via .get().

import uasyncio as asyncio
from machine import Pin
import config

# name -> pin number
_PINS = {
    "A": config.PIN_KEY_A,
    "B": config.PIN_KEY_B,
    "up": config.PIN_UP,
    "down": config.PIN_DOWN,
    "left": config.PIN_LEFT,
    "right": config.PIN_RIGHT,
    "ctrl": config.PIN_CTRL,
}


class Inputs:
    def __init__(self):
        self._pins = {n: Pin(p, Pin.IN, Pin.PULL_UP) for n, p in _PINS.items()}
        self._state = {n: 1 for n in _PINS}   # 1 = released (pull-up)
        self._events = []                     # simple FIFO of pressed names

    async def run(self):
        # Poll loop: detect high->low transitions (press), debounce.
        while True:
            for n, pin in self._pins.items():
                v = pin.value()
                if v == 0 and self._state[n] == 1:
                    self._state[n] = 0
                    self._events.append(n)
                    await asyncio.sleep_ms(config.DEBOUNCE_MS)
                elif v == 1:
                    self._state[n] = 1
            await asyncio.sleep_ms(config.BUTTON_POLL_MS)

    def poll(self):
        # Return next pressed button name, or None. Non-blocking.
        if self._events:
            return self._events.pop(0)
        return None
