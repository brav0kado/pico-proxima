# Standalone display bring-up test. Run: mpremote run test_display.py
import time
from lib.lcd import LCD, BLACK, WHITE, RED, GREEN, BLUE, YELLOW, CYAN

d = LCD()
d.backlight(True)

# 1. Solid color cycle -- confirms init, SPI, backlight, color mapping.
for name, col in (("RED", RED), ("GREEN", GREEN), ("BLUE", BLUE)):
    d.fill(col)
    d.show()
    print("fill", name)
    time.sleep(1)

# 2. Corners + text -- confirms orientation and offsets.
d.fill(BLACK)
d.rect(0, 0, d.width, d.height, WHITE)          # full border
d.fill_rect(0, 0, 10, 10, RED)                  # top-left marker
d.fill_rect(d.width - 10, 0, 10, 10, GREEN)     # top-right
d.fill_rect(0, d.height - 10, 10, 10, BLUE)     # bottom-left
d.fill_rect(d.width - 10, d.height - 10, 10, 10, YELLOW)  # bottom-right
d.text("TOP-LEFT ok", 14, 6, WHITE)
d.text("240 x 135", 80, 60, CYAN)
d.text("bottom", 14, d.height - 14, WHITE)
d.show()
print("done -- check: border touches all edges, RED corner top-left")
