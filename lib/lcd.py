# ST7789 driver for Waveshare Pico-LCD-1.14 (240x135, landscape).
#
# LOCKED: this is Waveshare's reference init, verbatim. It is confirmed to
# latch at a true cold boot (USB power-cycle). Do NOT change the init
# sequence, the reset, or the SPI construction.
#
# The single thing that broke cold boot for hours: omitting `miso=None` on
# the SPI() call. Without it SPI1 claims its default MISO GPIO, which
# collides with a control line (DC/RST) and steals that pin's function.
# Warm runs survive on the panel's retained config; a real power-cycle does
# not. `miso=None` is mandatory. Reset delays are NOT needed and are not
# part of Waveshare's sequence -- do not add them back.

from machine import Pin, SPI, PWM
import framebuf
import config


def rgb(r, g, b):
    # framebuf stores RGB565 little-endian but the ST7789 reads big-endian, so
    # each pixel's two bytes swap in transit and colours scramble. Pack standard
    # RGB565 then swap the bytes here so the pipeline swaps them back to correct.
    # NOT the locked init path -- pure colour math.
    v = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
    return ((v & 0xFF) << 8) | (v >> 8)


BLACK = rgb(0, 0, 0)
WHITE = rgb(255, 255, 255)
GREEN = rgb(0, 255, 0)
YELLOW = rgb(255, 200, 0)
RED = rgb(255, 40, 40)
GREY = rgb(120, 120, 120)
CYAN = rgb(0, 200, 255)
BLUE = rgb(40, 120, 255)


class LCD(framebuf.FrameBuffer):
    def __init__(self):
        self.width = config.LCD_W
        self.height = config.LCD_H

        self.bl = PWM(Pin(config.PIN_BL))
        self.bl.freq(1000)
        self.bl.duty_u16(32768)

        self.cs = Pin(config.PIN_CS, Pin.OUT)
        self.rst = Pin(config.PIN_RST, Pin.OUT)
        self.cs(1)
        # miso=None is mandatory -- see module header.
        self.spi = SPI(config.SPI_ID, 10_000_000, polarity=0, phase=0,
                       sck=Pin(config.PIN_CLK), mosi=Pin(config.PIN_MOSI),
                       miso=None)
        self.dc = Pin(config.PIN_DC, Pin.OUT)
        self.dc(1)

        self.buf = bytearray(self.width * self.height * 2)
        super().__init__(self.buf, self.width, self.height, framebuf.RGB565)
        self._init_display()

    def _cmd(self, c):
        self.cs(1)
        self.dc(0)
        self.cs(0)
        self.spi.write(bytearray([c]))
        self.cs(1)

    def _data(self, d):
        self.cs(1)
        self.dc(1)
        self.cs(0)
        self.spi.write(bytearray([d]))
        self.cs(1)

    def _init_display(self):
        self.rst(1)
        self.rst(0)
        self.rst(1)

        self._cmd(0x36); self._data(0x70)   # MADCTL: landscape
        self._cmd(0x3A); self._data(0x05)   # COLMOD: 16-bit/pixel

        self._cmd(0xB2)
        for b in (0x0C, 0x0C, 0x00, 0x33, 0x33):
            self._data(b)
        self._cmd(0xB7); self._data(0x35)
        self._cmd(0xBB); self._data(0x19)
        self._cmd(0xC0); self._data(0x2C)
        self._cmd(0xC2); self._data(0x01)
        self._cmd(0xC3); self._data(0x12)
        self._cmd(0xC4); self._data(0x20)
        self._cmd(0xC6); self._data(0x0F)
        self._cmd(0xD0)
        for b in (0xA4, 0xA1):
            self._data(b)
        self._cmd(0xE0)
        for b in (0xD0, 0x04, 0x0D, 0x11, 0x13, 0x2B, 0x3F, 0x54, 0x4C, 0x18,
                  0x0D, 0x0B, 0x1F, 0x23):
            self._data(b)
        self._cmd(0xE1)
        for b in (0xD0, 0x04, 0x0C, 0x11, 0x13, 0x2C, 0x3F, 0x44, 0x51, 0x2F,
                  0x1F, 0x1F, 0x20, 0x23):
            self._data(b)
        self._cmd(0x21)   # inversion on (required for this panel)
        self._cmd(0x11)   # sleep out
        self._cmd(0x29)   # display on

    def show(self):
        # Window covers the visible 240x135 area (landscape offsets).
        self._cmd(0x2A)
        for b in (0x00, 0x28, 0x01, 0x17):   # cols 40..279
            self._data(b)
        self._cmd(0x2B)
        for b in (0x00, 0x35, 0x00, 0xBB):   # rows 53..187
            self._data(b)
        self._cmd(0x2C)
        self.cs(1)
        self.dc(1)
        self.cs(0)
        self.spi.write(self.buf)
        self.cs(1)

    def backlight(self, level=32768):
        # level: 0..65535 PWM duty. True/False also accepted.
        if level is True:
            level = 32768
        elif level is False:
            level = 0
        self.bl.duty_u16(level)
