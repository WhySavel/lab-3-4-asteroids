"""Настраиваемые размеры, скорости и интервалы игры."""

# Размер арены в пикселях и частота вызовов интерфейса.
WIDTH, HEIGHT = 880, 520
FRAME_MS = 16
STEP = 1 / 120
MAX_FRAME_TIME = 0.1
SPLASH_WIDTH, SPLASH_HEIGHT = 428, 198

# Физика корабля. Скорости заданы в пикселях или радианах в секунду.
START_LIVES = 3
SHIP_RADIUS = 12
NOSE = 18
ROTATION = 3.5
ACCELERATION = 310
DRAG = 1.65
STOP_SPEED = 4
MAX_SPEED = 340
RESPAWN_SHIELD = 1.1

# Лимит пути ракеты 480 пикселей, меньше высоты арены.
ROCKET_SPEED = 640
ROCKET_LIFE = 0.75
SHOT_INTERVAL = 0.18
ROCKET_RADIUS = 2

# Интервал появления, безопасный отступ и случайные параметры астероидов.
SPAWN_INTERVAL = 1.05
SPAWN_CLEARANCE = 125
ROCK_RADIUS = (17, 34)
ROCK_SPEED = (48, 115)
ROCK_SPIN = (-2.0, 2.0)
ROCK_POINTS = 10

# Параметры слоя фона и полосы кадров взрыва.
PARALLAX_SPEED = 20
EXPLOSION_FRAME_SIZE = 80
EXPLOSION_FRAMES = 8
EXPLOSION_LIFE = 0.48

