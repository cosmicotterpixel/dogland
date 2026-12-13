"""Små partiklar: hjärtan, droppar, bitar, Z, noter, stjärnor, bubblor, damm."""
import math
import random

import pygame

from pastel import pastel, pdraw

_heart_cache = {}


def heart_surface(size, color=(240, 70, 110)):
    key = (size, color)
    if key not in _heart_cache:
        s = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
        r = size * 0.5
        pdraw.circle(s, color, (size * 0.5, size * 0.62), r)
        pdraw.circle(s, color, (size * 1.5, size * 0.62), r)
        pdraw.polygon(s, color, [(0.02 * size, size * 0.85), (size * 1.98, size * 0.85), (size, size * 1.9)])
        hl = tuple(min(255, c + 70) for c in color)
        pdraw.circle(s, hl, (size * 0.4, size * 0.5), max(1, size * 0.14))
        _heart_cache[key] = s
    return _heart_cache[key]


class Particle:
    def __init__(self, kind, x, y, vx, vy, life, size=8, color=(255, 255, 255), gravity=0.0, text=""):
        self.kind, self.x, self.y, self.vx, self.vy = kind, x, y, vx, vy
        self.life = self.max = life
        self.size, self.color, self.gravity, self.text = size, color, gravity, text
        self.seed = random.random() * 6.28


class Effects:
    def __init__(self):
        self.items = []
        self.font = pygame.font.Font(None, 30)

    def add(self, *a, **k):
        self.items.append(Particle(*a, **k))

    def hearts(self, x, y, n=3):
        for _ in range(n):
            self.add("heart", x + random.uniform(-22, 22), y + random.uniform(-6, 6),
                     random.uniform(-14, 14), random.uniform(-70, -45), random.uniform(1.0, 1.5),
                     size=random.randint(7, 11), color=random.choice([(240, 70, 110), (255, 110, 150), (230, 60, 90)]))

    def drops(self, x, y, n=8):
        for _ in range(n):
            self.add("dot", x + random.uniform(-14, 14), y, random.uniform(-60, 60), random.uniform(-150, -70),
                     random.uniform(0.5, 0.8), size=random.randint(3, 5), color=(90, 170, 245), gravity=420)

    def drip(self, x, y):
        self.add("dot", x, y, random.uniform(-8, 8), random.uniform(0, 30), random.uniform(0.5, 0.8),
                 size=random.randint(4, 6), color=(30, 110, 225), gravity=520)

    def crumbs(self, x, y, n=6):
        for _ in range(n):
            self.add("dot", x + random.uniform(-10, 10), y, random.uniform(-50, 50), random.uniform(-120, -50),
                     random.uniform(0.4, 0.7), size=random.randint(2, 4), color=(170, 110, 60), gravity=400)

    def zzz(self, x, y):
        self.add("text", x, y, 14, -26, 1.8, text="Z", color=(120, 110, 190), size=random.choice([26, 32, 38]))

    def notes(self, x, y, n=2):
        for _ in range(n):
            self.add("text", x + random.uniform(-20, 20), y, random.uniform(-20, 20), -50, 1.2,
                     text=random.choice(["♪", "*"]), color=(250, 190, 60), size=30)

    def stars(self, x, y, n=6):
        for _ in range(n):
            a = random.uniform(0, 6.28)
            sp = random.uniform(60, 130)
            self.add("star", x, y, math.cos(a) * sp, math.sin(a) * sp - 40, random.uniform(0.5, 0.9),
                     size=random.randint(4, 7), color=(255, 225, 90), gravity=200)

    def bubbles(self, x, y, n=6):
        for _ in range(n):
            self.add("bubble", x + random.uniform(-40, 40), y + random.uniform(-10, 10), random.uniform(-8, 8),
                     random.uniform(-60, -25), random.uniform(0.9, 1.6), size=random.randint(5, 12), color=(255, 255, 255))

    def dust(self, x, y, n=6):
        for _ in range(n):
            self.add("dot", x + random.uniform(-20, 20), y - 2, random.uniform(-70, 70), random.uniform(-30, -5),
                     random.uniform(0.3, 0.5), size=random.randint(3, 6), color=(225, 215, 195), gravity=40)

    def update(self, dt):
        for p in self.items:
            p.life -= dt
            p.vy += p.gravity * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
        self.items = [p for p in self.items if p.life > 0]

    def draw(self, surf):
        for p in self.items:
            f = max(0.0, min(1.0, p.life / p.max))
            alpha = int(255 * min(1.0, f * 2.2))
            if p.kind == "heart":
                s = heart_surface(p.size, p.color)
                s = pygame.transform.rotozoom(s, 0, 1 + (1 - f) * 0.3)
                s.set_alpha(alpha)
                surf.blit(s, s.get_rect(center=(p.x + math.sin(p.seed + p.life * 6) * 6, p.y)))
            elif p.kind == "dot":
                pdraw.circle(surf, p.color, (p.x, p.y), p.size)
            elif p.kind == "star":
                self._star(surf, p.x, p.y, p.size * (0.5 + f), p.color)
            elif p.kind == "bubble":
                d = int(p.size * 2 + 2)
                s = pygame.Surface((d, d), pygame.SRCALPHA)
                pdraw.circle(s, (255, 255, 255, int(alpha * 0.45)), (d // 2, d // 2), p.size)
                pdraw.circle(s, (170, 220, 255, alpha), (d // 2, d // 2), p.size, 2)
                surf.blit(s, (p.x - d // 2, p.y - d // 2))
            elif p.kind == "text":
                f2 = pygame.font.Font(None, p.size)
                s = f2.render(p.text, True, pastel(p.color))
                s.set_alpha(alpha)
                surf.blit(s, s.get_rect(center=(p.x, p.y)))

    @staticmethod
    def _star(surf, x, y, r, color):
        pts = []
        for i in range(10):
            rad = r if i % 2 == 0 else r * 0.45
            a = -math.pi / 2 + i * math.pi / 5
            pts.append((x + math.cos(a) * rad, y + math.sin(a) * rad))
        pdraw.polygon(surf, color, pts)
