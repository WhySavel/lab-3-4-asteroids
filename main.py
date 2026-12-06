"""Точка входа и обработка событий Tkinter."""

from time import perf_counter
import tkinter as tk

import settings as cfg
from model import Controls, Game
from view import View


class App:
    """Связывает клавиатуру, часы симуляции и экран."""

    def __init__(self) -> None:
        """Создать окно, заставку и обработчики событий."""
        self.root = tk.Tk()
        self.root.title("Астероиды")
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(
            self.root, width=cfg.WIDTH, height=cfg.HEIGHT,
            bg="#0a1422", highlightthickness=0,
        )
        self.canvas.pack()
        self.game = Game()
        self.view = View(self.canvas)
        self.keys: set[str] = set()
        self.previous = perf_counter()
        self.seconds = 0.0
        self.accumulator = 0.0
        self.canvas.bind("<Button-1>", self._click)
        self.root.bind("<KeyPress>", self._press)
        self.root.bind("<KeyRelease>", self._release)
        self.root.bind("<FocusOut>", self._lose_focus)
        self.view.draw(self.game, 0)

    def run(self) -> None:
        """Запустить таймер и цикл событий."""
        self.previous = perf_counter()
        self.root.after(cfg.FRAME_MS, self._tick)
        self.root.mainloop()

    def _click(self, event: tk.Event) -> None:
        """Начать раунд, если щелчок попал на заставку."""
        x1, y1, x2, y2 = self.view.splash_box()
        if self.game.state in ("ready", "over"):
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                self.keys.clear()
                self.game.start()
                self.canvas.focus_set()

    def _press(self, event: tk.Event) -> None:
        """Запомнить нажатую клавишу."""
        self.keys.add(event.keysym)

    def _release(self, event: tk.Event) -> None:
        """Убрать отпущенную клавишу из набора."""
        self.keys.discard(event.keysym)

    def _lose_focus(self, event: tk.Event) -> None:
        """Сбросить клавиши при уходе из игрового окна."""
        self.keys.clear()

    def _tick(self) -> None:
        """Обновить модель фиксированными шагами и нарисовать кадр."""
        now = perf_counter()
        dt = min(now - self.previous, cfg.MAX_FRAME_TIME)
        self.previous = now
        self.seconds += dt
        self.accumulator += dt
        controls = Controls(
            turn=int("Right" in self.keys) - int("Left" in self.keys),
            thrust="Up" in self.keys,
            fire="space" in self.keys,
        )
        while self.accumulator >= cfg.STEP:
            self.game.step(cfg.STEP, controls)
            self.accumulator -= cfg.STEP
        self.view.draw(self.game, self.seconds)
        self.root.after(cfg.FRAME_MS, self._tick)


if __name__ == "__main__":
    App().run()

