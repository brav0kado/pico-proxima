# Joystick + buttons via hardware IRQs (not polling).
#
# WLAN.scan() blocks the asyncio loop for ~1-2s. A polling input loop is
# stalled that whole time and drops any press that happens+releases inside the
# window (the "spam to get one reading" bug). Falling-edge pin IRQs fire even
# while scan() blocks, so presses are latched regardless.
#
# The IRQ handler runs as a hard interrupt -- it must not allocate. It only
# increments a preallocated per-pin counter (small-int reassignment on an
# existing dict slot: no heap alloc). The async run() loop drains those
# counters into the event FIFO in normal context, where allocation is fine.
#
# Physical map (Waveshare Pico-LCD-1.14): joystick up/down/left/right + center
# (ctrl), KeyA (top-right, "back"), KeyB (bottom-right, "enter").
import uasyncio as asyncio
import time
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
        self._names = tuple(_PINS.keys())
        self._pins = {}
        self._count = {}   # preallocated: IRQ increments, run() drains
        self._last = {}    # last-accepted ms per pin, for debounce
        self._events = []
        for n, p in _PINS.items():
            self._count[n] = 0
            self._last[n] = 0
            pin = Pin(p, Pin.IN, Pin.PULL_UP)
            self._pins[n] = pin
            pin.irq(trigger=Pin.IRQ_FALLING, handler=self._make_handler(n))

    def _make_handler(self, name):
        # Closure per pin. Hard IRQ: no allocation -- only ticks read, dict-slot
        # compare, and a small-int increment on an existing key.
        def handler(pin):
            now = time.ticks_ms()
            if time.ticks_diff(now, self._last[name]) < config.DEBOUNCE_MS:
                return
            self._last[name] = now
            self._count[name] += 1
        return handler

    async def run(self):
        while True:
            for n in self._names:
                c = self._count[n]
                if c:
                    self._count[n] -= c
                    for _ in range(c):
                        self._events.append(n)
            await asyncio.sleep_ms(config.BUTTON_POLL_MS)

    def poll(self):
        # Next pressed name, or None. Non-blocking FIFO.
        if self._events:
            return self._events.pop(0)
        return None

    def held(self, name):
        # True while the control is physically pressed (active-low). Level
        # query, not an edge -- safe to sample any time for hold-to-act UX.
        return self._pins[name].value() == 0
