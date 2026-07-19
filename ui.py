# Menu state machine + rendering. Screens: MENU -> WIFI list / BLE list.
# Navigation: up/down move selection, B (ok) enters, A (back) exits list.

import config
from lib import lcd
from lib.lcd import (BLACK, WHITE, GREEN, YELLOW, RED, GREY, CYAN, BLUE)

MENU = 0
WIFI = 1
BLE = 2

_MENU_ITEMS = ("WiFi scan", "Bluetooth scan")


def rssi_color(rssi):
    if rssi >= -60:
        return GREEN
    if rssi >= -75:
        return YELLOW
    return RED


def rssi_bars(rssi):
    # -40 (near) .. -90 (far) mapped to 0..4 bars.
    n = max(0, min(4, (rssi + 90) // 12))
    return "|" * n + "." * (4 - n)


class UI:
    def __init__(self, display, store):
        self.d = display
        self.store = store
        self.state = MENU
        self.sel = 0
        self.top = 0   # scroll offset in lists

    def on_button(self, name):
        if self.state == MENU:
            if name == "up":
                self.sel = (self.sel - 1) % len(_MENU_ITEMS)
            elif name == "down":
                self.sel = (self.sel + 1) % len(_MENU_ITEMS)
            elif name in ("B", "ctrl", "right"):
                self.state = WIFI if self.sel == 0 else BLE
                self.sel = 0
                self.top = 0
        else:
            rows = self._rows()
            if name == "A" or name == "left":
                self.state = MENU
                self.sel = 0
            elif name == "up":
                self.sel = max(0, self.sel - 1)
                if self.sel < self.top:
                    self.top = self.sel
            elif name == "down":
                self.sel = min(max(0, len(rows) - 1), self.sel + 1)
                if self.sel >= self.top + config.MAX_ROWS:
                    self.top = self.sel - config.MAX_ROWS + 1

    def _rows(self):
        if self.state == WIFI:
            return self.store.sorted("wifi")
        if self.state == BLE:
            return self.store.sorted("ble")
        return []

    def splash(self):
        # Static boot screen held until a button starts the app. Doubles as a
        # cold-boot display check: if this paints, the panel latched.
        d = self.d
        d.fill(BLACK)
        d.rect(0, 0, config.LCD_W, config.LCD_H, CYAN)
        d.fill_rect(0, 0, config.LCD_W, 22, BLUE)
        d.text("PROXIMITY SCANNER", 48, 7, WHITE)
        d.text("WiFi + BLE", 84, 50, GREEN)
        d.text("press any key to start", 30, 90, YELLOW)
        d.text("A=back  B=select", 62, config.LCD_H - 16, GREY)
        d.show()

    def render(self):
        d = self.d
        d.fill(BLACK)
        if self.state == MENU:
            self._render_menu()
        else:
            self._render_list()
        d.show()

    def _render_menu(self):
        d = self.d
        d.text("PROXIMITY SCANNER", 6, 6, CYAN)
        d.hline(0, 18, config.LCD_W, GREY)
        for i, item in enumerate(_MENU_ITEMS):
            y = 40 + i * 20
            if i == self.sel:
                d.fill_rect(4, y - 3, config.LCD_W - 8, 17, BLUE)
                d.text(item, 12, y, WHITE)
            else:
                d.text(item, 12, y, GREY)
        d.text("B=select  A=back", 6, config.LCD_H - 12, GREY)

    def _render_list(self):
        d = self.d
        rows = self._rows()
        title = "WiFi (%d)" % len(rows) if self.state == WIFI else "BLE (%d)" % len(rows)
        d.text(title, 6, 4, CYAN)
        d.hline(0, 15, config.LCD_W, GREY)
        if not rows:
            d.text("scanning...", 10, 60, GREY)
            return
        view = rows[self.top:self.top + config.MAX_ROWS]
        for i, dev in enumerate(view):
            idx = self.top + i
            y = 20 + i * 13
            if idx == self.sel:
                d.fill_rect(0, y - 1, config.LCD_W, 12, BLUE)
            label = dev.name if dev.name else dev.addr
            if len(label) > 20:
                label = label[:20]
            d.text("%4d %s" % (dev.rssi, rssi_bars(dev.rssi)),
                   4, y, rssi_color(dev.rssi))
            d.text(label, 78, y, WHITE if idx == self.sel else GREY)
