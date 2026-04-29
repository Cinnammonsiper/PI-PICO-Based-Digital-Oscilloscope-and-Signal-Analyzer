from machine import Pin, ADC
from Button import Button
from RenderEngine import RenderEngine
from DataAnalyzer import DataAnalyzer
import time

# ── Buffer ────────────────────────────────────────────────────────────────────
BUFFER_SIZE = 840

# ── Raw ADC thresholds (16-bit, 0-65535) ─────────────────────────────────────
ZERO_THRESHOLD = 2000   # ~0.1 V
WARN_THRESHOLD = 55600  # ~2.8 V
MAX_THRESHOLD = 63536   # ~3.2 V

# ── Calibration ───────────────────────────────────────────────────────────────
CALIBRATION_SAMPLES = 200
CALIBRATION_VOLTAGE = 3.3  # known reference voltage applied during cal (V)
ADC_VREF = 3.3  # ADC full-scale reference voltage (V)
ADC_FULL_SCALE = 65535  # 16-bit ADC maximum count

# ── Sampling rate estimate ────────────────────────────────────────────────────
# The capture loop runs as fast as the Pico allows (~20 000 – 50 000 Sa/s on
# MicroPython).  Set this to a measured value if you need accurate frequency
# readings.  A simple way to measure it: time BUFFER_SIZE reads with
# time.ticks_us() and compute rate = BUFFER_SIZE / elapsed_seconds.
SAMPLE_RATE_HZ: float = 30_000.0

# Buffer values are stored as integer millivolts → scale to volts = 0.001
SCALE_FACTOR: float = 0.001


