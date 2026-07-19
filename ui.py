# PicoProxima UI. Screens: HOME (Wi | Bt) -> SCAN (live list) -> LOCATOR
# (signal meter for one target). Center-press on HOME opens SETTINGS (accent
# color). Every prominent element uses the themeable accent so color changes
# are visible; body text is white, secondary text grey.
#
# Controls:
#   HOME     joystick L/R pick Wi|Bt, B=enter/start, center=settings
#   SETTINGS joystick U/D change accent (live), A/B=back
#   SCAN     joystick U/D move cursor, B=pause/resume, center=focus, A=back
#   LOCATOR  live signal meter, B=reset peak, A=back to list
import config
from lib.lcd import BLACK, WHITE, GREY

HOME, SETTINGS, SCAN, LOCATOR = 0, 1, 2, 3

W = config.LCD_W
H = config.LCD_H

_MODES = (("Wi", "wifi"), ("Bt", "ble"))


def _cx(text, size=1):
    # x to center a string in the default 8px font.
    return (W - len(text) * 8 * size) // 2


def _bars(rssi):
    # -30 (near) .. -90 (far) -> 0..4 bar glyphs.
    n = max(0, min(4, (rssi + 90) // 15))
    return "|" * n + "." * (4 - n)


class UI:
    def __init__(self, display, state, store, inputs):
        self.d = display
        self.st = state
        self.store = store
        self.inp = inputs
        self.screen = HOME
        self.home_sel = 0
        self.sel = 0            # cursor in scan list
        self.top = 0           # scroll offset
        self.frozen = None     # snapshot captured on btnB release
        self.b_prev = False    # btnB held state last frame (for release edge)
        self.peak = -200       # locator peak rssi
        self.prev = None       # locator previous rssi (for trend)

    # ---- input ----------------------------------------------------------
    def on_button(self, name):
        if self.screen == HOME:
            self._home_btn(name)
        elif self.screen == SETTINGS:
            self._settings_btn(name)
        elif self.screen == SCAN:
            self._scan_btn(name)
        elif self.screen == LOCATOR:
            self._locator_btn(name)

    def _home_btn(self, name):
        if name == "left":
            self.home_sel = 0
        elif name == "right":
            self.home_sel = 1
        elif name == "ctrl":
            self.screen = SETTINGS
        elif name == "B":
            self.st.mode = _MODES[self.home_sel][1]
            self.store.clear(self.st.mode)
            self.st.scanning = True
            self.sel = 0
            self.top = 0
            self.frozen = None
            self.screen = SCAN

    def _settings_btn(self, name):
        if name == "up":
            self.st.theme.prev()
        elif name == "down":
            self.st.theme.next()
        elif name in ("A", "B", "ctrl"):
            self.screen = HOME

    def _scan_btn(self, name):
        rows = self._rows()
        if name == "A":
            self.st.scanning = False
            self.st.target = None
            self.screen = HOME
        elif name == "up":
            self.sel = max(0, self.sel - 1)
            if self.sel < self.top:
                self.top = self.sel
        elif name == "down":
            self.sel = min(max(0, len(rows) - 1), self.sel + 1)
            if self.sel >= self.top + self._max_rows():
                self.top = self.sel - self._max_rows() + 1
        elif name == "ctrl":
            if rows and self.sel < len(rows):
                dev = rows[self.sel]
                self.st.target = (self.st.mode, dev.addr)
                self.peak = dev.rssi
                self.prev = dev.rssi
                self.screen = LOCATOR

    def _locator_btn(self, name):
        if name == "A":
            self.st.target = None
            self.screen = SCAN
        elif name == "B":
            dev = self._target_dev()
            self.peak = dev.rssi if dev else -200

    # ---- data -----------------------------------------------------------
    def _rows(self):
        # Live while btnB is held (or before the first freeze); otherwise the
        # snapshot captured when btnB was released -- a stable list to select
        # from while the store keeps updating underneath for the locator.
        if self.st.mode is None:
            return []
        if self.inp.held("B") or self.frozen is None:
            return self.store.sorted(self.st.mode)
        return self.frozen

    def _max_rows(self):
        return 7

    def _target_dev(self):
        if not self.st.target:
            return None
        kind, addr = self.st.target
        return self.store.get(kind, addr)

    # ---- render ---------------------------------------------------------
    def render(self):
        self.d.fill(BLACK)
        if self.screen == HOME:
            self._render_home()
        elif self.screen == SETTINGS:
            self._render_settings()
        elif self.screen == SCAN:
            self._render_scan()
        elif self.screen == LOCATOR:
            self._render_locator()
        self.d.show()

    def _header(self, title):
        a = self.st.theme.accent
        self.d.text(title, _cx(title), 3, a)
        self.d.hline(0, 15, W, a)

    def _footer(self, hint):
        self.d.text(hint, _cx(hint), H - 10, GREY)

    def _legend(self, back=False, enter=False):
        # Corner labels mapped to the physical buttons beside the panel:
        # top-right (KeyA) = B(ack), bottom-right (KeyB) = E(nter).
        a = self.st.theme.accent
        if back:
            self.d.text("B", W - 9, 3, a)
        if enter:
            self.d.text("E", W - 9, H - 10, a)

    def _render_home(self):
        d = self.d
        a = self.st.theme.accent
        self._header("PICOPROXIMA")
        cw, ch, cy = 80, 44, 46
        xs = (28, 132)
        for i, (label, _mode) in enumerate(_MODES):
            x = xs[i]
            lx = x + (cw - len(label) * 8) // 2
            if i == self.home_sel:
                d.fill_rect(x, cy, cw, ch, a)
                d.text(label, lx, cy + ch // 2 - 4, BLACK)
            else:
                d.rect(x, cy, cw, ch, GREY)
                d.text(label, lx, cy + ch // 2 - 4, WHITE)
        self._footer("* = settings")
        self._legend(enter=True)

    def _render_settings(self):
        d = self.d
        a = self.st.theme.accent
        self._header("SETTINGS")
        d.text("Accent color", 8, 22, GREY)
        from theme import PRESETS
        idx = self.st.theme.idx
        # Show a window of presets around the selection.
        start = max(0, min(idx - 2, len(PRESETS) - 5))
        y = 40
        for i in range(start, min(start + 5, len(PRESETS))):
            name, col = PRESETS[i]
            ry = y + (i - start) * 15
            if i == idx:
                d.fill_rect(4, ry - 2, 150, 14, a)
                d.text(name, 10, ry, BLACK)
            else:
                d.text(name, 10, ry, WHITE)
            d.fill_rect(160, ry - 2, 24, 12, col)
            d.rect(160, ry - 2, 24, 12, GREY)
        self._footer("up/down = color")
        self._legend(back=True)

    def _render_scan(self):
        d = self.d
        a = self.st.theme.accent
        # Freeze a stable snapshot on the btnB release edge.
        held = self.inp.held("B")
        if self.b_prev and not held:
            self.frozen = self.store.sorted(self.st.mode)
        self.b_prev = held
        rows = self._rows()
        mode_label = "Wi" if self.st.mode == "wifi" else "Bt"
        title = "%s  %d found" % (mode_label, len(rows))
        d.text(title, 6, 3, a)
        d.text("LIVE" if held else "HOLD", 150, 3, a)
        d.hline(0, 15, W, a)
        if not rows:
            d.text("scanning...", _cx("scanning..."), 60, GREY)
            self._footer("hold E = live")
            self._legend(back=True, enter=True)
            return
        if self.sel >= len(rows):
            self.sel = len(rows) - 1
        view = rows[self.top:self.top + self._max_rows()]
        for i, dev in enumerate(view):
            idx = self.top + i
            ry = 20 + i * 14
            label = dev.name if dev.name else dev.addr
            if len(label) > 18:
                label = label[:18]
            if idx == self.sel:
                d.fill_rect(0, ry - 1, W, 13, a)
                d.text("%4d %s" % (dev.rssi, _bars(dev.rssi)), 4, ry, BLACK)
                d.text(label, 82, ry, BLACK)
            else:
                d.text("%4d %s" % (dev.rssi, _bars(dev.rssi)), 4, ry, WHITE)
                d.text(label, 82, ry, GREY)
        self._footer("hold E live   * focus")
        self._legend(back=True, enter=True)

    def _render_locator(self):
        d = self.d
        a = self.st.theme.accent
        dev = self._target_dev()
        if dev is None:
            self._header("NO SIGNAL")
            d.text("target lost", _cx("target lost"), 60, GREY)
            self._legend(back=True)
            return
        rssi = dev.rssi
        if rssi > self.peak:
            self.peak = rssi
        name = dev.name if dev.name else dev.addr
        if len(name) > 24:
            name = name[:24]
        d.text(name, _cx(name), 3, a)
        d.hline(0, 15, W, a)

        # Signal meter: fill proportional to normalized RSSI.
        bx, by, bw, bh = 20, 40, 200, 30
        pct = (rssi + 90) / 60.0
        pct = 0.0 if pct < 0 else (1.0 if pct > 1 else pct)
        d.rect(bx, by, bw, bh, a)
        fw = int((bw - 4) * pct)
        if fw > 0:
            d.fill_rect(bx + 2, by + 2, fw, bh - 4, a)

        dbm = "%d dBm" % rssi
        d.text(dbm, _cx(dbm), 80, WHITE)

        # Trend vs previous sample -> walking guidance.
        trend = "HOLD"
        if self.prev is not None:
            if rssi > self.prev + 1:
                trend = "CLOSER"
            elif rssi < self.prev - 1:
                trend = "FARTHER"
        self.prev = rssi
        info = "peak %d   %s" % (self.peak, trend)
        d.text(info, _cx(info), 98, a)
        self._footer("E = reset peak")
        self._legend(back=True, enter=True)
