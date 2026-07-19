# WiFi + BLE scanners feeding a shared store keyed by address. Each task only
# scans when its mode is the selected one, so a mode switch stops the other.
# The store is always live (even when the list UI is "paused") so the locator
# keeps tracking its target.
#
# CYW43439 note: WLAN.scan() is BLOCKING (~1-2s) and stalls the asyncio loop
# while it runs -- expected on this chip. aioble is required for BLE:
#     mpremote mip install aioble
import uasyncio as asyncio
import network
import config

try:
    import aioble
    _HAS_BLE = True
except ImportError:
    _HAS_BLE = False


class Device:
    __slots__ = ("kind", "name", "addr", "rssi")

    def __init__(self, kind, name, addr, rssi):
        self.kind = kind
        self.name = name
        self.addr = addr
        self.rssi = rssi


class Store:
    def __init__(self):
        self.tables = {"wifi": {}, "ble": {}}

    def upsert(self, kind, addr, name, rssi):
        t = self.tables[kind]
        d = t.get(addr)
        if d:
            d.rssi = rssi
            if name:
                d.name = name
        else:
            t[addr] = Device(kind, name, addr, rssi)

    def get(self, kind, addr):
        return self.tables[kind].get(addr)

    def sorted(self, kind):
        return sorted(self.tables[kind].values(),
                      key=lambda d: d.rssi, reverse=True)

    def clear(self, kind):
        self.tables[kind].clear()


def _hex(b):
    return ":".join("%02x" % x for x in b)


async def wifi_task(store, wlan, state):
    while True:
        if state.scanning and state.mode == "wifi":
            try:
                for net in wlan.scan():
                    ssid, bssid, chan, rssi, sec, hidden = net
                    name = ssid.decode("utf-8", "replace") if ssid else ""
                    store.upsert("wifi", _hex(bssid), name, rssi)
            except OSError as e:
                print("wifi scan err:", e)
        await asyncio.sleep_ms(300)


async def ble_task(store, state):
    if not _HAS_BLE:
        print("aioble not installed -- BLE disabled")
        return
    while True:
        if state.scanning and state.mode == "ble":
            try:
                async with aioble.scan(1500, interval_us=30000,
                                       window_us=30000, active=True) as scanner:
                    async for r in scanner:
                        try:
                            name = r.name() or ""
                        except Exception:
                            name = ""
                        store.upsert("ble", r.device.addr_hex(), name, r.rssi)
            except Exception as e:
                print("ble scan err:", e)
        await asyncio.sleep_ms(200)
