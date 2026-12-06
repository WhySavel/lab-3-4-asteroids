"""Модель движения, столкновений и состояния раунда."""

from dataclasses import dataclass, field
from math import cos, exp, hypot, pi, sin, tau
from random import Random

import settings as cfg


def wrapped_delta(delta: float, period: int) -> float:
    """Вернуть кратчайшее смещение по периодической оси."""
    return (delta + period / 2) % period - period / 2


@dataclass
class Body:
    """Круглая область столкновения с положением и скоростью."""

    x: float
    y: float
    radius: float
    vx: float = 0.0
    vy: float = 0.0

    def move(self, dt: float) -> None:
        """Сместить тело и перенести его через границы поля."""
        self.x = (self.x + self.vx * dt) % cfg.WIDTH
        self.y = (self.y + self.vy * dt) % cfg.HEIGHT

    def distance(self, x: float, y: float) -> float:
        """Измерить кратчайшее расстояние на торе."""
        dx = wrapped_delta(self.x - x, cfg.WIDTH)
        dy = wrapped_delta(self.y - y, cfg.HEIGHT)
        return hypot(dx, dy)

    def hits(self, other: "Body") -> bool:
        """Проверить пересечение кругов с учётом швов арены."""
        return self.distance(other.x, other.y) <= self.radius + other.radius


@dataclass
class Ship(Body):
    """Корабль игрока с углом, двигателем и защитой после возрождения."""

    angle: float = -pi / 2
    thrust: bool = False
    shield: float = 0.0

    def steer(self, dt: float, turn: int, thrust: bool) -> None:
        """Повернуть корабль, изменить скорость и выполнить шаг."""
        self.angle = (self.angle + turn * cfg.ROTATION * dt) % tau
        self.thrust = thrust
        if thrust:
            self.vx += cfg.ACCELERATION * cos(self.angle) * dt
            self.vy += cfg.ACCELERATION * sin(self.angle) * dt
            speed = hypot(self.vx, self.vy)
            if speed > cfg.MAX_SPEED:
                self.vx *= cfg.MAX_SPEED / speed
                self.vy *= cfg.MAX_SPEED / speed
        else:
            drag = exp(-cfg.DRAG * dt)
            self.vx *= drag
            self.vy *= drag
            if hypot(self.vx, self.vy) < cfg.STOP_SPEED:
                self.vx = self.vy = 0.0
        self.shield = max(0.0, self.shield - dt)
        self.move(dt)


@dataclass
class Asteroid(Body):
    """Вращающийся астероид с индивидуальным контуром."""

    angle: float = 0.0
    spin: float = 0.0
    contour: tuple[float, ...] = ()


@dataclass
class Rocket(Body):
    """Ракета с постоянной скоростью и ограниченным временем жизни."""

    life: float = cfg.ROCKET_LIFE


@dataclass
class Explosion:
    """Анимация в фиксированной точке арены."""

    x: float
    y: float
    age: float = 0.0


@dataclass
class Controls:
    """Снимок клавиатуры на текущем шаге модели."""

    turn: int = 0
    thrust: bool = False
    fire: bool = False


