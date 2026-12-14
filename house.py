"""Huset: sex rum som ritas i kod. Allt statiskt ritas en gång till en bakgrundsbild."""
import pygame

from pastel import AMOUNT

HOUSE = pygame.Rect(184, 34, 1086, 596)
LAYOUT = [["sovrum", "lekrum", "badrum"], ["kok", "vardagsrum", "tradgard"]]
TITLES = {"sovrum": "Sovrum", "lekrum": "Lekrum", "badrum": "Badrum",
          "kok": "Kök", "vardagsrum": "Vardagsrum", "tradgard": "Trädgård"}
FLOOR_H = 70


def rr(s, color, rect, r=6, w=0):
    pygame.draw.rect(s, color, rect, w, border_radius=r)


def shade(c, d):
    return tuple(max(0, min(255, v + d)) for v in c)


class House:
    def __init__(self):
        gap, m = 6, 8
        self.rw = (HOUSE.w - 2 * m - 2 * gap) // 3
        self.rh = (HOUSE.h - 2 * m - gap) // 2
        self.rooms = {}
        for r, row in enumerate(LAYOUT):
            for c, name in enumerate(row):
                self.rooms[name] = pygame.Rect(HOUSE.x + m + c * (self.rw + gap), HOUSE.y + m + r * (self.rh + gap), self.rw, self.rh)
        self.floor_y = self.rh - FLOOR_H           # lokal y för golvkanten
        # lokala hotspots -> absoluta rektanglar
        so = self.rooms["sovrum"]
        self.wardrobe_rect = pygame.Rect(so.x + 8, so.y + self.floor_y - 150, 84, 154)
        self.wardrobe_stand = (so.x + 62, so.y + self.floor_y + 36)      # där hunden står när den klär sig
        self.bed_rect = pygame.Rect(so.x + 150, so.y + self.floor_y - 110, 200, 150)
        self.bed_feet_y = so.y + self.floor_y - 22
        bd = self.rooms["badrum"]
        self.tub_water = pygame.Rect(bd.x + 110, bd.y + self.floor_y - 102, 190, 54)   # träffyta: blå vattenytan
        self.tub_rect = self.tub_water
        self.tub_front = pygame.Rect(bd.x + 96, bd.y + self.floor_y - 50, 218, 56)    # framväggen, ritas över hunden
        self.tub_feet_y = bd.y + self.floor_y - 52                                    # fötterna i vattnet
        self.tub_depth = 44                                                           # så mycket av hunden är under vattnet
        self.bg = self._render()

    # ---------------------------------------------------------------- geometri
    def room_at(self, pos):
        for name, r in self.rooms.items():
            if r.collidepoint(pos):
                return name
        return None

    def floor_band(self, room):
        r = self.rooms[room]
        return r.y + self.floor_y + 14, r.bottom - 8

    def x_range(self, room, sprite_w):
        r = self.rooms[room]
        half = sprite_w // 2
        return r.x + half + 6, r.right - half - 6

    # ---------------------------------------------------------------- ritning
    def _render(self):
        surf = pygame.Surface((1280, 640))
        # himmel + gräs runt huset
        for y in range(640):
            t = y / 640
            pygame.draw.line(surf, (int(160 + 60 * t), int(215 + 25 * t), 250), (0, y), (1280, y))
        pygame.draw.rect(surf, (110, 190, 100), (172, 590, 1108, 50))
        # tak
        pygame.draw.polygon(surf, (178, 70, 60), [(HOUSE.x - 14, HOUSE.y + 6), (HOUSE.x + 40, 2), (HOUSE.right - 40, 2), (HOUSE.right + 14, HOUSE.y + 6)])
        # husstomme
        rr(surf, (150, 105, 70), HOUSE.inflate(8, 4), 10)
        rr(surf, (120, 82, 55), HOUSE.inflate(8, 4), 10, 4)
        drawers = {"sovrum": self._sovrum, "lekrum": self._lekrum, "badrum": self._badrum,
                   "kok": self._kok, "vardagsrum": self._vardagsrum, "tradgard": self._tradgard}
        font = pygame.font.Font(None, 26)
        for name, rect in self.rooms.items():
            room = pygame.Surface(rect.size)
            drawers[name](room)
            tag = font.render(TITLES[name], True, (30, 15, 10))
            tr = tag.get_rect(topleft=(10, 8)).inflate(16, 6)
            tmp = pygame.Surface(tr.size, pygame.SRCALPHA)
            rr(tmp, (255, 255, 255, 200), tmp.get_rect(), 8)
            room.blit(tmp, tr)
            room.blit(tag, tag.get_rect(center=tr.center))
            surf.blit(room, rect)
        veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        veil.fill((255, 255, 255, int(255 * AMOUNT)))
        surf.blit(veil, (0, 0))       # pastell: blanda mot vitt
        return surf

    # gemensamt: vägg + golv
    def _base(self, s, wall, floor, stripe=None, checker=None):
        W, H, fy = self.rw, self.rh, self.floor_y
        s.fill(wall)
        if stripe:
            for x in range(0, W, 44):
                pygame.draw.rect(s, stripe, (x, 0, 22, fy))
        pygame.draw.rect(s, floor, (0, fy, W, FLOOR_H))
        if checker:
            for i, x in enumerate(range(0, W, 32)):
                for j, y in enumerate(range(fy, H, 32)):
                    if (i + j) % 2:
                        pygame.draw.rect(s, checker, (x, y, 32, 32))
        else:
            for y in range(fy + 18, H, 18):
                pygame.draw.line(s, shade(floor, -22), (0, y), (W, y), 2)
        pygame.draw.rect(s, shade(wall, -40), (0, fy - 8, W, 10))

    def _window(self, s, x, y, w=84, h=96, curtain=(240, 150, 170)):
        rr(s, (255, 255, 255), (x - 5, y - 5, w + 10, h + 10), 4)
        pygame.draw.rect(s, (150, 210, 250), (x, y, w, h))
        pygame.draw.circle(s, (255, 240, 150), (x + w - 22, y + 24), 12)
        pygame.draw.rect(s, (255, 255, 255), (x + w // 2 - 2, y, 4, h))
        pygame.draw.rect(s, (255, 255, 255), (x, y + h // 2 - 2, w, 4))
        if curtain:
            pygame.draw.polygon(s, curtain, [(x - 8, y - 8), (x + 22, y - 8), (x + 10, y + h + 4), (x - 8, y + h + 4)])
            pygame.draw.polygon(s, curtain, [(x + w + 8, y - 8), (x + w - 22, y - 8), (x + w - 10, y + h + 4), (x + w + 8, y + h + 4)])

    def _sovrum(self, s):
        fy = self.floor_y
        self._base(s, (222, 208, 242), (200, 152, 104), stripe=(214, 198, 236))
        self._window(s, 112, 48)
        # garderob
        rr(s, (176, 124, 90), (8, fy - 150, 84, 154), 6)
        rr(s, (150, 100, 70), (8, fy - 150, 84, 154), 6, 3)
        rr(s, (196, 146, 108), (13, fy - 143, 36, 126), 4)
        rr(s, (196, 146, 108), (51, fy - 143, 36, 126), 4)
        pygame.draw.rect(s, (150, 100, 70), (8, fy - 150, 84, 8))
        pygame.draw.circle(s, (250, 230, 150), (44, fy - 82), 3)
        pygame.draw.circle(s, (250, 230, 150), (56, fy - 82), 3)
        rr(s, (236, 140, 170), (20, fy - 128, 12, 14), 3)         # hänger en liten hatt-dekoration på dörren
        rr(s, (120, 80, 55), (12, fy + 2, 12, 6), 2)
        rr(s, (120, 80, 55), (76, fy + 2, 12, 6), 2)
        # matta
        pygame.draw.ellipse(s, (240, 190, 200), (20, fy + 14, 120, 40))
        pygame.draw.ellipse(s, (250, 215, 220), (34, fy + 20, 92, 26))
        # säng
        b = (150, 0)
        rr(s, (150, 100, 70), (b[0] + 170, fy - 92, 14, 96), 4)            # huvudgavel
        rr(s, (150, 100, 70), (b[0] + 4, fy - 56, 12, 60), 4)              # fotgavel
        rr(s, (190, 135, 95), (b[0] + 8, fy - 38, 170, 16), 4)             # ram
        rr(s, (255, 255, 255), (b[0] + 12, fy - 54, 160, 22), 8)           # madrass
        rr(s, (110, 160, 230), (b[0] + 52, fy - 56, 120, 26), 8)           # täcke
        for x in range(b[0] + 70, b[0] + 170, 26):
            pygame.draw.circle(s, (150, 190, 245), (x, fy - 43), 5)
        pygame.draw.ellipse(s, (255, 250, 240), (b[0] + 20, fy - 66, 44, 22))   # kudde
        for x in (b[0] + 10, b[0] + 166):
            pygame.draw.rect(s, (110, 75, 50), (x, fy - 6, 8, 12))
        # nattduksbord + lampa
        rr(s, (170, 120, 85), (322, fy - 40, 26, 42), 4)
        pygame.draw.polygon(s, (255, 230, 150), [(328, fy - 62), (344, fy - 62), (349, fy - 42), (323, fy - 42)])
        pygame.draw.rect(s, (120, 90, 70), (334, fy - 42, 4, 6))

    def _lekrum(self, s):
        fy, W = self.floor_y, self.rw
        self._base(s, (255, 238, 176), (232, 196, 140))
        # vimplar
        cols = [(240, 90, 90), (90, 170, 240), (110, 210, 120), (250, 200, 60)]
        pygame.draw.line(s, (150, 120, 90), (0, 28), (W, 36), 2)
        for i, x in enumerate(range(14, W - 10, 34)):
            y = 28 + (x / W) * 8
            pygame.draw.polygon(s, cols[i % 4], [(x, y), (x + 24, y + 2), (x + 12, y + 28)])
        # matta
        pygame.draw.ellipse(s, (130, 190, 240), (70, fy + 8, 220, 50))
        pygame.draw.ellipse(s, (170, 215, 250), (96, fy + 16, 168, 34))
        # leksakslåda
        rr(s, (220, 90, 80), (18, fy - 40, 84, 44), 6)
        rr(s, (250, 130, 110), (14, fy - 52, 92, 16), 6)
        pygame.draw.circle(s, (250, 220, 90), (60, fy - 20), 8)
        pygame.draw.circle(s, (90, 170, 240), (36, fy - 56), 11)           # boll som sticker upp
        # klossar
        for (x, y, w, c) in [(268, fy - 22, 34, (240, 110, 110)), (304, fy - 22, 34, (110, 200, 130)), (286, fy - 56, 34, (110, 160, 240))]:
            rr(s, c, (x, y, w, w), 4)
            rr(s, shade(c, 40), (x + 6, y + 6, w - 12, w - 12), 3, 2)
        # hylla
        rr(s, (180, 130, 90), (150, 96, 130, 8), 3)
        pygame.draw.circle(s, (240, 120, 160), (180, 84), 12)
        rr(s, (120, 190, 240), (206, 72, 26, 24), 4)
        pygame.draw.polygon(s, (250, 200, 80), [(250, 96), (268, 66), (286, 96)])

    def _badrum(self, s):
        fy, W = self.floor_y, self.rw
        self._base(s, (196, 232, 240), (150, 190, 205), checker=(178, 214, 226))
        for x in range(0, W, 32):
            pygame.draw.line(s, (170, 210, 224), (x, 0), (x, fy), 1)
        for y in range(0, fy, 32):
            pygame.draw.line(s, (170, 210, 224), (0, y), (W, y), 1)
        # spegel
        rr(s, (255, 255, 255), (30, 50, 60, 74), 28)
        rr(s, (205, 235, 255), (36, 56, 48, 62), 24)
        # handduk
        pygame.draw.line(s, (140, 140, 150), (20, 140), (100, 140), 4)
        rr(s, (240, 130, 150), (40, 138, 32, 46), 4)
        # badkar: sett lite uppifrån – bakre kant, blå vattenyta, framvägg (ritas framför en hund som badar)
        rr(s, (255, 255, 255), (96, fy - 112, 218, 116), 22)                  # kar (bakre kant syns överst)
        rr(s, (236, 244, 250), (96, fy - 112, 218, 116), 22, 3)
        rr(s, (120, 185, 240), (110, fy - 102, 190, 54), 14)                  # VATTENYTAN (släpp hunden här)
        rr(s, (170, 215, 250), (110, fy - 102, 190, 54), 14, 3)
        for x in (150, 205, 262):                                             # små vågor
            pygame.draw.arc(s, (190, 225, 252), (x, fy - 78, 26, 10), 3.4, 6.0, 2)
        rr(s, (255, 255, 255), (96, fy - 50, 218, 52), 14)                    # framvägg
        pygame.draw.rect(s, (255, 255, 255), (96, fy - 50, 218, 14))
        pygame.draw.line(s, (214, 226, 236), (96, fy - 50), (314, fy - 50), 3)
        for x in (112, 282):
            rr(s, (210, 210, 220), (x, fy, 14, 10), 3)
        for x, y, r in [(118, fy - 100, 9), (136, fy - 104, 7), (286, fy - 98, 10), (270, fy - 104, 7)]:   # skum
            pygame.draw.circle(s, (255, 255, 255), (x, y), r)
            pygame.draw.circle(s, (170, 215, 255), (x, y), r, 2)
        pygame.draw.rect(s, (190, 190, 200), (292, fy - 152, 8, 44))          # kran
        pygame.draw.rect(s, (190, 190, 200), (272, fy - 156, 28, 8), border_radius=3)
        # badanka på karets kant
        pygame.draw.ellipse(s, (255, 220, 70), (250, fy - 124, 26, 16))
        pygame.draw.circle(s, (255, 220, 70), (272, fy - 128), 8)
        pygame.draw.polygon(s, (240, 140, 50), [(278, fy - 128), (287, fy - 126), (278, fy - 123)])

    def _kok(self, s):
        fy, W = self.floor_y, self.rw
        self._base(s, (208, 238, 214), (236, 226, 200), checker=(214, 202, 172))
        for x in range(0, W, 24):
            for y in range(fy - 88, fy - 8, 24):
                pygame.draw.rect(s, (232, 248, 236), (x, y, 23, 23))
        # köksskåp
        rr(s, (190, 140, 100), (14, fy - 52, 150, 54), 4)
        rr(s, (230, 220, 210), (8, fy - 62, 162, 14), 4)
        for x in (20, 92):
            rr(s, (210, 160, 115), (x, fy - 46, 66, 42), 3)
            pygame.draw.circle(s, (250, 230, 190), (x + 56, fy - 26), 3)
        rr(s, (200, 150, 110), (30, 24, 130, 44), 4)
        # kyl
        rr(s, (245, 248, 250), (200, fy - 150, 76, 154), 8)
        pygame.draw.line(s, (200, 205, 210), (200, fy - 80), (276, fy - 80), 3)
        rr(s, (150, 155, 165), (264, fy - 130, 5, 36), 2)
        rr(s, (150, 155, 165), (264, fy - 74, 5, 36), 2)
        # skålar på golvet
        rr(s, (220, 90, 80), (292, fy + 20, 46, 18), 6)
        pygame.draw.ellipse(s, (160, 100, 60), (296, fy + 17, 38, 10))
        rr(s, (90, 150, 225), (292, fy + 42, 46, 16), 6)
        pygame.draw.ellipse(s, (140, 200, 250), (296, fy + 39, 38, 10))
        # klocka
        pygame.draw.circle(s, (255, 255, 255), (250, 40), 22)
        pygame.draw.circle(s, (120, 100, 90), (250, 40), 22, 3)
        pygame.draw.line(s, (60, 50, 50), (250, 40), (250, 26), 3)
        pygame.draw.line(s, (60, 50, 50), (250, 40), (261, 44), 3)

    def _vardagsrum(self, s):
        fy, W = self.floor_y, self.rw
        self._base(s, (250, 218, 200), (206, 160, 112))
        # tavlor
        for (x, y, w, h, c) in [(130, 40, 56, 44, (150, 200, 240)), (200, 28, 40, 54, (240, 200, 110))]:
            rr(s, (140, 100, 70), (x - 4, y - 4, w + 8, h + 8), 3)
            pygame.draw.rect(s, c, (x, y, w, h))
        pygame.draw.polygon(s, (110, 180, 110), [(130, 84), (150, 58), (186, 84)])
        # matta
        pygame.draw.ellipse(s, (190, 110, 120), (70, fy + 10, 220, 46))
        pygame.draw.ellipse(s, (225, 150, 150), (92, fy + 17, 176, 32))
        # soffa
        rr(s, (70, 150, 160), (14, fy - 66, 140, 70), 14)
        rr(s, (90, 175, 185), (26, fy - 38, 116, 40), 10)
        rr(s, (60, 135, 145), (6, fy - 46, 24, 52), 10)
        rr(s, (60, 135, 145), (138, 46 + fy - 92, 24, 52), 10)
        rr(s, (250, 210, 90), (40, fy - 52, 28, 26), 6)
        # bokhylla
        rr(s, (160, 110, 75), (252, fy - 150, 86, 154), 4)
        for k, y in enumerate((fy - 140, fy - 100, fy - 60)):
            rr(s, (190, 140, 100), (258, y + 30, 74, 6), 2)
            x = 262
            for i in range(6):
                c = [(220, 90, 90), (90, 150, 220), (240, 200, 80), (110, 190, 120), (170, 110, 200), (240, 150, 90)][(i + k) % 6]
                w = 9 + (i * 3 + k) % 5
                pygame.draw.rect(s, c, (x, y + 4, w, 26))
                x += w + 1
        # växt
        rr(s, (200, 110, 80), (166, fy - 20, 28, 24), 4)
        for dx, dy in [(-14, -44), (0, -56), (14, -44), (-6, -34), (8, -34)]:
            pygame.draw.ellipse(s, (80, 170, 90), (180 + dx - 8, fy - 20 + dy, 16, 30))

    def _tradgard(self, s):
        fy, W, H = self.floor_y, self.rw, self.rh
        for y in range(fy + 10):
            t = y / (fy + 10)
            pygame.draw.line(s, (int(130 + 90 * t), int(195 + 40 * t), 250), (0, y), (W, y))
        pygame.draw.circle(s, (255, 235, 130), (W - 60, 58), 26)
        for cx, cy in [(90, 70), (210, 46)]:
            for dx, dy, r in [(0, 0, 18), (18, 4, 14), (-18, 6, 12), (8, -8, 12)]:
                pygame.draw.circle(s, (255, 255, 255), (cx + dx, cy + dy), r)
        pygame.draw.rect(s, (110, 190, 100), (0, fy - 20, W, H - fy + 20))
        pygame.draw.rect(s, (96, 176, 90), (0, fy + 18, W, H))
        for x in range(0, W, 24):                                     # staket
            rr(s, (250, 245, 235), (x, fy - 54, 18, 52), 3)
        pygame.draw.rect(s, (235, 228, 215), (0, fy - 42, W, 8))
        pygame.draw.rect(s, (235, 228, 215), (0, fy - 20, W, 8))
        pygame.draw.rect(s, (150, 105, 70), (W - 80, fy - 110, 20, 120))   # träd
        pygame.draw.circle(s, (70, 160, 80), (W - 70, fy - 130), 52)
        pygame.draw.circle(s, (90, 180, 95), (W - 94, fy - 112), 34)
        pygame.draw.circle(s, (90, 180, 95), (W - 40, fy - 112), 30)
        for x, y, c in [(150, fy + 40, (250, 120, 160)), (180, fy + 30, (250, 220, 80)), (210, fy + 44, (230, 140, 240))]:
            pygame.draw.line(s, (60, 140, 70), (x, y), (x, y + 18), 3)
            pygame.draw.circle(s, c, (x, y), 7)
            pygame.draw.circle(s, (255, 240, 150), (x, y), 3)
        # hundkoja
        rr(s, (200, 140, 90), (16, fy - 52, 96, 70), 6)
        pygame.draw.polygon(s, (180, 70, 60), [(6, fy - 50), (64, fy - 100), (122, fy - 50)])
        pygame.draw.ellipse(s, (60, 40, 30), (46, fy - 38, 36, 56))
        pygame.draw.rect(s, (60, 40, 30), (46, fy - 20, 36, 38))
