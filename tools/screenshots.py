"""Tar skärmdumpar headless:  python tools/screenshots.py [mapp]   (standard: ./screenshots)"""
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["DOGLAND_HOME"] = tempfile.mkdtemp(prefix="dogland-shots-")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import pygame  # noqa: E402

from game import Game, WIDTH, HEIGHT  # noqa: E402


def ev(game, typ, pos, **kw):
    game.handle_event(pygame.event.Event(typ, pos=pos, button=1, **kw))


def drag(game, a, b, steps=12, hold=False):
    ev(game, pygame.MOUSEBUTTONDOWN, a)
    for i in range(1, steps + 1):
        p = (a[0] + (b[0] - a[0]) * i // steps, a[1] + (b[1] - a[1]) * i // steps)
        ev(game, pygame.MOUSEMOTION, p, rel=(0, 0), buttons=(1, 0, 0))
        game.update(1 / 60)
    if not hold:
        ev(game, pygame.MOUSEBUTTONUP, b)


def run(game, secs):
    for _ in range(int(secs * 60)):
        game.update(1 / 60)


def shot(game, out, name):
    game.draw()
    pygame.image.save(game.screen, os.path.join(out, name))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "screenshots"
    os.makedirs(out, exist_ok=True)
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    g = Game(screen)
    g.draw()
    shot(g, out, "1_tomt_hus.png")
    first = g.panel.item_rect(0).center
    drag(g, first, (800, 520), hold=True)               # mitt i dragningen: hållen pose
    shot(g, out, "2_drar_hunden.png")
    ev(g, pygame.MOUSEBUTTONUP, (800, 520))
    run(g, 1.5)
    # fler hundar (platshållarna används bara om mappen är tom) – lägg till om det finns fler typer
    for i, t in enumerate(g.types[1:], 1):
        drag(g, g.panel.item_rect(i).center, [(450, 420), (1000, 200), (540, 560)][i % 3])
    run(g, 1.5)
    shot(g, out, "3_hund_placerad.png")
    dog = g.dogs[0]
    g.tool = "pet"
    ev(g, pygame.MOUSEBUTTONDOWN, (int(dog.x), int(dog.y) - 50))
    ev(g, pygame.MOUSEBUTTONUP, (int(dog.x), int(dog.y) - 50))
    g.mouse = (int(dog.x) + 40, int(dog.y) - 50)
    run(g, 0.45)
    shot(g, out, "4_klappa.png")
    run(g, 2)
    g.tool = "food"
    ev(g, pygame.MOUSEBUTTONDOWN, (int(dog.x), int(dog.y) - 50))
    ev(g, pygame.MOUSEBUTTONUP, (int(dog.x), int(dog.y) - 50))
    run(g, 0.9)
    shot(g, out, "5_mata.png")
    run(g, 2.5)
    # sova i sängen
    drag(g, (int(dog.x), int(dog.y) - 50), (g.house.bed_rect.centerx, g.house.bed_rect.centery))
    run(g, 2.5)
    shot(g, out, "6_sover_i_sangen.png")
    print("Skärmdumpar sparade i", out)


if __name__ == "__main__":
    main()