class WaveFormAnalyzer:
    """
    Waveform analyser for 0-20 V signals on a Raspberry Pi Pico.

    All user feedback is shown on the ST7735 TFT.  No serial prints in
    normal operation.

    Hardware flow
    ─────────────
    1. wait_for_start()     "Adjust pot..."   / "Signal not 0!"
    2. measure_loop()       "Measuring..."    / "Overvoltage!"
    3. calibrate_divider()  "Calibrating..."  / "Cal failed!"
    4. capture_waveform()   "Capturing..."
    5. view_loop()          waveform ↔ stats  (toggled by start_button)

    Button map — view_loop
    ──────────────────────
    start_button   SINGLE_CLICK  → toggle between waveform and stats screen
    zoom_button    SINGLE_CLICK  → cycle zoom level  (waveform mode only)
    step_button    SINGLE_CLICK  → pan right         (waveform mode only)
    step_button    LONG_PRESS    → pan left           (waveform mode only)
    measure_button DOUBLE_CLICK  → restart the full measurement cycle

    Stats screen
    ────────────
    Pressing start_button once replaces the waveform with a full-screen
    analysis card showing:
        Freq, Vmax, Vmin, Vpp, Vrms
    Pressing start_button again returns to the waveform.
    Zoom and pan are disabled while the stats screen is active.
    """

    def __init__(self) -> None:
        # ── Buttons ───────────────────────────────────────────────────────────
        self.start_button = Button(12)
        self.measure_button = Button(13)
        self.zoom_button = Button(14)
        self.step_button = Button(15)

        # ── Hardware ──────────────────────────────────────────────────────────
        self.relay = Pin(16, Pin.OUT)
        self.warn_led = Pin(11, Pin.OUT)
        self.builtin_led = Pin(25, Pin.OUT)
        self.adc = ADC(1)

        # ── Subsystems ────────────────────────────────────────────────────────
        self.engine = RenderEngine()
        self.analyzer = DataAnalyzer(
            sample_rate_hz=SAMPLE_RATE_HZ,
            scale_factor=SCALE_FACTOR,
        )

        # ── Sample buffer ─────────────────────────────────────────────────────
        self.readings_buffer: list[int] = [0] * BUFFER_SIZE

        # ── State ─────────────────────────────────────────────────────────────
        self._divider_ratio: float = 1.0  # set by calibrate_divider()
        self._analysis: dict = {}  # set by capture_waveform()

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _raw_to_volts(self, raw: int) -> float:
        """
        Convert a 16-bit ADC count to true input voltage in volts.

            adc_v      = (raw / 65535) × 3.3
            true_input = adc_v / divider_ratio
        """
        adc_v = (raw / ADC_FULL_SCALE) * ADC_VREF
        return adc_v / self._divider_ratio

    # ── Stage 1 ───────────────────────────────────────────────────────────────

    def wait_for_start(self) -> None:
        """
        Show "Adjust pot..." and wait for start_button while ADC is near zero.

        Clicking when the signal is not near zero shows "Signal not 0!" for
        1.2 s then returns to the prompt, protecting the ADC on relay close.
        """
        self.engine.draw_text("Adjust pot...")

        while True:
            self.start_button.update()

            if self.start_button.check() == "SINGLE_CLICK":
                if self.adc.read_u16() < ZERO_THRESHOLD:
                    return
                self.engine.draw_text("Signal not 0!", self.engine.white)
                time.sleep_ms(1200)
                self.engine.draw_text("Adjust pot...")

            time.sleep_ms(10)

    # ── Stage 2 ───────────────────────────────────────────────────────────────

    def measure_loop(self) -> bool:
        """
        Close relay, show "Measuring...", track ADC continuously.

        Returns True  when user clicks measure_button (clean stop).
        Returns False on over-voltage (relay opened, "Overvoltage!" shown).
        """
        self.engine.draw_text("Measuring...")
        self.relay.value(1)

        max_value = 0
        index = 0

        while True:
            self.measure_button.update()
            value = self.adc.read_u16()

            if index < BUFFER_SIZE:
                self.readings_buffer[index] = value
                index += 1

            if value > max_value:
                max_value = value

            if max_value >= WARN_THRESHOLD:
                self.warn_led.value(1)

            if value > MAX_THRESHOLD:
                self.relay.value(0)
                self.warn_led.value(0)
                self.engine.draw_text("Overvoltage!", self.engine.white)
                time.sleep_ms(1500)
                return False

            if self.measure_button.check() == "SINGLE_CLICK":
                self.relay.value(0)
                self.warn_led.value(0)
                return True

            time.sleep_ms(5)

    # ── Stage 3 ───────────────────────────────────────────────────────────────

    def calibrate_divider(self) -> None:
        """
        Show "Calibrating...", apply 3.3 V through divider, average
        CALIBRATION_SAMPLES reads and compute the divider attenuation ratio.

        ratio = adc_voltage / CALIBRATION_VOLTAGE

        On a zero read the previous ratio is kept and "Cal failed!" shown.
        """
        self.engine.draw_text("Calibrating...")

        self.relay.value(0)
        time.sleep_ms(100)
        total = 0
        for _ in range(CALIBRATION_SAMPLES):
            total += self.adc.read_u16()
        avg_raw = total / CALIBRATION_SAMPLES

        adc_v = (avg_raw / ADC_FULL_SCALE) * ADC_VREF

        if adc_v > 0:
            self._divider_ratio = adc_v / CALIBRATION_VOLTAGE
        else:
            self.engine.draw_text("Cal failed!", self.engine.white)
            time.sleep_ms(1200)

        self.relay.value(0)
        time.sleep_ms(10)

    # ── Stage 4 ───────────────────────────────────────────────────────────────

    def capture_waveform(self) -> None:
        """
        Show "Capturing...", close relay, take BUFFER_SIZE ADC samples as fast
        as possible (no sleep in hot loop), scale to millivolts of true input,
        run DataAnalyzer, then hand the buffer to RenderEngine.

        Stores the analysis results in self._analysis for view_loop().
        """
        self.engine.draw_text("Capturing...")
        self.relay.value(1)
        time.sleep_ms(1000)

        # ── Hot capture loop — no branches, no sleep ──────────────────────────
        for i in range(BUFFER_SIZE):
            raw = self.adc.read_u16()
            self.readings_buffer[i] = int(self._raw_to_volts(raw) * 1000)

        self.relay.value(0)

        # ── Analysis (run once, results reused in view_loop) ──────────────────
        self.engine.draw_text("Analyzing...")
        try:
            self._analysis = self.analyzer.analyze(self.readings_buffer)
        except Exception:
            # If FFT fails (e.g. flat signal) store safe defaults
            self._analysis = {
                "frequency": 0.0,
                "v_max": 0.0,
                "v_min": 0.0,
                "v_pp": 0.0,
                "v_rms": 0.0,
            }

        # ── Hand buffer to RenderEngine ───────────────────────────────────────
        self.engine.load_buffer(self.readings_buffer)

    # ── Stage 5 ───────────────────────────────────────────────────────────────

    def view_loop(self) -> None:
        """
        Interactive display loop.  Two modes toggled by start_button:

        WAVEFORM mode (default)
            start_button   SINGLE_CLICK  → switch to STATS mode
            zoom_button    SINGLE_CLICK  → cycle zoom, re-render
            step_button    SINGLE_CLICK  → pan right,  re-render
            step_button    LONG_PRESS    → pan left,   re-render
            measure_button DOUBLE_CLICK  → restart cycle

        STATS mode
            start_button   SINGLE_CLICK  → return to WAVEFORM mode
            All other buttons ignored (except measure DOUBLE_CLICK restart)

        The analysis card (draw_stats) is rendered once on entry to stats
        mode and not redrawn until toggled back and forth.
        """
        # ── Initial waveform render ───────────────────────────────────────────
        self.engine.generate_graph()
        self.engine.render_from_graph()

        # True = showing stats card;  False = showing waveform
        showing_stats: bool = False

        while True:
            # Update all buttons every iteration
            self.start_button.update()
            self.zoom_button.update()
            self.step_button.update()
            self.measure_button.update()

            start_event = self.start_button.check()
            zoom_event = self.zoom_button.check()
            step_event = self.step_button.check()
            measure_event = self.measure_button.check()

            # ── Restart (always available in both modes) ──────────────────────
            if measure_event == "DOUBLE_CLICK":
                return  # back to run() → wait_for_start()

            # ── Toggle waveform ↔ stats ───────────────────────────────────────
            if start_event == "SINGLE_CLICK":
                if showing_stats:
                    # Return to waveform
                    showing_stats = False
                    self.engine.generate_graph()
                    self.engine.render_from_graph()
                else:
                    print(self._analysis)
                    # Switch to stats card
                    showing_stats = True
                    self.engine.draw_stats(self._analysis)

                # After a mode switch ignore any other events this iteration
                time.sleep_ms(10)
                continue

            # ── Waveform controls (ignored in stats mode) ─────────────────────
            if not showing_stats:
                redraw = False

                if zoom_event == "SINGLE_CLICK":
                    self.engine.cycle_zoom()
                    redraw = True

                elif step_event == "SINGLE_CLICK":
                    self.engine.pan_right()
                    redraw = True

                elif step_event == "LONG_PRESS":
                    self.engine.pan_left()
                    redraw = True

                if redraw:
                    self.engine.generate_graph()
                    self.engine.render_from_graph()

            time.sleep_ms(10)

    # ── Main run loop ─────────────────────────────────────────────────────────

    def run(self) -> None:
        """
        Top-level state machine.  Runs forever.

            wait_for_start()    "Adjust pot..."
            measure_loop()      "Measuring..."   → abort on over-voltage
            calibrate_divider() "Calibrating..."
            capture_waveform()  "Capturing..." → "Analyzing..."
            view_loop()         waveform / stats  → DOUBLE_CLICK restarts
        """
        self.builtin_led.value(1)

        while True:
            self.wait_for_start()

            if not self.measure_loop():
                self.engine.draw_text("Restarting...")
                time.sleep_ms(1000)
                continue

            self.calibrate_divider()
            self.capture_waveform()
            self.view_loop()


# ── Entry point ───────────────────────────────────────────────────────────────
analyzer = WaveFormAnalyzer()
analyzer.run()
