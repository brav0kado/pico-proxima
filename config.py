# Pin map + tunables for Pico-LCD-1.14 (V2, with joystick).
# Display pins from Waveshare wiki; button pins from Waveshare demo.

# --- Display (ST7789, SPI1) ---
SPI_ID = 1
PIN_CLK = 10
PIN_MOSI = 11
PIN_CS = 9
PIN_DC = 8
PIN_RST = 12
PIN_BL = 13

LCD_W = 240
LCD_H = 135

# --- Inputs (all active-low, PULL_UP) ---
PIN_KEY_A = 15   # back
PIN_KEY_B = 17   # ok / select
PIN_UP = 2
PIN_DOWN = 18
PIN_LEFT = 16
PIN_RIGHT = 20
PIN_CTRL = 3     # joystick center press

# --- Scan tunables ---
WIFI_SCAN_PERIOD_MS = 4000   # how often to re-run a WiFi scan
BLE_SCAN_MS = 3000           # BLE active-scan duration per pass
BUTTON_POLL_MS = 20
DEBOUNCE_MS = 40
MAX_ROWS = 8                 # list rows that fit on screen
