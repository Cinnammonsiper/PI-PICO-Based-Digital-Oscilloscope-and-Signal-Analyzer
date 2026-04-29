from machine import Pin, SoftSPI
from ST7735 import ST7735

# ── Display constants ─────────────────────────────────────────────────────────
SCREEN_WIDTH: int = 160
SCREEN_HEIGHT: int = 128

# Padding so the waveform never touches the screen edges (pixels)
WAVEFORM_PAD: int = 5
WAVE_TOP: int = WAVEFORM_PAD
WAVE_BOTTOM: int = SCREEN_HEIGHT - 1 - WAVEFORM_PAD
WAVE_HEIGHT: int = WAVE_BOTTOM - WAVE_TOP

# ── SPI bus ───────────────────────────────────────────────────────────────────
SPI = SoftSPI(
    baudrate=2000000,
    polarity=0,
    phase=0,
    sck=Pin(2),
    mosi=Pin(1),
    miso=Pin(12),
)

# ── Minimal 5 × 7 bitmap font  (printable ASCII 32-126) ──────────────────────
# Each character = 5 bytes; byte N = column N; bit 0 = top pixel of column.
_FONT_WIDTH: int = 5
_FONT_HEIGHT: int = 7
_FONT_START: int = 32

# fmt: off
_FONT_DATA = (
    b'\x00\x00\x00\x00\x00',  # 32  space
    b'\x00\x00\x5F\x00\x00',  # 33  !
    b'\x00\x07\x00\x07\x00',  # 34  "
    b'\x14\x7F\x14\x7F\x14',  # 35  #
    b'\x24\x2A\x7F\x2A\x12',  # 36  $
    b'\x23\x13\x08\x64\x62',  # 37  %
    b'\x36\x49\x55\x22\x50',  # 38  &
    b'\x00\x05\x03\x00\x00',  # 39  '
    b'\x00\x1C\x22\x41\x00',  # 40  (
    b'\x00\x41\x22\x1C\x00',  # 41  )
    b'\x08\x2A\x1C\x2A\x08',  # 42  *
    b'\x08\x08\x3E\x08\x08',  # 43  +
    b'\x00\x50\x30\x00\x00',  # 44  ,
    b'\x08\x08\x08\x08\x08',  # 45  -
    b'\x00\x60\x60\x00\x00',  # 46  .
    b'\x20\x10\x08\x04\x02',  # 47  /
    b'\x3E\x51\x49\x45\x3E',  # 48  0
    b'\x00\x42\x7F\x40\x00',  # 49  1
    b'\x42\x61\x51\x49\x46',  # 50  2
    b'\x21\x41\x45\x4B\x31',  # 51  3
    b'\x18\x14\x12\x7F\x10',  # 52  4
    b'\x27\x45\x45\x45\x39',  # 53  5
    b'\x3C\x4A\x49\x49\x30',  # 54  6
    b'\x01\x71\x09\x05\x03',  # 55  7
    b'\x36\x49\x49\x49\x36',  # 56  8
    b'\x06\x49\x49\x29\x1E',  # 57  9
    b'\x00\x36\x36\x00\x00',  # 58  :
    b'\x00\x56\x36\x00\x00',  # 59  ;
    b'\x00\x08\x14\x22\x41',  # 60  <
    b'\x14\x14\x14\x14\x14',  # 61  =
    b'\x41\x22\x14\x08\x00',  # 62  >
    b'\x02\x01\x51\x09\x06',  # 63  ?
    b'\x32\x49\x79\x41\x3E',  # 64  @
    b'\x7E\x11\x11\x11\x7E',  # 65  A
    b'\x7F\x49\x49\x49\x36',  # 66  B
    b'\x3E\x41\x41\x41\x22',  # 67  C
    b'\x7F\x41\x41\x22\x1C',  # 68  D
    b'\x7F\x49\x49\x49\x41',  # 69  E
    b'\x7F\x09\x09\x09\x01',  # 70  F
    b'\x3E\x41\x49\x49\x7A',  # 71  G
    b'\x7F\x08\x08\x08\x7F',  # 72  H
    b'\x00\x41\x7F\x41\x00',  # 73  I
    b'\x20\x40\x41\x3F\x01',  # 74  J
    b'\x7F\x08\x14\x22\x41',  # 75  K
    b'\x7F\x40\x40\x40\x40',  # 76  L
    b'\x7F\x02\x0C\x02\x7F',  # 77  M
    b'\x7F\x04\x08\x10\x7F',  # 78  N
    b'\x3E\x41\x41\x41\x3E',  # 79  O
    b'\x7F\x09\x09\x09\x06',  # 80  P
    b'\x3E\x41\x51\x21\x5E',  # 81  Q
    b'\x7F\x09\x19\x29\x46',  # 82  R
    b'\x46\x49\x49\x49\x31',  # 83  S
    b'\x01\x01\x7F\x01\x01',  # 84  T
    b'\x3F\x40\x40\x40\x3F',  # 85  U
    b'\x1F\x20\x40\x20\x1F',  # 86  V
    b'\x3F\x40\x38\x40\x3F',  # 87  W
    b'\x63\x14\x08\x14\x63',  # 88  X
    b'\x07\x08\x70\x08\x07',  # 89  Y
    b'\x61\x51\x49\x45\x43',  # 90  Z
    b'\x00\x7F\x41\x41\x00',  # 91  [
    b'\x02\x04\x08\x10\x20',  # 92  backslash
    b'\x00\x41\x41\x7F\x00',  # 93  ]
    b'\x04\x02\x01\x02\x04',  # 94  ^
    b'\x40\x40\x40\x40\x40',  # 95  _
    b'\x00\x01\x02\x04\x00',  # 96  `
    b'\x20\x54\x54\x54\x78',  # 97  a
    b'\x7F\x48\x44\x44\x38',  # 98  b
    b'\x38\x44\x44\x44\x20',  # 99  c
    b'\x38\x44\x44\x48\x7F',  # 100 d
    b'\x38\x54\x54\x54\x18',  # 101 e
    b'\x08\x7E\x09\x01\x02',  # 102 f
    b'\x0C\x52\x52\x52\x3E',  # 103 g
    b'\x7F\x08\x04\x04\x78',  # 104 h
    b'\x00\x44\x7D\x40\x00',  # 105 i
    b'\x20\x40\x44\x3D\x00',  # 106 j
    b'\x7F\x10\x28\x44\x00',  # 107 k
    b'\x00\x41\x7F\x40\x00',  # 108 l
    b'\x7C\x04\x18\x04\x78',  # 109 m
    b'\x7C\x08\x04\x04\x78',  # 110 n
    b'\x38\x44\x44\x44\x38',  # 111 o
    b'\x7C\x14\x14\x14\x08',  # 112 p
    b'\x08\x14\x14\x18\x7C',  # 113 q
    b'\x7C\x08\x04\x04\x08',  # 114 r
    b'\x48\x54\x54\x54\x20',  # 115 s
    b'\x04\x3F\x44\x40\x20',  # 116 t
    b'\x3C\x40\x40\x20\x7C',  # 117 u
    b'\x1C\x20\x40\x20\x1C',  # 118 v
    b'\x3C\x40\x30\x40\x3C',  # 119 w
    b'\x44\x28\x10\x28\x44',  # 120 x
    b'\x0C\x50\x50\x50\x3C',  # 121 y
    b'\x44\x64\x54\x4C\x44',  # 122 z
    b'\x00\x08\x36\x41\x00',  # 123 {
    b'\x00\x00\x7F\x00\x00',  # 124 |
    b'\x00\x41\x36\x08\x00',  # 125 }
    b'\x08\x08\x2A\x1C\x08',  # 126 ~
)
# fmt: on

