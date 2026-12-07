"""Модель движущегося шара."""
from dataclasses import dataclass
from math import pi


@dataclass(eq=False)
class Ball:
    """Шар с координатами, радиусом и скоростью."""

    x: float
    y: float
    radius: float
    vx: float
    vy: float

    @property
    def mass(self) -> float:
        """Вернуть массу, равную площади круга."""
        return pi * self.radius ** 2

    def move(self, dt: float) -> None:
        """Переместить шар за интервал времени."""
        self.x += self.vx * dt
        self.y += self.vy * dt
