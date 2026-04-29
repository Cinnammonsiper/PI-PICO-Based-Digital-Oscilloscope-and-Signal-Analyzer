class Vector2D:
    """
    Simple 2D integer point used by RenderEngine for waveform line-filling.
    """

    def __init__(self, x: int, y: int) -> None:
        self.x = x
        self.y = y

    def distance_to_squared(self, point: "Vector2D") -> int:
        """
        Squared Euclidean distance to another point.
        Avoids sqrt — use only for threshold comparisons, not true distance.
        """
        return (self.x - point.x) ** 2 + (self.y - point.y) ** 2
