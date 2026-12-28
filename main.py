"""Dogland – starta spelet med:  python main.py   (Windows: py main.py)"""
import os
import sys

import pygame

import focus
from game import Game, WIDTH, HEIGHT


def make_icon():
    s = pygame.Surface((64, 64), pygame.SRCALPHA)
    c = (120, 80, 50)
    pygame.draw.ellipse(s, c, (16, 30, 32, 28))
    for x, y in ((8, 24), (22, 10), (38, 10), (50, 24)):
        pygame.draw.ellipse(s, c, (x - 2, y, 14, 18))
    return s


def main():
    if sys.platform == "win32":
        # Utan detta förstorar Windows fönstret vid skärmskalning (125/150 %): suddigt, och
        # nederkanten med verktygen kan hamna utanför skärmen. Måste sättas före pygame.init().
        os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
    pygame.init()
    pygame.display.set_icon(make_icon())
    flags = pygame.SCALED | pygame.RESIZABLE
    try:
        screen = pygame.display.set_mode((WIDTH, HEIGHT), flags, vsync=1)
    except pygame.error:
        screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
    pygame.display.set_caption("Dogland")
    game = Game(screen)
    clock = pygame.time.Clock()
    focus.bring_to_front()
    frames = 0
    while game.running:
        # Tid i sekunder sedan förra bilden: farten blir densamma oavsett skärmens Hz.
        dt = min(clock.tick(240) / 1000.0, 0.05)
        for event in pygame.event.get():
            game.handle_event(event)
        game.update(dt)
        game.draw()
        pygame.display.flip()
        frames += 1
        if frames == 5:          # igen när fönstret visats på riktigt (macOS kan behöva det)
            focus.bring_to_front()
    game.save()
    pygame.quit()


if __name__ == "__main__":
    main()
