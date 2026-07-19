# Device accent color -- the one themeable value. Default White is a
# placeholder so the accent is testable and changeable in Settings.
# Colors are computed via lib.lcd.rgb so this never touches the locked driver.
from lib.lcd import rgb

PRESETS = (
    ("White",   rgb(255, 255, 255)),
    ("Red",     rgb(255, 40, 40)),
    ("Orange",  rgb(255, 140, 0)),
    ("Yellow",  rgb(255, 210, 0)),
    ("Green",   rgb(0, 255, 0)),
    ("Cyan",    rgb(0, 200, 255)),
    ("Blue",    rgb(60, 120, 255)),
    ("Magenta", rgb(255, 0, 200)),
)


class Theme:
    def __init__(self):
        self.idx = 0   # White

    @property
    def accent(self):
        return PRESETS[self.idx][1]

    @property
    def name(self):
        return PRESETS[self.idx][0]

    def next(self):
        self.idx = (self.idx + 1) % len(PRESETS)

    def prev(self):
        self.idx = (self.idx - 1) % len(PRESETS)
