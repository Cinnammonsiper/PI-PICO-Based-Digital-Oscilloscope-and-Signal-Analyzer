from machine import Pin
import time

class Button:
    def __init__(self, pin_num, long_press_ms=600, double_click_ms=300, debounce_ms=50):
        self.pin = Pin(pin_num, Pin.IN, Pin.PULL_UP)

        # Timing config
        self.long_press_ms = long_press_ms
        self.double_click_ms = double_click_ms
        self.debounce_ms = debounce_ms

        # Internal state
        self._last_state = 1
        self._last_debounce_time = 0

        self._press_time = 0
        self._release_time = 0

        self._click_count = 0
        self._last_click_time = 0

        self._event = None

    def update(self):
        """Call this frequently (e.g. every 5–10ms)"""
        now = time.ticks_ms()
        state = self.pin.value()

        # Debounce check
        if state != self._last_state:
            if time.ticks_diff(now, self._last_debounce_time) > self.debounce_ms:
                self._last_debounce_time = now
                self._last_state = state

                if state == 0:  # Pressed
                    self._press_time = now

                else:  # Released
                    press_duration = time.ticks_diff(now, self._press_time)

                    if press_duration >= self.long_press_ms:
                        self._event = "LONG_PRESS"
                        self._click_count = 0
                    else:
                        self._click_count += 1
                        self._last_click_time = now

        # Handle single / double click timeout
        if self._click_count > 0:
            if time.ticks_diff(now, self._last_click_time) > self.double_click_ms:
                if self._click_count == 1:
                    self._event = "SINGLE_CLICK"
                elif self._click_count >= 2:
                    self._event = "DOUBLE_CLICK"

                self._click_count = 0

    def check(self):
        """Returns event once, then clears it"""
        event = self._event
        self._event = None
        return event