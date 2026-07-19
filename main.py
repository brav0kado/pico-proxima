# PicoProxima entry point. Display up first for instant feedback, then WiFi,
# then the async tasks: input polling, WiFi + BLE scanners, and the render
# loop. Crashes go to boot.log (USB detaches on a power-cycle).
import uasyncio as asyncio
from lib.lcd import LCD
from state import State
from scanners import Store, wifi_task, ble_task
from inputs import Inputs
from ui import UI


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
        await asyncio.sleep_ms(60)


async def main():
    _log("main:start")
    display = LCD()
    display.backlight(True)
    _log("lcd:ok")

    state = State()
    store = Store()
    inputs = Inputs()
    ui = UI(display, state, store, inputs)
    ui.render()
    _log("firstframe:ok")

    import network
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    _log("wlan:ok")

    await asyncio.gather(
        inputs.run(),
        wifi_task(store, wlan, state),
        ble_task(store, state),
        render_task(ui, inputs),
    )


try:
    open("boot.log", "w").close()
    _log("boot")
    asyncio.run(main())
except Exception as e:
    import sys
    with open("boot.log", "a") as f:
        f.write("CRASH %r\n" % (e,))
        sys.print_exception(e, f)
