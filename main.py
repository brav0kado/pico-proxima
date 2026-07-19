# Minimal display-only entry point. Restart baseline on the locked driver.
# No WiFi, no asyncio, no buttons yet. Holds a splash forever; breadcrumbs to
# boot.log (USB detaches on a power-cycle, so file + screen are the signals).
import time
import config
from lib.lcd import LCD, RED, GREEN, BLUE, WHITE, BLACK, CYAN, YELLOW


def log(msg):
    try:
        with open("boot.log", "a") as f:
            f.write(msg + "\n")
    except Exception:
        pass


open("boot.log", "w").close()
log("boot")

try:
    d = LCD()
    d.backlight(True)
    log("lcd:ok")

    for name, col in (("red", RED), ("green", GREEN), ("blue", BLUE)):
        d.fill(col)
        d.show()
        log("fill:" + name)
        time.sleep(1)

    n = 0
    while True:
        d.fill(BLACK)
        d.rect(0, 0, config.LCD_W, config.LCD_H, CYAN)
        d.fill_rect(0, 0, config.LCD_W, 22, BLUE)
        d.text("DISPLAY OK", 72, 7, WHITE)
        d.text("cold boot latched", 52, 55, YELLOW)
        d.text("frame %d" % n, 84, 95, GREEN)
        d.show()
        if n == 0:
            log("splash:ok")
        n += 1
        time.sleep(1)
except Exception as e:
    import sys
    with open("boot.log", "a") as f:
        f.write("CRASH %r\n" % (e,))
        sys.print_exception(e, f)
