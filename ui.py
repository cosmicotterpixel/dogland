"""Gränssnitt: ikoner, verktygsfält och hundlista."""
import math

import pygame

from effects import heart_surface

TOOLS = [("pet", "Klappa", "food"), ("food", "Mata", "food"), ("water", "Vatten", "water"),
         ("play", "Leka", "ball"), ("sleep", "Sova", "sleep")]
TOOL_ORDER = ["pet", "food", "water", "play", "sleep"]
TOOL_LABEL = {"pet": "Klappa", "food": "Mata", "water": "Ge vatten", "play": "Leka", "sleep": "Sova"}
INK = (70, 50, 40)


def draw_icon(s, kind, cx, cy, size=22):
    u = size / 22.0
    kind = "ball" if kind == "play" else kind
    if kind == "pet":      # hand
        c = (245, 200, 150)
        pygame.draw.ellipse(s, c, (cx - 11 * u, cy - 3 * u, 22 * u, 18 * u))
        for i, x in enumerate((-10, -4, 2, 8)):
            pygame.draw.ellipse(s, c, (cx + (x - 2) * u, cy - (14 - (i in (1, 2)) * 3) * u, 5 * u, 16 * u))
        pygame.draw.ellipse(s, c, (cx - 16 * u, cy - 2 * u, 12 * u, 6 * u))
        s.blit(heart_surface(max(3, int(5 * u))), (cx + 6 * u, cy - 16 * u))
    elif kind == "food":
        pygame.draw.ellipse(s, (160, 100, 60), (cx - 11 * u, cy - 6 * u, 22 * u, 9 * u))
        pygame.draw.polygon(s, (225, 85, 75), [(cx - 12 * u, cy - 2 * u), (cx + 12 * u, cy - 2 * u), (cx + 8 * u, cy + 9 * u), (cx - 8 * u, cy + 9 * u)])
        for dx in (-5, 0, 5):
            pygame.draw.circle(s, (190, 130, 80), (cx + dx * u, cy - 5 * u), 2.5 * u)
    elif kind == "water":
        pygame.draw.polygon(s, (80, 160, 240), [(cx, cy - 12 * u), (cx + 8 * u, cy + 2 * u), (cx - 8 * u, cy + 2 * u)])
        pygame.draw.circle(s, (80, 160, 240), (cx, cy + 3 * u), 8 * u)
        pygame.draw.circle(s, (200, 230, 255), (cx - 3 * u, cy + 1 * u), 2.5 * u)
    elif kind == "ball":
        pygame.draw.circle(s, (240, 90, 80), (cx, cy), 11 * u)
        pygame.draw.arc(s, (255, 255, 255), (cx - 8 * u, cy - 8 * u, 16 * u, 16 * u), 0.6, 2.5, max(1, int(2 * u)))
        pygame.draw.circle(s, (255, 190, 180), (cx - 4 * u, cy - 4 * u), 2.5 * u)
    elif kind == "sleep":
        pygame.draw.circle(s, (250, 215, 90), (cx - 2 * u, cy), 10 * u)
        f = pygame.font.Font(None, max(10, int(20 * u)))
        t = f.render("z", True, (120, 110, 190))
        s.blit(t, (cx + 4 * u, cy - 10 * u))
    elif kind == "sound":
        pygame.draw.polygon(s, INK, [(cx - 10 * u, cy - 4 * u), (cx - 4 * u, cy - 4 * u), (cx + 3 * u, cy - 10 * u), (cx + 3 * u, cy + 10 * u), (cx - 4 * u, cy + 4 * u), (cx - 10 * u, cy + 4 * u)])
        for r in (6, 10):
            pygame.draw.arc(s, INK, (cx - r * u + 4 * u, cy - r * u, 2 * r * u, 2 * r * u), -0.8, 0.8, 2)
    elif kind == "mute":
        draw_icon(s, "sound", cx, cy, size)
        pygame.draw.line(s, (220, 60, 60), (cx - 11 * u, cy + 11 * u), (cx + 12 * u, cy - 11 * u), 3)


def rr(s, color, rect, r=8, w=0):
    pygame.draw.rect(s, color, rect, w, border_radius=r)


