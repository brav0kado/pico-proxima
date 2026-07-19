# Shared app state. Read/written by both the UI and the scanner tasks so the
# scanners only run for the selected mode and the locator knows its target.
from theme import Theme


class State:
    def __init__(self):
        self.theme = Theme()
        self.mode = None       # "wifi" | "ble" once a mode is chosen
        self.scanning = False  # scanners only work when True
        self.target = None     # (mode, addr) of the focused device, or None
