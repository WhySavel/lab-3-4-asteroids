"""Отрисовка поля и анимации средствами Pygame."""
from itertools import product
from math import cos, sin, tau
from pathlib import Path
from random import Random

import pygame
import settings as cfg
from model import Asteroid, Body, Game, Ship


class View:
    def __init__(self, screen):
        self.screen = screen
        assets = Path(__file__).with_name("assets")
        self.tile = pygame.image.load(str(assets / "parallax.png")).convert_alpha()
        sheet = pygame.image.load(str(assets / "explosion.png")).convert_alpha()
        size = cfg.EXPLOSION_FRAME_SIZE
        self.frames = [
            sheet.subsurface((i * size, 0, size, size)).copy()
            for i in range(cfg.EXPLOSION_FRAMES)
        ]
        self.background = pygame.Surface((cfg.WIDTH, cfg.HEIGHT))
        self.background.fill("#0a1422")
        rng = Random(34)
        for _ in range(125):
            x = rng.randrange(cfg.WIDTH)
            y = rng.randrange(cfg.HEIGHT)
            color = rng.choice(("#344968", "#4b6786", "#9bb6cb"))
            pygame.draw.line(self.background, color, (x, y), (x + 1, y))
        self.fonts = {}

    @staticmethod
    def splash_box():
        rect = pygame.Rect(0, 0, cfg.SPLASH_WIDTH, cfg.SPLASH_HEIGHT)
        rect.center = (cfg.WIDTH // 2, cfg.HEIGHT // 2)
        return rect

    @staticmethod
    def _copies(x, y, radius):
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

    def draw(self, game: Game, seconds: float):
        self.screen.blit(self.background, (0, 0))
        width = self.tile.get_width()
        offset = int(seconds * cfg.PARALLAX_SPEED) % width
        for x in range(-offset, cfg.WIDTH, width):
            self.screen.blit(self.tile, (x, 0))
        for rock in game.asteroids:
            self._rock(rock)
        for rocket in game.rockets:
            self._rocket(rocket)
        if game.ship is not None:
            self._ship(game.ship)
        for explosion in game.explosions:
            index = min(len(self.frames) - 1,
                        int(explosion.age / cfg.EXPLOSION_LIFE * len(self.frames)))
            frame = self.frames[index]
            for x, y in self._copies(explosion.x, explosion.y, cfg.EXPLOSION_FRAME_SIZE / 2):
                self.screen.blit(frame, frame.get_rect(center=(round(x), round(y))))
        self._hud(game)
        if game.state in ("ready", "over"):
            self._splash(game)

    def _rock(self, rock: Asteroid):
        for x, y in self._copies(rock.x, rock.y, rock.radius):
            points = []
            for index, scale in enumerate(rock.contour):
                angle = rock.angle + tau * index / len(rock.contour)
                radius = rock.radius * scale
                points.append((x + radius * cos(angle), y + radius * sin(angle)))
            pygame.draw.polygon(self.screen, "#23374a", points)
            pygame.draw.polygon(self.screen, "#93adc0", points, 2)

    def _rocket(self, rocket: Body):
        for x, y in self._copies(rocket.x, rocket.y, 10):
            dx = rocket.vx / cfg.ROCKET_SPEED * 8
            dy = rocket.vy / cfg.ROCKET_SPEED * 8
            pygame.draw.line(self.screen, "#fbe39c", (x - dx, y - dy), (x, y), 3)

    def _ship(self, ship: Ship):
        dx, dy = cos(ship.angle), sin(ship.angle)
        for x, y in self._copies(ship.x, ship.y, 29):
            def points(shape):
                return [(x + a * dx - b * dy, y + a * dy + b * dx) for a, b in shape]
            if ship.shield > 0:
                pygame.draw.circle(self.screen, "#667ea0", (round(x), round(y)), 21, 1)
            if ship.thrust:
                pygame.draw.polygon(self.screen, "#ffae62",
                                    points(((-8, -5), (-26, 0), (-8, 5))))
            shape = points(((cfg.NOSE, 0), (-11, -11), (-6, 0), (-11, 11)))
            pygame.draw.polygon(self.screen, "#244760", shape)
            pygame.draw.polygon(self.screen, "#a9f6ec", shape, 2)

    def _text(self, text, x, y, size, color, bold=False):
        key = (size, bold)
        if key not in self.fonts:
            self.fonts[key] = pygame.font.SysFont("segoeui,dejavusans,arial", size, bold=bold)
        image = self.fonts[key].render(text, True, color)
        self.screen.blit(image, image.get_rect(center=(round(x), round(y))))

    def _hud(self, game):
        rect = pygame.Rect(18, 16, cfg.WIDTH - 36, 40)
        pygame.draw.rect(self.screen, "#101e30", rect)
        pygame.draw.rect(self.screen, "#31485f", rect, 1)
        self._text(f"ОЧКИ  {game.score}", 92, 36, 18, "#a9f6ec", True)
        self._text(f"ЖИЗНИ  {game.lives}", cfg.WIDTH - 99, 36, 18, "#a9f6ec", True)
        self._text("← →  Поворот     ↑  Тяга     Пробел  Огонь",
                   cfg.WIDTH / 2, 36, 15, "#bdcddd")

    def _splash(self, game):
        x, y = cfg.WIDTH / 2, cfg.HEIGHT / 2
        finished = game.state == "over"
        rect = self.splash_box()
        pygame.draw.rect(self.screen, "#142439", rect)
        pygame.draw.rect(self.screen, "#66969e", rect, 2)
        self._text("Раунд окончен" if finished else "Астероиды",
                   x, y - 35, 40, "#eefaff", True)
        self._text(f"Итоговый счёт: {game.score}" if finished else
                   "Управляйте кораблём и уничтожайте астероиды",
                   x, y + 12, 15, "#bdcddd")
        self._text("Щёлкните, чтобы начать заново" if finished else
                   "Щёлкните здесь, чтобы начать", x, y + 54, 17, "#a9f6ec", True)
