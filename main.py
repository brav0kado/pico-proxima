# Entry point. Boots display, starts scanner + input + render tasks.

import uasyncio as asyncio
from lib.lcd import LCD
from inputs import Inputs
from scanners import Store, wifi_task, ble_task
from ui import UI


async def render_task(ui, inputs):
    while True:
        b = inputs.poll()
        if b:
            ui.on_button(b)
        ui.render()
        await asyncio.sleep_ms(80)


async def main():
    display = LCD()
    display.backlight(True)

    store = Store()
    inputs = Inputs()
    ui = UI(display, store)

    await asyncio.gather(
        inputs.run(),
        wifi_task(store),
        ble_task(store),
        render_task(ui, inputs),
    )


asyncio.run(main())
