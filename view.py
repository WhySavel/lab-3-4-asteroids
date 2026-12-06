"""Отрисовка поля и покадровой анимации на Canvas."""

from itertools import product
from math import cos, sin, tau
from pathlib import Path
from random import Random
from tkinter import Canvas, PhotoImage

import settings as cfg
from model import Asteroid, Body, Game, Ship


class View:
    """Рисует неподвижные звёзды и изменяемые элементы арены."""

    def __init__(self, canvas: Canvas) -> None:
        """Загрузить изображения и подготовить фон."""
        self.canvas = canvas
        assets = Path(__file__).with_name("assets")
        self.tile = PhotoImage(master=canvas, file=str(assets / "parallax.png"))
        sheet = PhotoImage(master=canvas, file=str(assets / "explosion.png"))
        self.frames = []
        size = cfg.EXPLOSION_FRAME_SIZE
        for index in range(cfg.EXPLOSION_FRAMES):
            frame = PhotoImage(master=canvas, width=size, height=size)
            frame.tk.call(str(frame), "copy", str(sheet), "-from",
                          index * size, 0, (index + 1) * size, size)
            self.frames.append(frame)

        rng = Random(34)
        for _ in range(125):
            x = rng.randrange(cfg.WIDTH)
            y = rng.randrange(cfg.HEIGHT)
            color = rng.choice(("#344968", "#4b6786", "#9bb6cb"))
            canvas.create_line(x, y, x + 1, y, fill=color)
        self.tiles = [
            canvas.create_image(x, 0, anchor="nw", image=self.tile)
            for x in (0, self.tile.width())
        ]

    @staticmethod
    def splash_box() -> tuple[int, int, int, int]:
        """Вернуть границы кликабельной заставки."""
        x, y = cfg.WIDTH // 2, cfg.HEIGHT // 2
        w, h = cfg.SPLASH_WIDTH // 2, cfg.SPLASH_HEIGHT // 2
        return x - w, y - h, x + w, y + h

    @staticmethod
    def _copies(x: float, y: float, radius: float):
        """Перечислить центр и видимые копии возле швов."""
        xs, ys = [x], [y]
        if x < radius:
            xs.append(x + cfg.WIDTH)
        if x > cfg.WIDTH - radius:
            xs.append(x - cfg.WIDTH)
        if y < radius:
            ys.append(y + cfg.HEIGHT)
        if y > cfg.HEIGHT - radius:
            ys.append(y - cfg.HEIGHT)
        return product(xs, ys)

    def draw(self, game: Game, seconds: float) -> None:
        """Перерисовать объекты и передвинуть фоновый слой."""
        canvas = self.canvas
        canvas.delete("frame")
        tile_width = self.tile.width()
        offset = (seconds * cfg.PARALLAX_SPEED) % tile_width
        for index, item in enumerate(self.tiles):
            canvas.coords(item, index * tile_width - offset, 0)

        for rock in game.asteroids:
            self._rock(rock)
        for rocket in game.rockets:
            self._rocket(rocket)
        if game.ship is not None:
            self._ship(game.ship)
        for explosion in game.explosions:
            index = min(
                len(self.frames) - 1,
                int(explosion.age / cfg.EXPLOSION_LIFE * len(self.frames)),
            )
            for x, y in self._copies(
                explosion.x, explosion.y, cfg.EXPLOSION_FRAME_SIZE / 2
            ):
                canvas.create_image(x, y, image=self.frames[index], tags="frame")

        self._hud(game)
        if game.state in ("ready", "over"):
            self._splash(game)

    def _rock(self, rock: Asteroid) -> None:
        """Нарисовать вращающийся контур астероида."""
        for x, y in self._copies(rock.x, rock.y, rock.radius):
            points = []
            for index, scale in enumerate(rock.contour):
                angle = rock.angle + tau * index / len(rock.contour)
                radius = rock.radius * scale
                points.extend((x + radius * cos(angle), y + radius * sin(angle)))
            self.canvas.create_polygon(
                points, fill="#23374a", outline="#93adc0",
                width=2, tags="frame",
            )

    def _rocket(self, rocket: Body) -> None:
        """Показать ракету ярким коротким штрихом."""
        for x, y in self._copies(rocket.x, rocket.y, 10):
            dx = rocket.vx / cfg.ROCKET_SPEED * 8
            dy = rocket.vy / cfg.ROCKET_SPEED * 8
            self.canvas.create_line(
                x - dx, y - dy, x, y, fill="#fbe39c", width=3, tags="frame",
            )

    def _ship(self, ship: Ship) -> None:
        """Повернуть контур корабля и показать состояние двигателя."""
        dx, dy = cos(ship.angle), sin(ship.angle)
        for x, y in self._copies(ship.x, ship.y, 29):
            def points(shape: tuple[tuple[int, int], ...]) -> list[float]:
                """Повернуть вершины из локальных координат корабля."""
                return [
                    value
                    for a, b in shape
                    for value in (x + a * dx - b * dy, y + a * dy + b * dx)
                ]

            if ship.shield > 0:
                self.canvas.create_oval(
                    x - 21, y - 21, x + 21, y + 21,
                    outline="#667ea0", dash=(3, 3), tags="frame",
                )
            if ship.thrust:
                self.canvas.create_polygon(
                    points(((-8, -5), (-26, 0), (-8, 5))),
                    fill="#ffae62", tags="frame",
                )
            self.canvas.create_polygon(
                points(((cfg.NOSE, 0), (-11, -11), (-6, 0), (-11, 11))),
                fill="#244760", outline="#a9f6ec", width=2, tags="frame",
            )

    def _hud(self, game: Game) -> None:
        """Показать текущий счёт, запас жизней и управление."""
        canvas = self.canvas
        canvas.create_rectangle(18, 16, cfg.WIDTH - 18, 56, fill="#101e30",
                                outline="#31485f", tags="frame")
        for x, text in [(92, f"ОЧКИ  {game.score}"),
                        (cfg.WIDTH - 99, f"ЖИЗНИ  {game.lives}")]:
            canvas.create_text(x, 36, text=text, fill="#a9f6ec",
                               font=("Segoe UI", 13, "bold"), tags="frame")
        canvas.create_text(
            cfg.WIDTH / 2, 36, text="← →  Поворот     ↑  Тяга     Пробел  Огонь",
            fill="#bdcddd", font=("Segoe UI", 11), tags="frame",
        )

    def _splash(self, game: Game) -> None:
        """Показать центральную область старта или повторной игры."""
        canvas = self.canvas
        x, y = cfg.WIDTH / 2, cfg.HEIGHT / 2
        finished = game.state == "over"
        canvas.create_rectangle(
            *self.splash_box(), fill="#142439", outline="#66969e",
            width=2, tags="frame",
        )
        canvas.create_text(
            x, y - 35, text="Раунд окончен" if finished else "Астероиды",
            fill="#eefaff", font=("Segoe UI", 31, "bold"), tags="frame",
        )
        canvas.create_text(
            x, y + 12,
            text=f"Итоговый счёт: {game.score}" if finished else
            "Управляйте кораблём и уничтожайте астероиды",
            fill="#bdcddd", font=("Segoe UI", 11), tags="frame",
        )
        canvas.create_text(
            x, y + 54,
            text="Щёлкните, чтобы начать заново" if finished else
            "Щёлкните здесь, чтобы начать",
            fill="#a9f6ec", font=("Segoe UI", 12, "bold"), tags="frame",
        )