@dataclass
class Game:
    """Состояние раунда и правила взаимодействий."""

    rng: Random = field(default_factory=Random)
    state: str = "ready"
    lives: int = cfg.START_LIVES
    score: int = 0
    ship: Ship | None = None
    asteroids: list[Asteroid] = field(default_factory=list)
    rockets: list[Rocket] = field(default_factory=list)
    explosions: list[Explosion] = field(default_factory=list)
    spawn_clock: float = 0.0
    shot_clock: float = 0.0

    def start(self) -> None:
        """Начать раунд с нулевым счётом и тремя запасными жизнями."""
        self.state = "playing"
        self.lives = cfg.START_LIVES
        self.score = 0
        self.ship = self._new_ship()
        self.asteroids.clear()
        self.rockets.clear()
        self.explosions.clear()
        self.spawn_clock = self.shot_clock = 0.0
        self._spawn()

    def step(self, dt: float, controls: Controls) -> None:
        """Выполнить один фиксированный шаг симуляции."""
        for effect in self.explosions:
            effect.age += dt
        self.explosions = [
            effect for effect in self.explosions
            if effect.age < cfg.EXPLOSION_LIFE
        ]
        if self.state == "ending":
            if not self.explosions:
                self.state = "over"
            return
        ship = self.ship
        if self.state != "playing" or ship is None:
            return

        ship.steer(dt, controls.turn, controls.thrust)
        self.shot_clock = max(0.0, self.shot_clock - dt)
        if controls.fire and self.shot_clock == 0:
            self._fire(ship)
            self.shot_clock = cfg.SHOT_INTERVAL

        for rock in self.asteroids:
            rock.move(dt)
            rock.angle = (rock.angle + rock.spin * dt) % tau
        for rocket in self.rockets:
            rocket.life -= dt
            rocket.move(dt)
        self.rockets = [rocket for rocket in self.rockets if rocket.life > 0]

        self.spawn_clock += dt
        if self.spawn_clock >= cfg.SPAWN_INTERVAL:
            self.spawn_clock -= cfg.SPAWN_INTERVAL
            self._spawn()
        self._rocket_hits()
        self._ship_hit(ship)

    def _new_ship(self, shield: float = 0.0) -> Ship:
        """Поставить неподвижный корабль в центр."""
        return Ship(cfg.WIDTH / 2, cfg.HEIGHT / 2, cfg.SHIP_RADIUS,
                    shield=shield)

    def _spawn(self) -> None:
        """Создать астероид на безопасном расстоянии от корабля."""
        ship = self.ship
        for _ in range(16):
            x = self.rng.uniform(0, cfg.WIDTH)
            y = self.rng.uniform(0, cfg.HEIGHT)
            if ship is None or ship.distance(x, y) >= cfg.SPAWN_CLEARANCE:
                break
        else:
            x = (ship.x + cfg.WIDTH / 2) % cfg.WIDTH
            y = ship.y

        direction = self.rng.uniform(0, tau)
        speed = self.rng.uniform(*cfg.ROCK_SPEED)
        contour = tuple(
            self.rng.uniform(0.72, 1.0) for _ in range(cfg.ROCK_POINTS)
        )
        self.asteroids.append(Asteroid(
            x, y, self.rng.uniform(*cfg.ROCK_RADIUS),
            speed * cos(direction), speed * sin(direction),
            self.rng.uniform(0, tau), self.rng.uniform(*cfg.ROCK_SPIN),
            contour,
        ))

    def _fire(self, ship: Ship) -> None:
        """Выпустить ракету из носа вдоль ориентации корабля."""
        dx, dy = cos(ship.angle), sin(ship.angle)
        self.rockets.append(Rocket(
            (ship.x + dx * cfg.NOSE) % cfg.WIDTH,
            (ship.y + dy * cfg.NOSE) % cfg.HEIGHT,
            cfg.ROCKET_RADIUS, dx * cfg.ROCKET_SPEED, dy * cfg.ROCKET_SPEED,
        ))

    def _destroy(self, rock: Asteroid) -> None:
        """Удалить астероид и запустить взрыв в его центре."""
        self.asteroids.remove(rock)
        self.explosions.append(Explosion(rock.x, rock.y))

    def _rocket_hits(self) -> None:
        """Разобрать попадания ракет, начисляя по одному очку."""
        remaining = []
        for rocket in self.rockets:
            for rock in self.asteroids:
                if rocket.hits(rock):
                    self._destroy(rock)
                    self.score += 1
                    break
            else:
                remaining.append(rocket)
        self.rockets = remaining

    def _ship_hit(self, ship: Ship) -> None:
        """Списать запасную жизнь или завершить раунд после взрыва."""
        if ship.shield > 0:
            return
        for rock in self.asteroids:
            if ship.hits(rock):
                self._destroy(rock)
                if self.lives == 0:
                    self.state = "ending"
                    self.asteroids.clear()
                    self.rockets.clear()
                    self.ship = None
                else:
                    self.lives -= 1
                    self.ship = self._new_ship(cfg.RESPAWN_SHIELD)
                break