class Toolbar:
    def __init__(self):
        self.rect = pygame.Rect(0, 640, 1280, 80)
        self.buttons = {}
        x = 200
        for key in TOOL_ORDER:
            self.buttons[key] = pygame.Rect(x, 650, 110, 62)
            x += 120
        self.mute_rect = pygame.Rect(1200, 650, 62, 62)
        self.font = pygame.font.Font(None, 24)
        self.small = pygame.font.Font(None, 20)

    def hit(self, pos):
        for k, r in self.buttons.items():
            if r.collidepoint(pos):
                return k
        if self.mute_rect.collidepoint(pos):
            return "mute"
        return None

    def draw(self, s, tool, muted, hover):
        pygame.draw.rect(s, (120, 82, 55), self.rect)
        pygame.draw.rect(s, (150, 105, 70), (0, 640, 1280, 5))
        for i, key in enumerate(TOOL_ORDER):
            r = self.buttons[key]
            sel = key == tool
            rr(s, (255, 244, 214) if sel else (236, 210, 176), r, 12)
            if sel:
                rr(s, (250, 170, 60), r, 12, 4)
            elif hover == key:
                rr(s, (255, 255, 255), r, 12, 3)
            draw_icon(s, key, r.centerx, r.y + 24, 22)
            lbl = self.small.render("%d  %s" % (i + 1, TOOL_LABEL[key]), True, INK)
            s.blit(lbl, lbl.get_rect(center=(r.centerx, r.bottom - 11)))
        rr(s, (236, 210, 176), self.mute_rect, 12)
        if hover == "mute":
            rr(s, (255, 255, 255), self.mute_rect, 12, 3)
        draw_icon(s, "mute" if muted else "sound", self.mute_rect.centerx, self.mute_rect.centery, 22)
        hint = self.small.render("Dra hundarna in i huset  -  M = ljud av/på", True, (255, 240, 220))
        s.blit(hint, (820, 672))


class DogPanel:
    def __init__(self, types):
        self.types = types
        self.rect = pygame.Rect(0, 0, 172, 640)
        self.scroll = 0
        self.item_h = 112
        self.top = 62
        self.font = pygame.font.Font(None, 24)
        self.small = pygame.font.Font(None, 19)
        self.title = pygame.font.Font(None, 34)

    def max_scroll(self):
        return max(0, len(self.types) * self.item_h - (self.rect.h - self.top - 8))

    def wheel(self, dy):
        self.scroll = max(0, min(self.max_scroll(), self.scroll - dy * 40))

    def item_rect(self, i):
        return pygame.Rect(10, self.top + i * self.item_h - self.scroll, 152, self.item_h - 8)

    def item_at(self, pos):
        if not self.rect.collidepoint(pos) or pos[1] < self.top:
            return None
        for i, t in enumerate(self.types):
            if self.item_rect(i).collidepoint(pos):
                return t
        return None

    def draw(self, s, placed_ids, dragging_id=None):
        pygame.draw.rect(s, (240, 222, 190), self.rect)
        pygame.draw.line(s, (150, 105, 70), (172, 0), (172, 640), 4)
        t = self.title.render("Hundar", True, INK)
        s.blit(t, t.get_rect(center=(86, 28)))
        clip = s.get_clip()
        s.set_clip(pygame.Rect(0, self.top - 4, 172, self.rect.h - self.top + 4))
        for i, dt in enumerate(self.types):
            r = self.item_rect(i)
            if r.bottom < self.top or r.top > 640:
                continue
            inside = dt.id in placed_ids
            rr(s, (250, 240, 220) if not inside else (225, 210, 185), r, 12)
            rr(s, (190, 150, 110), r, 12, 2)
            th = dt.thumb
            if inside or dt.id == dragging_id:
                th = th.copy()
                th.set_alpha(90)
            s.blit(th, th.get_rect(center=(r.centerx, r.y + 46)))
            lbl = self.font.render(dt.name, True, INK)
            s.blit(lbl, lbl.get_rect(center=(r.centerx, r.bottom - 22)))
            if inside:
                sub = self.small.render("i huset", True, (120, 100, 80))
                s.blit(sub, sub.get_rect(center=(r.centerx, r.bottom - 8)))
        s.set_clip(clip)
        if self.max_scroll() > 0:
            h = self.rect.h - self.top - 8
            bar = max(30, int(h * h / (len(self.types) * self.item_h)))
            y = self.top + int((h - bar) * self.scroll / self.max_scroll())
            rr(s, (190, 150, 110), (166, y, 4, bar), 2)
