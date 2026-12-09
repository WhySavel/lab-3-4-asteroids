"""Точка входа и игровой цикл Pygame."""
import pygame
import settings as cfg
from model import Controls, Game
from view import View


class App:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((cfg.WIDTH, cfg.HEIGHT))
        pygame.display.set_caption("Астероиды")
        self.clock = pygame.time.Clock()
        self.game = Game()
        self.view = View(self.screen)
        self.seconds = 0.0
        self.accumulator = 0.0

    def run(self):
        running = True
        try:
            while running:
                dt = min(self.clock.tick(60) / 1000, cfg.MAX_FRAME_TIME)
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        if self.game.state in ("ready", "over"):
                            if self.view.splash_box().collidepoint(event.pos):
                                self.game.start()
                                self.accumulator = 0.0
                if not running:
                    break
                keys = pygame.key.get_pressed()
                focused = pygame.key.get_focused()
                controls = Controls(
                    turn=int(keys[pygame.K_RIGHT]) - int(keys[pygame.K_LEFT]) if focused else 0,
                    thrust=bool(focused and keys[pygame.K_UP]),
                    fire=bool(focused and keys[pygame.K_SPACE]),
                )
                self.seconds += dt
                self.accumulator += dt
                while self.accumulator >= cfg.STEP:
                    self.game.step(cfg.STEP, controls)
                    self.accumulator -= cfg.STEP
                self.view.draw(self.game, self.seconds)
                pygame.display.flip()
        finally:
            pygame.quit()


if __name__ == "__main__":
    App().run()
