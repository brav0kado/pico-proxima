# WiFi + BLE scanners feeding a shared result store, sorted by RSSI.
#
# NOTE on the CYW43439: WiFi and BLE share one antenna. WLAN.scan() is
# BLOCKING (~1-2s) and stalls the asyncio loop while it runs -- buttons and
# display will hitch briefly during a WiFi pass. That is expected on this
# chip in MicroPython; the loop alternates WiFi and BLE so they don't
# contend at the same instant.
#
# aioble is required for BLE. If missing from your firmware, install it:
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
    __slots__ = ("kind", "name", "addr", "rssi", "seen")

    def __init__(self, kind, name, addr, rssi):
        self.kind = kind      # "wifi" or "ble"
        self.name = name
        self.addr = addr
        self.rssi = rssi
        self.seen = 0


class Store:
    def __init__(self):
        self.wifi = {}   # bssid -> Device
        self.ble = {}    # addr -> Device

    def upsert(self, table, key, dev):
        cur = table.get(key)
        if cur:
            cur.rssi = dev.rssi
            cur.name = dev.name or cur.name
        else:
            table[key] = dev

    def sorted(self, kind):
        table = self.wifi if kind == "wifi" else self.ble
        return sorted(table.values(), key=lambda d: d.rssi, reverse=True)


async def wifi_task(store, wlan=None):
    if wlan is None:
        wlan = network.WLAN(network.STA_IF)
        wlan.active(True)
    while True:
        try:
            for net in wlan.scan():
                ssid, bssid, chan, rssi, sec, hidden = net
                name = ssid.decode("utf-8", "replace") if ssid else "<hidden>"
                key = bytes(bssid)
                store.upsert(store.wifi, key,
                             Device("wifi", name, _hexaddr(bssid), rssi))
        except OSError as e:
            print("wifi scan err:", e)
        await asyncio.sleep_ms(config.WIFI_SCAN_PERIOD_MS)


async def ble_task(store):
    if not _HAS_BLE:
        print("aioble not installed -- BLE disabled")
        return
    while True:
        try:
            async with aioble.scan(config.BLE_SCAN_MS, interval_us=30000,
                                   window_us=30000, active=True) as scanner:
                async for r in scanner:
                    name = r.name() or ""
                    store.upsert(store.ble, r.device.addr_hex(),
                                 Device("ble", name, r.device.addr_hex(), r.rssi))
        except Exception as e:
            print("ble scan err:", e)
        await asyncio.sleep_ms(200)


def _hexaddr(b):
    return ":".join("%02x" % x for x in b)
