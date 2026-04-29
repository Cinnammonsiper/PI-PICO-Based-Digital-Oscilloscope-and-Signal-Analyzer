#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# ST7735.py — MicroPython driver for the ST7735 TFT display (128x160)
#
# Wiring (Pi Pico → ST7735):
#   GP2  (SCK)    →  SCL / SCK (Clock)
#   GP1  (MOSI)   →  SDA / MOSI (Data)
#   GP0           →  CS / CE (Chip Select)
#   GP3           →  DC / A0 (Data/Command)
#   GP4           →  RST / RES (Reset)
#   GP5 (optional)→  3.3V
#   3.3V → VCC
#   GND  → GND
#
# Quick-start example:
#   from machine import SPI, Pin
#   import ST7735
#
#   spi = SPI(0, baudrate=8000000, polarity=0, phase=0,
#             sck=Pin(18), mosi=Pin(19))
#   tft = ST7735.ST7735(spi, rst=4, ce=5, dc=16)
#   tft.begin()                          # must call before anything else
#   tft.fill_screen(tft.color(255,0,0))  # red background
#   tft.set_color(tft.color(255,255,255), tft.color(0,0,0))
#   tft.draw_text(10, 20, "Hello!")
#
# Color format:
#   All color values are 16-bit RGB565.
#   Use the helper tft.color(r, g, b) to convert from 8-bit RGB.

from machine import Pin, SPI
import time

# ── Register addresses ────────────────────────────────────────────────────────
_DELAY = 0x80
_SWRESET = 0x01
_SLPOUT = 0x11
_NORON = 0x13
_INVOFF = 0x20
_DISPON = 0x29
_CASET = 0x2A
_RASET = 0x2B
_RAMWR = 0x2C
_COLMOD = 0x3A
_MADCTL = 0x36
_FRMCTR1 = 0xB1
_FRMCTR2 = 0xB2
_FRMCTR3 = 0xB3
_INVCTR = 0xB4
_PWCTR1 = 0xC0
_PWCTR2 = 0xC1
_PWCTR3 = 0xC2
_PWCTR4 = 0xC3
_PWCTR5 = 0xC4
_VMCTR1 = 0xC5
_PWCTR6 = 0xFC
_GMCTRP1 = 0xE0
_GMCTRN1 = 0xE1

# ── MADCTL rotation / color-order bits ───────────────────────────────────────
_MY = 0x80
_MX = 0x40
_MV = 0x20
_RGB = 0x00
_BGR = 0x08

# ── Display dimensions (portrait) ────────────────────────────────────────────
_TFT_W = 128
_TFT_H = 160


