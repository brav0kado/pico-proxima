# Entry point. Boots display, starts scanner + input + render tasks.
# TEMP: instrumented -- WiFi brought up BEFORE display to test brownout theory.

import uasyncio as asyncio


def _log(msg):
    try:
        with open("boot.log", "a") as f:
            f.write(msg + "\n")
    except Exception:
        pass


async def render_task(ui, inputs):
    while True:
        b = inputs.poll()
        if b:
            ui.on_button(b)
        ui.render()
        await asyncio.sleep_ms(80)


async def main():
    _log("main:start")

    # Bring WiFi up FIRST -- get the CYW43 power spike over with before the
    # panel is configured, so it can't wipe the ST7789 registers.
    import network
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    _log("wlan:ok")
    await asyncio.sleep_ms(300)

    from lib.lcd import LCD
    display = LCD()
    display.backlight(True)
    _log("lcd:ok")

    from scanners import Store, wifi_task, ble_task
    from inputs import Inputs
    from ui import UI
    store = Store()
    inputs = Inputs()
    ui = UI(display, store)

    # Hold a static splash until the user presses a key. This also keeps the
    # display idle (no RF from scans) while the panel settles after cold boot.
    ui.splash()
    _log("splash:ok")
    input_task = asyncio.create_task(inputs.run())
    while inputs.poll() is None:
        await asyncio.sleep_ms(50)
    _log("start:pressed")

    ui.render()
    _log("firstframe:ok")

    await asyncio.gather(
        input_task,
        wifi_task(store, wlan),
        ble_task(store),
        render_task(ui, inputs),
    )


try:
    open("boot.log", "w").close()   # truncate on each boot
    _log("boot")
    asyncio.run(main())
except Exception as e:
    import sys
    with open("boot.log", "a") as f:
        f.write("CRASH: %r\n" % (e,))
        sys.print_exception(e, f)
