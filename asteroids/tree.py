"""Квадродерево для пространственного поиска."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar('T')


@dataclass(frozen=True)
class Rect:
    """Прямоугольная область."""

    x: float
    y: float
    width: float
    height: float

    def contains(self, x: float, y: float) -> bool:
        """Проверить принадлежность точки области."""
        return (self.x <= x <= self.x + self.width
                and self.y <= y <= self.y + self.height)

    def intersects(self, other: Rect) -> bool:
        """Проверить пересечение областей."""
        return (self.x <= other.x + other.width
                and other.x <= self.x + self.width
                and self.y <= other.y + other.height
                and other.y <= self.y + self.height)


@dataclass(frozen=True)
class Point(Generic[T]):
    """Точка с пользовательскими данными."""

    x: float
    y: float
    value: T


class QuadTree(Generic[T]):
    """Квадродерево с ограниченной глубиной."""

    def __init__(self, bounds: Rect, capacity: int = 4,
                 depth: int = 8) -> None:
        """Инициализировать объект."""
        if capacity < 1 or depth < 0:
            raise ValueError('Некорректные параметры дерева')
        self._bounds = bounds
        self._capacity = capacity
        self._depth = depth
        self._points: list[Point[T]] = []
        self._children: list[QuadTree[T]] = []

    @property
    def bounds(self) -> Rect:
        """Вернуть границы узла."""
        return self._bounds

    @property
    def children(self) -> tuple[QuadTree[T], ...]:
        """Вернуть дочерние узлы."""
        return tuple(self._children)

    def _split(self) -> None:
        """Разделить область на четыре части."""
        area = self.bounds
        width, height = area.width / 2, area.height / 2
        self._children = [
            QuadTree(Rect(area.x + dx, area.y + dy, width, height),
                     self._capacity, self._depth - 1)
            for dy in (0, height) for dx in (0, width)
        ]
        points, self._points = self._points, []
        for point in points:
            self.insert(point)

    def insert(self, point: Point[T]) -> bool:
        """Вставить точку, если она находится в области."""
        if not self.bounds.contains(point.x, point.y):
            return False
        if not self._children:
            if len(self._points) < self._capacity or self._depth == 0:
                self._points.append(point)
                return True
            self._split()
        return any(child.insert(point) for child in self._children)

    def remove(self, point: Point[T]) -> bool:
        """Удалить одно вхождение точки."""
        if not self.bounds.contains(point.x, point.y):
            return False
        if point in self._points:
            self._points.remove(point)
            return True
        return any(child.remove(point) for child in self._children)

    def query(self, area: Rect) -> list[Point[T]]:
        """Найти все точки внутри заданной области."""
        if not self.bounds.intersects(area):
            return []
        result = [point for point in self._points
                  if area.contains(point.x, point.y)]
        for child in self._children:
            result.extend(child.query(area))
        return result
