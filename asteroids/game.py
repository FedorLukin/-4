"""Игровая логика астероидов."""
from dataclasses import dataclass
from math import cos, hypot, pi, sin

from .ball import Ball
from .simulation import Settings, Simulation
from .tree import Rect


@dataclass
class Ship:
    """Корабль игрока."""

    x: float
    y: float
    angle: float = -pi / 2
    radius: float = 12


class Game:
    """Управление кораблём, снарядами и состоянием игры."""

    def __init__(self, settings: Settings) -> None:
        """Создать новую игру."""
        self.simulation = Simulation(settings)
        self.ship = Ship(settings.width / 2, settings.height / 2)
        self.bullets: list[Ball] = []
        self.lives = 3
        self.score = 0
        self.shield = 2.0
        self.cooldown = 0.0

    @property
    def finished(self) -> bool:
        """Проверить завершение игры."""
        return self.lives == 0 or not self.simulation.balls

    def _hits(self, x: float, y: float, radius: float) -> list[int]:
        reach = radius + self.simulation.settings.max_radius
        area = Rect(x - reach, y - reach, 2 * reach, 2 * reach)
        balls = self.simulation.balls
        return [p.value for p in self.simulation.tree.query(area)
                if hypot(x - balls[p.value].x, y - balls[p.value].y)
                <= radius + balls[p.value].radius]

    def _move_ship(self, dt: float, keys: set[str]) -> None:
        ship = self.ship
        settings = self.simulation.settings
        ship.angle += 3 * dt * (('right' in keys) - ('left' in keys))
        distance = 220 * dt * (('up' in keys) - ('down' in keys))
        ship.x += distance * cos(ship.angle)
        ship.y += distance * sin(ship.angle)
        ship.x = max(ship.radius, min(settings.width - ship.radius, ship.x))
        ship.y = max(ship.radius, min(settings.height - ship.radius, ship.y))
        if 'space' in keys and self.cooldown <= 0:
            dx, dy = cos(ship.angle), sin(ship.angle)
            self.bullets.append(Ball(ship.x + 14 * dx, ship.y + 14 * dy,
                                     3, 420 * dx, 420 * dy))
            self.cooldown = 0.18

    def _move_bullets(self, dt: float) -> None:
        settings = self.simulation.settings
        remaining = []
        destroyed: set[int] = set()
        for bullet in self.bullets:
            bullet.move(dt)
            if not (0 <= bullet.x <= settings.width
                    and 0 <= bullet.y <= settings.height):
                continue
            hits = self._hits(bullet.x, bullet.y, bullet.radius)
            target = next((i for i in hits if i not in destroyed), None)
            if target is None:
                remaining.append(bullet)
            else:
                destroyed.add(target)
        self.bullets = remaining
        self.score += 100 * len(destroyed)
        self.simulation.remove_balls(destroyed)

    def step(self, dt: float, keys: set[str]) -> None:
        """Обновить игру малыми физическими подшагами."""
        while dt > 0 and not self.finished:
            delta = min(dt, 0.002)
            dt -= delta
            self.shield = max(0.0, self.shield - delta)
            self.cooldown -= delta
            self._move_ship(delta, keys)
            self.simulation.step(delta)
            self._move_bullets(delta)
            if self.shield == 0 and self._hits(
                    self.ship.x, self.ship.y, self.ship.radius):
                self.lives -= 1
                self.shield = 2.0