class ST7735:
    """
    Minimal ST7735 TFT driver for MicroPython on the Raspberry Pi Pico.

    Supports:
      • Initialisation  – begin()
      • Screen fill     – fill_screen(color)
      • Single pixel    – draw_pixel(x, y, color)
      • Text rendering  – draw_text(x, y, text)  [requires font5x7.fnt on flash]
      • Rotation        – set_rotation(0-3)
      • Color helper    – color(r, g, b)  → RGB565 int
      • Color setter    – set_color(fg, bg)
    """

    def __init__(
        self,
        spi: SPI,
        rst: int = 4,
        ce: int = 5,
        dc: int = 16,
        offset: int = 0,
        color_mode: str = "RGB",
    ) -> None:
        """
        Initialise the display driver.

        Args:
            spi:        Configured machine.SPI instance.
            rst:        GPIO pin number connected to the display RESET line.
            ce:         GPIO pin number connected to CS / chip-enable.
            dc:         GPIO pin number connected to the Data/Command line.
            offset:     Pixel offset applied to every window — use if the image
                        appears shifted (some modules need offset=2).
            color_mode: "RGB" or "BGR" depending on your module's panel type.
                        Most red-PCB modules are "BGR".
        """
        self._rst: Pin = Pin(rst, Pin.OUT)
        self._ce: Pin = Pin(ce, Pin.OUT)
        self._dc: Pin = Pin(dc, Pin.OUT)
        self._spi: SPI = spi

        self._ce.high()
        self._dc.high()

        self._offset: int = offset
        self._width: int = _TFT_W
        self._height: int = _TFT_H

        # Foreground and background colour used by draw_text()
        self._fg: int = 0xFFFF  # white
        self._bg: int = 0x0000  # black

        self._color_mode: int = _RGB if color_mode == "RGB" else _BGR

    # ── Low-level SPI helpers ─────────────────────────────────────────────────

    def _cmd(self, c: int) -> None:
        """Send a single command byte."""
        self._dc.low()
        self._ce.low()
        self._spi.write(bytearray([c]))
        self._ce.high()

    def _dat(self, c: int) -> None:
        """Send a single data byte."""
        self._dc.high()
        self._ce.low()
        self._spi.write(bytearray([c]))
        self._ce.high()

    def _write(self, buf: bytes | bytearray) -> None:
        """Bulk-write a buffer of data bytes (faster than _dat in a loop)."""
        self._dc.high()
        self._ce.low()
        self._spi.write(buf)
        self._ce.high()

    # ── Window / RAM helpers ──────────────────────────────────────────────────

    def _set_window(self, x0: int, y0: int, x1: int, y1: int) -> None:
        """
        Define the rectangular region that subsequent pixel data will fill.
        All draw operations call this internally — you do not need to call it
        yourself.
        """
        o = self._offset
        self._cmd(_CASET)
        self._dat(0x00)
        self._dat(x0 + o)
        self._dat(0x00)
        self._dat(x1 + o)
        self._cmd(_RASET)
        self._dat(0x00)
        self._dat(y0 + o)
        self._dat(0x00)
        self._dat(y1 + o)
        self._cmd(_RAMWR)

    # ── Public API ────────────────────────────────────────────────────────────

    def begin(self) -> None:
        """
        Reset and initialise the display.
        Must be called once before any drawing operation.
        """
        # Hardware reset
        self._rst.low()
        time.sleep_ms(50)
        self._rst.high()
        time.sleep_ms(50)

        # Init sequence — see ST7735 datasheet sections 8.4 – 8.8
        self._cmd(0x01)
        time.sleep_ms(150)  # software reset
        self._cmd(0x11)
        time.sleep_ms(255)  # sleep out

        self._cmd(_FRMCTR1)
        self._dat(0x01)
        self._dat(0x2C)
        self._dat(0x2D)
        self._cmd(_FRMCTR2)
        self._dat(0x01)
        self._dat(0x2C)
        self._dat(0x2D)
        self._cmd(_FRMCTR3)
        self._dat(0x01)
        self._dat(0x2C)
        self._dat(0x2D)
        self._dat(0x01)
        self._dat(0x2C)
        self._dat(0x2D)

        self._cmd(_INVCTR)
        self._dat(0x07)

        self._cmd(_PWCTR1)
        self._dat(0xA2)
        self._dat(0x02)
        self._dat(0x84)
        self._cmd(_PWCTR2)
        self._dat(0xC5)
        self._cmd(_PWCTR3)
        self._dat(0x0A)
        self._dat(0x00)
        self._cmd(_PWCTR4)
        self._dat(0x8A)
        self._dat(0x2A)
        self._cmd(_PWCTR5)
        self._dat(0x8A)
        self._dat(0xEE)
        self._cmd(_VMCTR1)
        self._dat(0x0E)

        self._cmd(_INVOFF)

        self._cmd(_COLMOD)
        self._dat(0x05)  # 16-bit colour

        # Full-screen address window
        self._cmd(_CASET)
        self._dat(0x00)
        self._dat(0x00)
        self._dat(0x00)
        self._dat(0x7F)
        self._cmd(_RASET)
        self._dat(0x00)
        self._dat(0x00)
        self._dat(0x00)
        self._dat(0x9F)

        # Gamma tables
        self._cmd(_GMCTRP1)
        for v in (
            0x02,
            0x1C,
            0x07,
            0x12,
            0x37,
            0x32,
            0x29,
            0x2D,
            0x29,
            0x25,
            0x2B,
            0x39,
            0x00,
            0x01,
            0x03,
            0x10,
        ):
            self._dat(v)
        self._cmd(_GMCTRN1)
        for v in (
            0x03,
            0x1D,
            0x07,
            0x06,
            0x2E,
            0x2C,
            0x29,
            0x2D,
            0x2E,
            0x2E,
            0x37,
            0x3F,
            0x00,
            0x00,
            0x02,
            0x10,
        ):
            self._dat(v)

        self._cmd(0x13)
        time.sleep_ms(10)  # normal display on
        self._cmd(0x29)
        time.sleep_ms(100)  # display on

        # Apply color mode (RGB vs BGR)
        self._cmd(_MADCTL)
        self._dat(0xC0 | self._color_mode)

    def color(self, r: int, g: int, b: int) -> int:
        """
        Convert 8-bit RGB values to a 16-bit RGB565 integer.

        Usage:
            red   = tft.color(255, 0, 0)
            green = tft.color(0, 255, 0)
            white = tft.color(255, 255, 255)
        """
        return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)

    def set_color(self, fg: int, bg: int) -> None:
        """
        Set the foreground and background colours used by draw_text().

        Args:
            fg: Foreground (text) colour as RGB565 int.
            bg: Background colour as RGB565 int.

        Usage:
            tft.set_color(tft.color(255,255,255), tft.color(0,0,0))
        """
        self._fg = fg
        self._bg = bg

    def fill_screen(self, color: int) -> None:
        """
        Fill the entire screen with a single colour.

        Args:
            color: RGB565 colour value.

        Usage:
            tft.fill_screen(tft.color(0, 0, 0))  # black screen
        """
        self._set_window(0, 0, self._width - 1, self._height - 1)
        # Write two bytes per pixel; chunk into 128-pixel rows to stay in RAM
        row = bytes([color >> 8, color & 0xFF]) * self._width
        for _ in range(self._height):
            self._write(row)

    def draw_pixel(self, x: int, y: int, color: int) -> None:
        """
        Draw a single pixel at (x, y).

        Args:
            x:     Horizontal position (0 = left edge).
            y:     Vertical position   (0 = top edge).
            color: RGB565 colour value.

        Usage:
            tft.draw_pixel(64, 80, tft.color(255, 0, 0))  # red dot at centre
        """
        if x < 0 or x >= self._width or y < 0 or y >= self._height:
            return
        self._set_window(x, y, x, y)
        self._write(bytearray([color >> 8, color & 0xFF]))

    def draw_char(self, x: int, y: int, ch: str) -> None:
        """
        Draw a single character using the 5×7 bitmap font.

        Requires the file  font5x7.fnt  to be present on the Pico's flash
        filesystem (copy it alongside this file).  Characters are rendered as
        6×8 pixel cells (5 wide + 1 pixel spacing column).

        Args:
            x:  Left edge of the character cell.
            y:  Top edge of the character cell.
            ch: A single ASCII character (space–tilde supported).

        Usage:
            tft.draw_char(10, 10, "A")
        """
        fp = (ord(ch) - 0x20) * 5
        with open("font5x7.fnt", "rb") as f:
            f.seek(fp)
            buf = bytearray(f.read(5))
        buf.append(0)  # spacing column

        # Build a 6×8 pixel image (width=6, height=8)
        cell = bytearray(6 * 8 * 2)
        idx = 0
        for row in range(8):
            for col in range(6):
                if (buf[col] >> row) & 1:
                    c = self._fg
                else:
                    c = self._bg
                cell[idx] = c >> 8
                cell[idx + 1] = c & 0xFF
                idx += 2

        self._set_window(x, y, x + 5, y + 7)
        self._write(cell)

    def draw_text(self, x: int, y: int, text: str) -> None:
        """
        Draw a string of characters starting at (x, y).

        Each character is 6 pixels wide so 21 characters fit across the
        128-pixel wide display in portrait mode.  Long strings that extend
        past the right edge are simply clipped.

        Args:
            x:    Left edge of the first character.
            y:    Top edge of the text row.
            text: The string to render.

        Usage:
            tft.set_color(tft.color(255,255,0), tft.color(0,0,128))
            tft.draw_text(4, 10, "Hello, Pico!")
        """
        for ch in text:
            if x >= self._width:
                break
            self.draw_char(x, y, ch)
            x += 6

    def set_rotation(self, rotation: int) -> None:
        """
        Rotate the display output.

        Args:
            rotation: 0 = portrait (default, 128×160)
                      1 = landscape right  (160×128)
                      2 = portrait inverted (128×160)
                      3 = landscape left   (160×128)

        Usage:
            tft.set_rotation(1)  # landscape
        """
        rotation = rotation % 4
        self._cmd(_MADCTL)
        if rotation == 0:
            self._dat(_MX | _MY | self._color_mode)
            self._width, self._height = _TFT_W, _TFT_H
        elif rotation == 1:
            self._dat(_MY | _MV | self._color_mode)
            self._width, self._height = _TFT_H, _TFT_W
        elif rotation == 2:
            self._dat(self._color_mode)
            self._width, self._height = _TFT_W, _TFT_H
        elif rotation == 3:
            self._dat(_MX | _MV | self._color_mode)
            self._width, self._height = _TFT_H, _TFT_W
