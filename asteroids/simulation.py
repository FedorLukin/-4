"""Физика движения и столкновений шаров."""
from dataclasses import dataclass
from math import ceil, cos, hypot, pi, sin
from random import uniform

from .ball import Ball
from .tree import Point, QuadTree, Rect


@dataclass(frozen=True)
class Settings:
    """Параметры моделирования."""

    count: int = 40
    width: int = 800
    height: int = 500
    min_radius: float = 8
    max_radius: float = 20
    min_speed: float = 40
    max_speed: float = 150
    capacity: int = 1

    def validate(self) -> None:
        """Проверить допустимость параметров."""
        if not 1 <= self.capacity <= 16:
            raise ValueError('Вместимость узла: от 1 до 16')
        if not 1 <= self.count <= 500:
            raise ValueError('Количество шаров: от 1 до 500')
        if not (100 <= self.width <= 1600
                and 100 <= self.height <= 1000):
            raise ValueError('Размеры области: 100–1600 на 100–1000')
        if not (1 <= self.min_radius <= self.max_radius
                < min(self.width, self.height) / 2):
            raise ValueError('Некорректный диапазон радиусов')
        if not 0 <= self.min_speed <= self.max_speed <= 1000:
            raise ValueError('Некорректный диапазон скоростей (0–1000)')


def resolve_collision(first: Ball, second: Ball) -> None:
    """Развести пересекающиеся шары и применить упругий импульс."""
    dx, dy = second.x - first.x, second.y - first.y
    distance = hypot(dx, dy)
    overlap = first.radius + second.radius - distance
    if overlap < 0:
        return
    nx, ny = (dx / distance, dy / distance) if distance else (1.0, 0.0)
    inv_first, inv_second = 1 / first.mass, 1 / second.mass
    total = inv_first + inv_second
    first.x -= nx * overlap * inv_first / total
    first.y -= ny * overlap * inv_first / total
    second.x += nx * overlap * inv_second / total
    second.y += ny * overlap * inv_second / total
    relative = (second.vx - first.vx) * nx + (second.vy - first.vy) * ny
    if relative >= 0:
        return
    impulse = -2 * relative / total
    first.vx -= impulse * nx * inv_first
    first.vy -= impulse * ny * inv_first
    second.vx += impulse * nx * inv_second
    second.vy += impulse * ny * inv_second


class Simulation:
    """Управление состоянием физической модели."""

    def __init__(self, settings: Settings) -> None:
        """Инициализировать объект."""
        settings.validate()
        self.settings = settings
        self.balls: list[Ball] = []
        self.tree: QuadTree[int] = self._new_tree()
        self._generate()

    def _new_tree(self) -> QuadTree[int]:
        return QuadTree(
            Rect(0, 0, self.settings.width, self.settings.height),
            capacity=self.settings.capacity,
        )

    def _area(self, ball: Ball) -> Rect:
        reach = ball.radius + self.settings.max_radius
        return Rect(ball.x - reach, ball.y - reach, 2 * reach, 2 * reach)

    def _generate(self) -> None:
        settings = self.settings
        for index in range(settings.count):
            radius = uniform(settings.min_radius, settings.max_radius)
            for _ in range(1000):
                x = uniform(radius, settings.width - radius)
                y = uniform(radius, settings.height - radius)
                speed = uniform(settings.min_speed, settings.max_speed)
                angle = uniform(0, 2 * pi)
                ball = Ball(x, y, radius, speed * cos(angle),
                            speed * sin(angle))
                candidates = self.tree.query(self._area(ball))
                if any(hypot(x - other.x, y - other.y)
                       < radius + other.radius
                       for other in (self.balls[p.value]
                                     for p in candidates)):
                    continue
                self.balls.append(ball)
                self.tree.insert(Point(x, y, index))
                break
            else:
                raise ValueError('Недостаточно места для размещения шаров')

    def _walls(self, ball: Ball) -> None:
        radius = ball.radius
        if ball.x <= radius:
            ball.x, ball.vx = radius, abs(ball.vx)
        elif ball.x >= self.settings.width - radius:
            ball.x = self.settings.width - radius
            ball.vx = -abs(ball.vx)
        if ball.y <= radius:
            ball.y, ball.vy = radius, abs(ball.vy)
        elif ball.y >= self.settings.height - radius:
            ball.y = self.settings.height - radius
            ball.vy = -abs(ball.vy)

    def _rebuild(self) -> None:
        self.tree = self._new_tree()
        for index, ball in enumerate(self.balls):
            self.tree.insert(Point(ball.x, ball.y, index))

    def _step(self, dt: float) -> None:
        for ball in self.balls:
            ball.move(dt)
            self._walls(ball)
        self._rebuild()
        pairs = []
        for index, ball in enumerate(self.balls):
            for point in self.tree.query(self._area(ball)):
                if point.value > index:
                    pairs.append((index, point.value))
        for first, second in pairs:
            resolve_collision(self.balls[first], self.balls[second])
        for ball in self.balls:
            self._walls(ball)

    def remove_balls(self, indices: set[int]) -> None:
        """Удалить уничтоженные шары и обновить дерево."""
        if indices:
            self.balls = [ball for index, ball in enumerate(self.balls)
                          if index not in indices]
            self._rebuild()

    def step(self, dt: float) -> None:
        """Продвинуть модель с ограничением длины подшага."""
        if not self.balls:
            return
        speed = max(hypot(ball.vx, ball.vy) for ball in self.balls)
        radius = min(ball.radius for ball in self.balls)
        steps = max(1, ceil(2 * speed * dt / radius))
        for _ in range(steps):
            self._step(dt / steps)
        self._rebuild()
