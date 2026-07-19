# Joystick + buttons, edge-detected (high->low = press), non-blocking queue.
#
# Boot-safe: initial state is read from the actual pins, so a control held or
# floating low at power-on is NOT reported as a phantom press (that bug once
# skipped the boot splash instantly).
#
# Physical map (Waveshare Pico-LCD-1.14): joystick up/down/left/right + center
# (ctrl), plus KeyA (top-right, "back") and KeyB (bottom-right, "enter").
import uasyncio as asyncio
from machine import Pin
import config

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
        # Seed from real reads -- a pin already low at boot is the resting
        # state, not a press.
        self._state = {n: pin.value() for n, pin in self._pins.items()}
        self._events = []

    async def run(self):
        while True:
            for n, pin in self._pins.items():
                v = pin.value()
                if v == 0 and self._state[n] == 1:
                    self._state[n] = 0
                    self._events.append(n)
                elif v == 1 and self._state[n] == 0:
                    self._state[n] = 1
            await asyncio.sleep_ms(config.BUTTON_POLL_MS)

    def poll(self):
        # Next pressed name, or None. Non-blocking FIFO.
        if self._events:
            return self._events.pop(0)
        return None
