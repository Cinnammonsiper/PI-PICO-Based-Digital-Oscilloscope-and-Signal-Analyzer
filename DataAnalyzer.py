import math

class DataAnalyzer:
    def __init__(self, sample_rate_hz: float, scale_factor: float):
        self.sample_rate = sample_rate_hz
        self.scale = scale_factor

    def _zero_crossing_frequency(self, data: list) -> float:
        if len(data) < 2:
            return 0.0

        mean = sum(data) / len(data)

        crossings = []
        prev = data[0] - mean

        for i in range(1, len(data)):
            curr = data[i] - mean
            if (prev <= 0 and curr > 0) or (prev >= 0 and curr < 0):
                crossings.append(i)
            prev = curr

        if len(crossings) < 2:
            return 0.0

        periods = []
        for i in range(1, len(crossings)):
            periods.append(crossings[i] - crossings[i - 1])

        if not periods:
            return 0.0

        avg_half = sum(periods) / len(periods)
        full_period = 2 * avg_half

        if full_period == 0:
            return 0.0

        return self.sample_rate / full_period

    def analyze(self, data: list) -> dict:
        if not data:
            return {
                "frequency": 0.0,
                "v_max": 0.0,
                "v_min": 0.0,
                "v_pp": 0.0,
                "v_rms": 0.0,
            }

        raw_max = max(data)
        raw_min = min(data)

        v_max = raw_max * self.scale
        v_min = raw_min * self.scale
        v_pp = v_max - v_min

        mean = sum(data) / len(data)
        v_rms = math.sqrt(sum((x - mean) ** 2 for x in data) / len(data)) * self.scale

        frequency = self._zero_crossing_frequency(data)

        return {
            "frequency": frequency,
            "v_max": v_max,
            "v_min": v_min,
            "v_pp": v_pp,
            "v_rms": v_rms,
        }