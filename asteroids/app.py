"""Графический интерфейс симуляции."""
import tkinter as tk
from math import cos, sin
from tkinter import messagebox, ttk

from .game import Game
from .simulation import Settings
from .tree import QuadTree


class App:
    """Окно приложения и управление анимацией."""

    def __init__(self, root: tk.Tk) -> None:
        """Инициализировать объект."""
        self.root = root
        root.title('Астероиды — квадродерево')
        panel = ttk.Frame(root, padding=8)
        panel.pack(fill='x')
        defaults = Settings()
        fields = (
            ('count', 'Количество'), ('width', 'Ширина'),
            ('height', 'Высота'), ('min_radius', 'Мин. радиус'),
            ('max_radius', 'Макс. радиус'),
            ('min_speed', 'Мин. скорость'),
            ('max_speed', 'Макс. скорость'),
            ('capacity', 'Вместимость узла'),
        )
        self.entries: dict[str, ttk.Entry] = {}
        for index, (name, label) in enumerate(fields):
            row, column = divmod(index, 4)
            ttk.Label(panel, text=label).grid(row=row, column=column * 2)
            entry = ttk.Entry(panel, width=7)
            entry.insert(0, str(getattr(defaults, name)))
            entry.grid(row=row, column=column * 2 + 1, padx=4, pady=4)
            self.entries[name] = entry
        ttk.Button(panel, text='Запуск / сброс',
                   command=self.restart).grid(row=2, column=0, columnspan=2)
        ttk.Button(panel, text='Пауза / продолжить',
                   command=self.toggle).grid(row=2, column=2, columnspan=2)
        self.show_tree = tk.BooleanVar(value=True)
        ttk.Checkbutton(panel, text='Границы дерева',
                        variable=self.show_tree).grid(
                            row=2, column=4, columnspan=4)
        self.canvas = tk.Canvas(root, background='#101827',
                                highlightthickness=0)
        self.canvas.pack()
        self.game = Game(defaults)
        self.running = True
        self.canvas.configure(width=defaults.width, height=defaults.height)
        self.keys: set[str] = set()
        root.bind('<KeyPress>', self._press)
        root.bind('<KeyRelease>', self._release)
        root.bind('<FocusOut>', self._clear_keys)
        self.canvas.configure(takefocus=True)
        self.canvas.focus_set()
        self.tick()

    def restart(self) -> None:
        """Создать модель с введёнными параметрами."""
        try:
            values = {name: entry.get()
                      for name, entry in self.entries.items()}
            settings = Settings(
                int(values['count']), int(values['width']),
                int(values['height']), float(values['min_radius']),
                float(values['max_radius']), float(values['min_speed']),
                float(values['max_speed']), int(values['capacity']),
            )
            self.game = Game(settings)
        except ValueError as error:
            messagebox.showerror('Ошибка параметров', str(error))
            return
        self.canvas.configure(width=settings.width, height=settings.height)
        self.running = True
        self.keys.clear()
        self.canvas.focus_set()

    def toggle(self) -> None:
        """Переключить состояние паузы."""
        self.running = not self.running
        self.canvas.focus_set()

    def _press(self, event: tk.Event) -> None:
        if event.widget == self.canvas:
            self.keys.add(event.keysym.lower())

    def _release(self, event: tk.Event) -> None:
        self.keys.discard(event.keysym.lower())

    def _clear_keys(self, _event: tk.Event) -> None:
        self.keys.clear()

    def _draw_tree(self, tree: QuadTree[int]) -> None:
        area = tree.bounds
        self.canvas.create_rectangle(
            area.x, area.y, area.x + area.width, area.y + area.height,
            outline='#42566e',
        )
        for child in tree.children:
            self._draw_tree(child)

    def tick(self) -> None:
        """Обновить модель и отрисовать очередной кадр."""
        if self.running:
            self.game.step(0.016, self.keys)
        self.canvas.delete('all')
        if self.show_tree.get():
            self._draw_tree(self.game.simulation.tree)
        for ball in self.game.simulation.balls:
            radius = ball.radius
            self.canvas.create_oval(
                ball.x - radius, ball.y - radius,
                ball.x + radius, ball.y + radius,
                fill='#79c9ef', outline='',
            )
        self._draw_game()
        self.root.after(16, self.tick)

    def _draw_game(self) -> None:
        game = self.game
        ship = game.ship
        points = []
        for offset in (0, 2.5, -2.5):
            points.extend((ship.x + ship.radius * cos(ship.angle + offset),
                           ship.y + ship.radius * sin(ship.angle + offset)))
        self.canvas.create_polygon(points, fill='white', outline='')
        if game.shield > 0:
            self.canvas.create_oval(ship.x - 15, ship.y - 15,
                                    ship.x + 15, ship.y + 15,
                                    outline='#66ff99')
        for bullet in game.bullets:
            x, y = bullet.x, bullet.y
            self.canvas.create_oval(x - 3, y - 3, x + 3, y + 3,
                                    fill='yellow', outline='')
        self.canvas.create_text(
            10,
            10,
            anchor='nw',
            fill='white',
            text=f'Жизни: {game.lives}\tОчки: {game.score}')
        self.canvas.create_text(10, 30, anchor='nw', fill='white',
                                text='Стрелки — движение, пробел — огонь')
        if game.finished or not self.running:
            message = 'Пауза'
            if game.finished:
                message = 'Победа!' if game.lives else 'Игра окончена'
            settings = game.simulation.settings
            self.canvas.create_text(settings.width / 2, settings.height / 2,
                                    text=message, fill='white',
                                    font=('Arial', 24, 'bold'))


def main() -> None:
    """Запустить графическое приложение."""
    root = tk.Tk()
    App(root)
    root.mainloop()
