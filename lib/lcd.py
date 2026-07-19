# Minimal ST7789 driver for Waveshare Pico-LCD-1.14 (240x135, landscape).
# framebuf-backed: full-screen RGB565 buffer flushed over SPI1.
# Buffer size = 240*135*2 = 64800 bytes. Fits Pico W RAM but is the single
# biggest allocation in the app -- allocate it early (at boot).

from machine import Pin, SPI, PWM
import framebuf
import time
import config


def rgb(r, g, b):
    # Standard RGB565. framebuf.RGB565 handles byte order for the ST7789 --
    # do NOT swap bytes here (that double-swaps and dims colors to near-black).
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


# Common colors.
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
        self.cs = Pin(config.PIN_CS, Pin.OUT, value=1)
        self.dc = Pin(config.PIN_DC, Pin.OUT, value=1)
        self.rst = Pin(config.PIN_RST, Pin.OUT, value=1)
        self.bl = PWM(Pin(config.PIN_BL))
        self.bl.freq(1000)
        self.bl.duty_u16(32768)
        self.spi = SPI(config.SPI_ID, baudrate=10_000_000, polarity=0, phase=0,
                       sck=Pin(config.PIN_CLK), mosi=Pin(config.PIN_MOSI))
        self.buf = bytearray(self.width * self.height * 2)
        super().__init__(self.buf, self.width, self.height, framebuf.RGB565)
        self._init_display()

    def _cmd(self, c):
        self.cs(1)
        self.dc(0)
        self.cs(0)
        self.spi.write(bytes([c]))
        self.cs(1)

    def _data(self, d):
        self.cs(1)
        self.dc(1)
        self.cs(0)
        self.spi.write(bytes([d]) if isinstance(d, int) else d)
        self.cs(1)

    def _data_bytes(self, seq):
        # Send each data byte in its own CS-framed transaction. This exactly
        # mirrors Waveshare's reference driver -- batching the bytes into one
        # SPI write works warm but is silently dropped by the panel at cold
        # power-on (true unplug/replug), leaving a black screen.
        for b in seq:
            self._data(b)

    def _init_display(self):
        # Reset WITH datasheet delays. At a true cold boot the panel is still in
        # its internal power-on-reset; a zero-delay reset pulse is microseconds
        # long and commands issued immediately after are ignored, leaving the
        # backlight lit but the image never latched. These settle times are
        # mandatory for cold boot -- do not remove them again.
        self.rst(1); time.sleep_ms(50)
        self.rst(0); time.sleep_ms(50)
        self.rst(1); time.sleep_ms(50)

        self._cmd(0x36); self._data(0x70)   # MADCTL: landscape
        self._cmd(0x3A); self._data(0x05)   # COLMOD: 16-bit/pixel

        self._cmd(0xB2); self._data_bytes((0x0C, 0x0C, 0x00, 0x33, 0x33))
        self._cmd(0xB7); self._data(0x35)
        self._cmd(0xBB); self._data(0x19)
        self._cmd(0xC0); self._data(0x2C)
        self._cmd(0xC2); self._data(0x01)
        self._cmd(0xC3); self._data(0x12)
        self._cmd(0xC4); self._data(0x20)
        self._cmd(0xC6); self._data(0x0F)
        self._cmd(0xD0); self._data_bytes((0xA4, 0xA1))
        self._cmd(0xE0); self._data_bytes((0xD0, 0x04, 0x0D, 0x11, 0x13, 0x2B,
                                           0x3F, 0x54, 0x4C, 0x18, 0x0D, 0x0B,
                                           0x1F, 0x23))
        self._cmd(0xE1); self._data_bytes((0xD0, 0x04, 0x0C, 0x11, 0x13, 0x2C,
                                           0x3F, 0x44, 0x51, 0x2F, 0x1F, 0x1F,
                                           0x20, 0x23))
        self._cmd(0x21)   # inversion on (required for this panel)
        self._cmd(0x11)   # sleep out
        time.sleep_ms(120)   # MUST settle before display on, else black at cold boot
        self._cmd(0x29)   # display on

    def show(self):
        # Window covers the visible 240x135 area (landscape offsets).
        self._cmd(0x2A)
        self._data_bytes((0x00, 0x28, 0x01, 0x17))   # cols 40..279
        self._cmd(0x2B)
        self._data_bytes((0x00, 0x35, 0x00, 0xBB))   # rows 53..187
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