# Row spacing for multi-line text: font height + 2 px gap between lines
_LINE_HEIGHT: int = _FONT_HEIGHT + 2  # = 9 px


def _normalize(value: int, minimum: int, maximum: int) -> float:
    span = maximum - minimum
    if span == 0:
        return 0.0
    return (value - minimum) / span


def _sample_to_y(sample: int, buf_min: int, buf_max: int) -> int:
    """
    Map a sample value into the padded waveform row range [WAVE_TOP, WAVE_BOTTOM].

    High sample → low Y (near top of screen).
    Low  sample → high Y (near bottom of screen).
    """
    normalised = _normalize(sample, buf_min, buf_max)
    y = WAVE_BOTTOM - int(normalised * WAVE_HEIGHT)
    return max(WAVE_TOP, min(WAVE_BOTTOM, y))


class RenderEngine:
    """
    ST7735 render engine: waveform display + text/stats renderer.

    ── Text helpers ──────────────────────────────────────────────────────────
    draw_text(msg)           Clear screen, print one centred line.
                             Used for pre-capture status messages.

    draw_stats(results)      Clear screen, print a formatted multi-line
                             stats card from a DataAnalyzer results dict.
                             Used by WaveFormAnalyzer.view_loop() stats mode.

    ── Waveform ──────────────────────────────────────────────────────────────
    load_buffer / generate_graph / render_from_graph  — normal capture path.
    Waveform is constrained to [WAVE_TOP, WAVE_BOTTOM] (5 px padding each side).

    ── Zoom levels (most zoomed-in → most zoomed-out) ────────────────────────
    0.25x → 0.5x → 1x → 2x → 3x → 4x → 5x
    zoom < 1  : linear interpolation between sparse samples
    zoom = 1  : one sample per column
    zoom > 1  : sample index advances by zoom (wider time window)
    """

    ZOOM_LEVELS: tuple = (0.25, 0.5, 1, 2, 3, 4, 5)
    DEFAULT_ZOOM_INDEX: int = 2  # 1x

    def __init__(self) -> None:
        self.screen: ST7735 = ST7735(SPI, rst=4, ce=0, dc=3)
        self.screen.begin()
        self.screen.set_rotation(1)

        self.black: int = self.screen.color(0, 0, 0)
        self.white: int = self.screen.color(255, 255, 255)
        self.green: int = self.screen.color(0, 255, 0)
        self.yellow: int = self.screen.color(255, 255, 0)
        self.cyan: int = self.screen.color(0, 255, 255)

        self.screen.fill_screen(self.black)

        self._buffer: list[int] = []
        self._buf_min: int = 0
        self._buf_max: int = 0
        self._zoom_idx: int = self.DEFAULT_ZOOM_INDEX
        self._offset: int = 0
        self._graph: list[int] = [0] * SCREEN_WIDTH

    # ── Zoom property ─────────────────────────────────────────────────────────

    @property
    def _zoom(self) -> float:
        return self.ZOOM_LEVELS[self._zoom_idx]

    # ── Low-level text primitives ─────────────────────────────────────────────

    def _draw_char(self, x: int, y: int, char: str, color: int) -> None:
        """
        Render a single 5×7 glyph at pixel (x, y) using `color`.

        Bits in each column byte: bit 0 = top row, bit 6 = bottom row.
        Only set bits are drawn (transparent background).
        """
        ci = ord(char)
        if ci < _FONT_START or ci > _FONT_START + len(_FONT_DATA) - 1:
            return
        col_data = _FONT_DATA[ci - _FONT_START]
        for col in range(_FONT_WIDTH):
            byte = col_data[col]
            for row in range(_FONT_HEIGHT):
                if byte & (1 << row):
                    px, py = x + col, y + row
                    if 0 <= px < SCREEN_WIDTH and 0 <= py < SCREEN_HEIGHT:
                        self.screen.draw_pixel(px, py, color)

    def _draw_line_at(self, x: int, y: int, text: str, color: int) -> None:
        """
        Draw a string starting at pixel (x, y) in `color`.
        Characters that would exceed the right edge are silently dropped.
        """
        char_w = _FONT_WIDTH + 1  # 5 glyph + 1 gap
        cx = x
        for ch in text:
            if cx + _FONT_WIDTH > SCREEN_WIDTH:
                break
            self._draw_char(cx, y, ch, color)
            cx += char_w

    # ── Public text helpers ───────────────────────────────────────────────────

    def draw_text(self, message: str, color: int = None) -> None:
        """
        Clear the screen and display one message centred horizontally and
        vertically.  For pre-capture status screens only.

        Args:
            message : ASCII string (printable chars 32-126).
            color   : 16-bit 565 color; defaults to white.
        """
        if color is None:
            color = self.white

        self.screen.fill_screen(self.black)

        char_w = _FONT_WIDTH + 1
        total_w = len(message) * char_w - 1
        sx = max(0, (SCREEN_WIDTH - total_w) // 2)
        sy = max(0, (SCREEN_HEIGHT - _FONT_HEIGHT) // 2)

        self._draw_line_at(sx, sy, message, color)

    def draw_stats(self, results: dict) -> None:
        """
        Clear the screen and render a formatted stats card from the dict
        returned by DataAnalyzer.analyze().

        Layout (each row is _LINE_HEIGHT = 9 px tall):
            Row 0  —  "== ANALYSIS ==" header  (yellow, centred)
            Row 1  —  "Freq: <value> Hz"        (cyan)
            Row 2  —  "Vmax: <value> V"         (white)
            Row 3  —  "Vmin: <value> V"         (white)
            Row 4  —  "Vpp:  <value> V"         (white)
            Row 5  —  "Vrms: <value> V"         (green)
            Row 7  —  "START to return"         (yellow, centred)

        Float values are formatted to 2 decimal places using a lightweight
        helper that avoids the overhead of str.format on MicroPython.

        Args:
            results : dict with keys frequency, v_max, v_min, v_pp, v_rms.
        """
        self.screen.fill_screen(self.black)

        def fmt(val: float, decimals: int = 2) -> str:
            """
            Lightweight float formatter for MicroPython.
            Avoids f-strings (not always available) and rounds correctly.
            Returns e.g. "3.14", "0.00", "1234.56".
            """
            factor = 10 ** decimals
            rounded = int(val * factor + 0.5)

            int_part = rounded // factor
            frac_part = rounded % factor

            frac_str = str(frac_part)
            while len(frac_str) < decimals:
                frac_str = "0" + frac_str

            return str(int_part) + "." + frac_str

        # Build the five data rows as (label, value_string, color) tuples.
        # Labels are left-padded to a fixed width so values align neatly.
        rows = [
            ("Freq: ", fmt(results.get("frequency", 0.0), 1) + " Hz", self.cyan),
            ("Vmax: ", fmt(results.get("v_max", 0.0)) + " V", self.white),
            ("Vmin: ", fmt(results.get("v_min", 0.0)) + " V", self.white),
            ("Vpp:  ", fmt(results.get("v_pp", 0.0)) + " V", self.white),
            ("Vrms: ", fmt(results.get("v_rms", 0.0)) + " V", self.green),
        ]

        # ── Header ────────────────────────────────────────────────────────────
        header = "== ANALYSIS =="
        char_w = _FONT_WIDTH + 1
        header_w = len(header) * char_w - 1
        hx = max(0, (SCREEN_WIDTH - header_w) // 2)
        self._draw_line_at(hx, 4, header, self.yellow)

        # ── Data rows  ────────────────────────────────────────────────────────
        # Each row starts at x=4 for a small left margin.
        # Label drawn in dim white, value drawn in the row's assigned color.
        left_margin = 4
        for i, (label, value, color) in enumerate(rows):
            y = 4 + _LINE_HEIGHT * (i + 2)  # +2 rows: header + blank gap
            # Draw the label in a slightly dimmed white so the value stands out
            self._draw_line_at(left_margin, y, label, self.white)
            # Draw the value immediately after the label
            label_px = left_margin + len(label) * char_w
            self._draw_line_at(label_px, y, value, color)

        # ── Footer hint ───────────────────────────────────────────────────────
        hint = "START to return"
        hint_w = len(hint) * char_w - 1
        hx2 = max(0, (SCREEN_WIDTH - hint_w) // 2)
        hy = SCREEN_HEIGHT - _LINE_HEIGHT - 3
        self._draw_line_at(hx2, hy, hint, self.yellow)

    # ── Buffer ────────────────────────────────────────────────────────────────

    def load_buffer(self, samples: list[int]) -> None:
        """Load sample buffer and pre-compute min/max. Resets offset to 0."""
        if not samples:
            return
        self._buffer = samples
        self._buf_min = min(samples)
        self._buf_max = max(samples)
        self._offset = 0

    # ── View helpers ──────────────────────────────────────────────────────────

    def _visible_sample_count(self) -> int:
        if self._zoom < 1.0:
            return max(1, int(SCREEN_WIDTH * self._zoom))
        return int(SCREEN_WIDTH / self._zoom)

    def _max_offset(self) -> int:
        return max(0, len(self._buffer) - self._visible_sample_count())

    def _sample_y(self, screen_x: int) -> int:
        """Direct sample lookup for zoom >= 1."""
        index = self._offset + int(screen_x * self._zoom)
        index = min(index, len(self._buffer) - 1)
        return _sample_to_y(self._buffer[index], self._buf_min, self._buf_max)

    # ── Graph cache ───────────────────────────────────────────────────────────

    def generate_graph(self) -> None:
        """
        Pre-compute self._graph: one Y pixel per screen column.

        zoom < 1  — Linear interpolation between anchor samples.
                    num_samples     = int(SCREEN_WIDTH * zoom)
                    cols_per_sample = SCREEN_WIDTH / num_samples
                    For column x:
                        anchor_pos = x / cols_per_sample
                        a = int(anchor_pos),  b = a + 1  (clamped)
                        t = anchor_pos - a               (0.0 … 1.0)
                        y = anchor_y[a] + t * (anchor_y[b] - anchor_y[a])

        zoom >= 1 — Direct: _sample_y(x) advances by zoom per column.

        Y values are clamped to [WAVE_TOP, WAVE_BOTTOM] in both paths.
        """
        if not self._buffer:
            return

        self._graph = [0] * SCREEN_WIDTH
        zoom = self._zoom

        if zoom < 1.0:
            num_samples: int = max(2, int(SCREEN_WIDTH * zoom))
            cols_per_sample: float = SCREEN_WIDTH / num_samples

            # Pre-compute Y anchor for each real sample
            anchor_y: list[int] = []
            for i in range(num_samples):
                idx = min(self._offset + i, len(self._buffer) - 1)
                anchor_y.append(
                    _sample_to_y(self._buffer[idx], self._buf_min, self._buf_max)
                )

            # Linearly interpolate between anchors for every column
            for x in range(SCREEN_WIDTH):
                anchor_pos: float = x / cols_per_sample
                a: int = int(anchor_pos)
                b: int = min(a + 1, num_samples - 1)
                t: float = anchor_pos - a
                y: int = int(anchor_y[a] + t * (anchor_y[b] - anchor_y[a]))
                self._graph[x] = max(WAVE_TOP, min(WAVE_BOTTOM, y))
        else:
            for x in range(SCREEN_WIDTH):
                self._graph[x] = self._sample_y(x)

    # ── Waveform render ───────────────────────────────────────────────────────

    def render_from_graph(self) -> None:
        """
        Clear the screen and paint the waveform from self._graph.

        Adjacent columns with differing Y values are connected vertically to
        avoid gaps on steep slopes.  All pixels clamped to [WAVE_TOP, WAVE_BOTTOM].
        """
        if not self._buffer:
            return

        self.screen.fill_screen(self.black)
        last_y: int = self._graph[0]

        for x in range(SCREEN_WIDTH):
            y: int = self._graph[x]
            y_diff: int = y - last_y

            if y_diff == 0:
                self.screen.draw_pixel(x, y, self.white)
            else:
                step: int = 1 if y_diff > 0 else -1
                fill_y: int = last_y
                while fill_y != y + step:
                    self.screen.draw_pixel(
                        x, max(WAVE_TOP, min(WAVE_BOTTOM, fill_y)), self.white
                    )
                    fill_y += step

            last_y = y

    # ── Zoom / Pan ────────────────────────────────────────────────────────────

    def cycle_zoom(self) -> None:
        """Step to next zoom level; wraps 5x → 0.25x."""
        self._zoom_idx = (self._zoom_idx + 1) % len(self.ZOOM_LEVELS)
        self._offset = min(self._offset, self._max_offset())

    def pan_right(self) -> None:
        """Shift view right by one screen-width of samples; wraps at end."""
        step = self._visible_sample_count()
        self._offset = (
            0 if self._offset + step > self._max_offset() else self._offset + step
        )

    def pan_left(self) -> None:
        """Shift view left by one screen-width of samples; clamps at 0."""
        self._offset = max(0, self._offset - self._visible_sample_count())
