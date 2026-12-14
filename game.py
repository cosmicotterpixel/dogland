"""Dogland: spelloopen, hus, hundar, interaktioner och sparning."""
import math
import random

import pygame

import save
from pastel import pastel, pdraw
from audio import Audio
import dogs as dogs_mod
from dogs import Dog, load_dog_types
from effects import Effects
from house import House
from ui import DogPanel, Toolbar, TOOL_ORDER, TOOL_LABEL, draw_icon, INK

WIDTH, HEIGHT = 1280, 720
AUTOSAVE_SECS = 15.0
DRAG_PIXELS = 6


class Game:
    def __init__(self, screen, audio=True, dog_dir=None):
        self.screen = screen
        self.running = True
        self.house = House()
        self.fx = Effects()
        self.audio = Audio(audio)
        self.types = load_dog_types(dog_dir)
        self.by_id = {t.id: t for t in self.types}
        self.panel = DogPanel(self.types)
        self.toolbar = Toolbar()
        self.dogs = []
        self.tool = "pet"
        self.drag = None
        self.mouse = (0, 0)
        self.font = pygame.font.Font(None, 24)
        self.big = pygame.font.Font(None, 34)
        self.autosave = AUTOSAVE_SECS
        self.social_t = random.uniform(5.0, 9.0)
        self.dress_t = random.uniform(12.0, 25.0)
        self.time = 0.0
        self.load()

    # ------------------------------------------------------------ spara/ladda
    def load(self):
        data = save.load()
        self.tool = data.get("tool") if data.get("tool") in TOOL_ORDER else "pet"
        self.audio.set_muted(bool(data.get("muted", False)))
        for d in data.get("dogs", []):
            dt = self.by_id.get(d.get("id"))
            room = d.get("room")
            if not dt or room not in self.house.rooms or any(x.t is dt for x in self.dogs):
                continue
            try:
                dog = Dog(dt, float(d["x"]), float(d["y"]), room)
                for k in dog.stats:
                    dog.stats[k] = max(0.0, min(1.0, float(d.get("stats", {}).get(k, dog.stats[k]))))
            except (KeyError, TypeError, ValueError):
                continue
            if d.get("sleeping"):
                dog.state, dog.on_bed = "sleep", bool(d.get("on_bed"))
            dog.dirty = bool(d.get("dirty")) and dt.dirty is not None
            try:
                dog.dressed = bool(d.get("dressed")) and dt.clothing is not None
                dog.wear_t = max(1.0, float(d.get("wear", dogs_mod.WEAR_SECS))) if dog.dressed else 0.0
            except (TypeError, ValueError):
                dog.dressed, dog.wear_t = False, 0.0
            dog.in_tub = bool(d.get("in_tub")) and room == "badrum"
            try:
                dog.alone_t = max(0.0, float(d.get("alone", 0.0)))
            except (TypeError, ValueError):
                pass
            dog.lonely = dog.alone_t >= dogs_mod.ALONE_AFTER
            self.dogs.append(dog)

    def save(self):
        data = {"version": 1, "tool": self.tool, "muted": self.audio.muted, "dogs": [
            {"id": d.t.id, "room": d.room, "x": round(d.x, 1), "y": round(d.y, 1),
             "stats": {k: round(v, 3) for k, v in d.stats.items()},
             "sleeping": d.state == "sleep", "on_bed": d.on_bed, "in_tub": d.in_tub,
             "alone": round(d.alone_t, 1), "dirty": d.dirty,
             "dressed": d.dressed, "wear": round(d.wear_t, 1)}
            for d in self.dogs if not d.held]}
        return save.write(data)

    # ------------------------------------------------------------ hjälp
    def placed_ids(self):
        return {d.t.id for d in self.dogs}

    def dog_at(self, pos):
        for d in sorted((d for d in self.dogs if not d.held), key=lambda d: -d.y):
            if d.hit_rect().collidepoint(pos):
                return d
        return None

    def place(self, dog, mouse):
        """Släpper hunden vid musen. Returnerar False om släppet inte räknas (utanför rum)."""
        h = self.house
        room = h.room_at(mouse)
        if room is None:
            return False
        lo, hi = h.floor_band(room)
        x0, x1 = h.x_range(room, dog.t.sprite.get_width())
        dog.x = min(x1, max(x0, dog.x))
        ground = min(hi, max(lo, dog.y))
        on_bed = room == "sovrum" and h.bed_rect.collidepoint(mouse)
        if on_bed:
            bx0, bx1 = h.bed_rect.x + 50, h.bed_rect.right - 50
            dog.x = min(bx1, max(bx0, dog.x))
            ground = h.bed_feet_y
        in_tub = room == "badrum" and h.tub_rect.collidepoint(mouse)
        if in_tub:
            c = max(0, (h.tub_water.w - dog.t.sprite.get_width()) // 2) + 14
            dog.x = min(h.tub_water.centerx + c, max(h.tub_water.centerx - c, dog.x))
            ground = h.tub_feet_y
        dog.in_tub = in_tub
        dog.z = max(0.0, ground - dog.y) if dog.y < ground else 0.0
        dog.vz = 0.0
        dog.y = ground
        dog.tx, dog.ty, dog.room = dog.x, dog.y, room
        dog.held = False
        dog.partner, dog.say = None, ''
        dog.state, dog.timer = "idle", random.uniform(1.5, 3.5)
        if on_bed:
            dog.state, dog.on_bed = "sleep", True
        else:
            dog.on_bed = False
        if in_tub:
            self.fx.bubbles(dog.x, h.tub_water.centery, 10)
            if dog.dirty:                               # ren igen!
                dog.dirty = False
                dog.dirty_t = random.uniform(*dogs_mod.DIRTY_EVERY)
                self.fx.bubbles(dog.x, h.tub_water.centery, 10)
                self.fx.stars(dog.x, dog.y - 70, 6)
                self.audio.play("happy")
            self.audio.play("splash")
            dog.wet = 0.0
            dog.stats["happy"] = min(1.0, dog.stats["happy"] + 0.1)
            self.fx.hearts(dog.x, dog.y - 90, 2)
        if dog.z <= 0:
            self.audio.play("pop")
        return True

    # ------------------------------------------------------------ interaktion
    def interact(self, dog, tool=None):
        tool = tool or self.tool
        s = dog.stats
        cx, top = dog.x, dog.y - dog.t.sprite.get_height()
        if tool == "sleep":
            if dog.state == "sleep":
                dog.wake()
                self.audio.play("pop")
            else:
                dog.state, dog.timer, dog.on_bed = "sleep", 0, False
                dog.zzz_t = 0.2
                self.audio.play("click")
            return
        if dog.state == "sleep":
            dog.wake()
        if tool == "pet":
            s["happy"] = min(1.0, s["happy"] + 0.12)
            dog.start("happy", 1.3, hops=1)
            self.fx.hearts(cx, top, 4)
            self.audio.play("pet")
            if random.random() < 0.5:
                self.audio.play("bark", dog.t.bark_variant)
        elif tool == "food":
            dog.start("eat", 2.4)
            self.audio.play("pop")
        elif tool == "water":
            dog.start("drink", 3.0)
            self.audio.play("pop")
        elif tool == "play":
            dog.start("play", 3.4)
            self.fx.notes(cx, top, 2)
            self.audio.play("bark", dog.t.bark_variant)

    def select_tool(self, key):
        if key == "mute":
            self.audio.toggle_mute()
        else:
            self.tool = key
            self.audio.play("click")

    # ------------------------------------------------------------ händelser
    def handle_event(self, e):
        if e.type == pygame.QUIT:
            self.running = False
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.running = False
            elif e.key == pygame.K_m:
                self.audio.toggle_mute()
            elif pygame.K_1 <= e.key <= pygame.K_5:
                self.select_tool(TOOL_ORDER[e.key - pygame.K_1])
            elif e.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()
        elif e.type == pygame.MOUSEWHEEL:
            self.panel.wheel(e.y)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.mouse = e.pos
            self.mouse_down(e.pos)
        elif e.type == pygame.MOUSEMOTION:
            self.mouse = e.pos
            self.mouse_move(e.pos)
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.mouse = e.pos
            self.mouse_up(e.pos)

    def mouse_down(self, pos):
        hit = self.toolbar.hit(pos)
        if hit:
            self.select_tool(hit)
            return
        if self.panel.rect.collidepoint(pos):
            dt = self.panel.item_at(pos)
            if dt and dt.id not in self.placed_ids():
                dog = Dog(dt, pos[0], pos[1] + 50, None)
                dog.held = True
                self.drag = {"dog": dog, "off": (0, 50), "start": pos, "moved": True, "new": True, "origin": None}
                self.audio.play("pop")
            return
        dog = self.dog_at(pos)
        if dog:
            self.drag = {"dog": dog, "off": (dog.x - pos[0], dog.y - pos[1]), "start": pos, "moved": False,
                         "new": False, "origin": (dog.x, dog.y, dog.room, dog.state, dog.on_bed, dog.in_tub)}

    def mouse_move(self, pos):
        d = self.drag
        if not d:
            return
        dog = d["dog"]
        if not d["moved"] and math.hypot(pos[0] - d["start"][0], pos[1] - d["start"][1]) > DRAG_PIXELS:
            d["moved"] = True
            dog.wake()
            dog.held, dog.z, dog.vz = True, 0.0, 0.0
            if dog.in_tub:                                 # lyfts ur badkaret: blöt och droppar en stund
                dog.in_tub, dog.wet = False, 8.0
            self.audio.play("pop")
        if d["moved"]:
            if abs(pos[0] - dog.x) > 3:
                dog.facing = 1 if pos[0] + d["off"][0] > dog.x else -1
            dog.x, dog.y = pos[0] + d["off"][0], pos[1] + d["off"][1]

    def mouse_up(self, pos):
        d, self.drag = self.drag, None
        if not d:
            return
        dog = d["dog"]
        if not d["moved"]:
            self.interact(dog)
            return
        if self.panel.rect.collidepoint(pos):             # tillbaka till listan
            if dog in self.dogs:
                self.dogs.remove(dog)
            self.audio.play("pop")
            return
        if self.place(dog, pos):
            if dog not in self.dogs:
                self.dogs.append(dog)
            return
        if d["new"]:                                      # släppt utanför huset: ingen hund
            return
        dog.x, dog.y, dog.room, dog.state, dog.on_bed, dog.in_tub = d["origin"]   # tillbaka där den stod
        dog.held, dog.z = False, 0.0
        if dog.in_tub:
            dog.wet = 0.0
        dog.tx, dog.ty = dog.x, dog.y

    # ------------------------------------------------------------ hundar som pratar
    def free_for_chat(self, d):
        return (d.state in ("idle", "walk") and not d.is_sad and not d.held and not d.in_tub and not d.on_bed
                and d.partner is None and d.z <= 0)

    def start_social(self):
        """Två lediga hundar i samma rum: den ena går fram till den andra för att prata."""
        by_room = {}
        for d in self.dogs:
            if self.free_for_chat(d):
                by_room.setdefault(d.room, []).append(d)
        rooms = [r for r, ds in by_room.items() if len(ds) >= 2]
        if not rooms:
            return False
        a, b = random.sample(by_room[random.choice(rooms)], 2)
        a.state, a.partner, a.timer = "meet", b, 0.0
        b.state, b.partner, b.timer = "wait", a, 14.0
        return True

    def start_dressing(self):
        """En hund i sovrummet (som har klädbild) går ibland till garderoben och klär på sig."""
        h = self.house
        cand = [d for d in self.dogs if d.room == "sovrum" and d.t.clothing is not None and not d.dressed
                and d.state in ("idle", "walk") and not d.held and not d.on_bed and not d.in_tub and d.z <= 0]
        if not cand or random.random() > 0.6:
            return False
        d = random.choice(cand)
        x0, x1 = h.x_range("sovrum", d.t.sprite.get_width())
        d.tx, d.ty = min(x1, max(x0, h.wardrobe_stand[0])), h.wardrobe_stand[1]
        d.state, d.partner = "to_wardrobe", None
        return True

    def start_chat(self, a, b):
        """Båda är på plats: en säger Bark och den andra Woof, aldrig samtidigt."""
        a.word, b.word = random.sample(("Bark", "Woof"), 2)
        a.windows = [(0.3, 1.4), (3.2, 4.3)]      # a pratar, b svarar emellan; fönstren överlappar aldrig
        b.windows = [(1.75, 2.85)]
        for d in (a, b):
            d.state, d.chat_t, d.say = "chat", 0.0, ""

    def update_loneliness(self, dt):
        """Ensam i ett rum i en minut -> ensam och ledsen. Sällskap i rummet -> glad igen."""
        count = {}
        for d in self.dogs:
            if not d.held:
                count[d.room] = count.get(d.room, 0) + 1
        for d in self.dogs:
            if d.held:
                continue
            if count[d.room] >= 2:
                d.alone_t = 0.0
                if d.lonely and d.state in ("idle", "walk", "meet", "wait", "chat"):
                    d.lonely = False
                    self.cheer(d)
            elif d.state != "sleep":
                d.alone_t += dt
                if not d.lonely and d.alone_t >= dogs_mod.ALONE_AFTER:
                    d.lonely = True
                    d.stats["happy"] = min(d.stats["happy"], 0.3)
                    self.audio.play("whine")

    def cheer(self, dog):
        """Stor glad reaktion (efter klapp när den var ledsen, eller när den fått sällskap)."""
        dog.stats["happy"] = min(1.0, dog.stats["happy"] + 0.3)
        dog.start("happy", 1.8, hops=3)
        self.fx.hearts(dog.x, dog.y - dog.t.sprite.get_height(), 8)
        self.fx.stars(dog.x, dog.y - dog.t.sprite.get_height() + 30, 8)
        self.audio.play("happy")

    # ------------------------------------------------------------ uppdatera
    def update(self, dt):
        self.time += dt
        self.social_t -= dt
        self.dress_t -= dt
        if self.dress_t <= 0:
            self.dress_t = random.uniform(20.0, 45.0)
            self.start_dressing()
        if self.social_t <= 0:
            self.social_t = random.uniform(8.0, 16.0)
            self.start_social()
        for dog in self.dogs:
            dog.update(dt, self)
        if self.drag and self.drag["new"]:
            self.drag["dog"].update(dt, self)
        self.update_loneliness(dt)
        self.fx.update(dt)
        self.autosave -= dt
        if self.autosave <= 0:
            self.autosave = AUTOSAVE_SECS
            self.save()

    # ------------------------------------------------------------ rita
    def draw_dog(self, s, dog):
        sh_y = dog.y
        if dog.held:                                       # skugga där den skulle landa
            h = self.house
            room = h.room_at(self.mouse)
            if room:
                lo, hi = h.floor_band(room)
                sh_y = min(hi, max(lo, dog.y))
                if room == "sovrum" and h.bed_rect.collidepoint(self.mouse):
                    sh_y = h.bed_feet_y
        w = dog.t.sprite.get_width()
        k = 1.0 - min(0.5, max(0.0, (sh_y - dog.y + dog.z) / 260.0)) if dog.held or dog.z > 0 else 1.0
        sh = pygame.Surface((int(w * 0.8 * k) + 2, 16), pygame.SRCALPHA)
        pdraw.ellipse(sh, (0, 0, 0, 70), sh.get_rect())
        s.blit(sh, sh.get_rect(center=(int(dog.x), int(sh_y) - 2)))
        img, rect = dog.render()
        # skål/boll
        fx = dog.x + dog.facing * 46
        if dog.state == "eat":
            pdraw.ellipse(s, (160, 100, 60), (fx - 18, dog.y - 16, 36, 12))
            pdraw.polygon(s, (225, 85, 75), [(fx - 20, dog.y - 11), (fx + 20, dog.y - 11), (fx + 14, dog.y + 2), (fx - 14, dog.y + 2)])
            pdraw.ellipse(s, (190, 130, 80), (fx - 14, dog.y - 20, 28, 10))
        elif dog.state == "drink":
            pdraw.polygon(s, (90, 150, 225), [(fx - 20, dog.y - 11), (fx + 20, dog.y - 11), (fx + 14, dog.y + 2), (fx - 14, dog.y + 2)])
            pdraw.ellipse(s, (150, 205, 250), (fx - 18, dog.y - 17, 36, 12))
        s.blit(img, rect)
        if dog.state == "play":
            bx = dog.x + dog.facing * 52
            by = dog.y - 12 - abs(math.sin(dog.t_age * 7)) * 50
            pdraw.circle(s, (240, 90, 80), (bx, by), 12)
            pdraw.circle(s, (255, 190, 180), (bx - 4, by - 4), 3)
            pdraw.arc(s, (255, 255, 255), (bx - 9, by - 9, 18, 18), 0.6, 2.5, 2)
        # behovsbubbla
        if dog.is_sad and dog.t.sad is None and not dog.held and dog.state in ("idle", "walk", "meet", "wait", "chat"):
            self.draw_sad_cloud(s, dog, rect)           # saknas ledsen sprite: regnmoln över hunden
        if dog.lonely and not dog.held:
            self.draw_miss_friend(s, dog, rect)
        if dog.say:
            self.draw_speech(s, dog, rect, dog.say)
        need = None if dog.held or dog.say else dog.most_urgent()
        if need and dog.state not in ("eat", "drink"):
            bx, by = int(dog.x), rect.top - 20 + int(math.sin(self.time * 4) * 3)
            pdraw.circle(s, (255, 255, 255), (bx, by), 20)
            pdraw.circle(s, (200, 170, 140), (bx, by), 20, 2)
            pdraw.polygon(s, (255, 255, 255), [(bx - 6, by + 16), (bx + 6, by + 16), (bx, by + 26)])
            draw_icon(s, {"food": "food", "water": "water", "sleep": "sleep"}[need], bx, by, 20)

    def draw_wardrobe_open(self, s):
        r = self.house.wardrobe_rect
        pdraw.rect(s, (90, 60, 45), (r.x + 12, r.y + 10, r.w - 24, r.h - 24), border_radius=3)
        for k, c in enumerate(((240, 150, 170), (150, 190, 240), (250, 210, 110))):
            pdraw.rect(s, c, (r.x + 18 + k * 17, r.y + 24, 12, 40), border_radius=3)
        pdraw.polygon(s, (196, 146, 108), [(r.x + 12, r.y + 10), (r.x - 6, r.y + 20), (r.x - 6, r.bottom - 22), (r.x + 12, r.bottom - 14)])
        pdraw.polygon(s, (196, 146, 108), [(r.right - 12, r.y + 10), (r.right + 6, r.y + 20), (r.right + 6, r.bottom - 22), (r.right - 12, r.bottom - 14)])

    def draw_tub_front(self, s, dog):
        h = self.house
        wl = int(dog.y - h.tub_depth)                     # vattenlinjen på hunden
        w = h.tub_water
        hw = dog.t.sprite.get_width() // 2 + 6
        x0, x1 = max(w.x, int(dog.x) - hw), min(w.right, int(dog.x) + hw)
        water = pygame.Rect(x0, wl, x1 - x0, h.tub_front.y - wl)
        veil = pygame.Surface(water.size, pygame.SRCALPHA)
        veil.fill(pastel((110, 175, 235)) + (150,))
        s.blit(veil, water)
        pygame.draw.line(s, (235, 248, 255), (x0, wl), (x1, wl), 3)    # vattenlinjen
        f = h.tub_front
        s.blit(h.bg, f, f)

    def draw_miss_friend(self, s, dog, rect):
        """Tankebubbla med en liten hund i: 'jag saknar en kompis' (en annan hunds bild)."""
        i = self.types.index(dog.t)
        other = self.types[(i + 1) % len(self.types)]
        th = other.thumb
        k = 46 / th.get_height()
        icon = pygame.transform.smoothscale(th, (max(1, int(th.get_width() * k)), 46))
        b = pygame.Rect(0, 0, icon.get_width() + 26, 64)
        bob = int(math.sin(self.time * 3) * 3)
        b.midbottom = (int(dog.x + dog.facing * 40), rect.top - (46 if dog.t.sad is None else 18) + bob)
        for (dx, dy, r) in ((-dog.facing * 16, 22, 5), (-dog.facing * 24, 34, 3)):
            pdraw.circle(s, (255, 255, 255), (b.centerx + dx, b.bottom + dy - 10), r)
            pdraw.circle(s, (200, 170, 140), (b.centerx + dx, b.bottom + dy - 10), r, 2)
        pdraw.ellipse(s, (255, 255, 255), b)
        pdraw.ellipse(s, (200, 170, 140), b, 3)
        s.blit(icon, icon.get_rect(center=b.center))

    def draw_sad_cloud(self, s, dog, rect):
        cx, cy = int(dog.x), rect.top - 14
        for dx, dy, r in ((-14, 4, 11), (0, -4, 14), (14, 4, 11), (0, 6, 11)):
            pdraw.circle(s, (150, 160, 180), (cx + dx, cy + dy), r)
        for k in range(3):
            ph = (self.time * 1.6 + k * 0.33) % 1.0
            pdraw.line(s, (90, 150, 230), (cx - 10 + k * 10, cy + 18 + ph * 26), (cx - 10 + k * 10, cy + 24 + ph * 26), 2)

    def draw_speech(self, s, dog, rect, text):
        t = self.big.render(text, True, INK)
        b = t.get_rect().inflate(28, 18)
        b.midbottom = (int(dog.x + dog.facing * 14), rect.top - 8 + int(math.sin(self.time * 6) * 2))
        pdraw.rect(s, (255, 255, 255), b, border_radius=14)
        pdraw.rect(s, (200, 170, 140), b, 3, border_radius=14)
        tx = b.centerx - dog.facing * 6
        pdraw.polygon(s, (255, 255, 255), [(tx - 8, b.bottom - 2), (tx + 8, b.bottom - 2), (tx - dog.facing * 4, b.bottom + 12)])
        s.blit(t, t.get_rect(center=b.center))

    def draw_label(self, s, dog):
        r = dog.hit_rect()
        name = self.font.render(dog.t.name, True, INK)
        w = max(name.get_width(), 92) + 20
        box = pygame.Rect(0, 0, w, 54)
        box.midbottom = (int(dog.x), max(60, r.top - 8))
        box.clamp_ip(pygame.Rect(176, 0, 1100, 640))
        tmp = pygame.Surface(box.size, pygame.SRCALPHA)
        pdraw.rect(tmp, (255, 252, 240, 235), tmp.get_rect(), border_radius=10)
        pdraw.rect(tmp, (190, 150, 110), tmp.get_rect(), 2, border_radius=10)
        s.blit(tmp, box)
        s.blit(name, name.get_rect(midtop=(box.centerx, box.y + 5)))
        cols = {"hunger": (230, 120, 70), "thirst": (80, 160, 240), "happy": (240, 80, 120), "energy": (240, 200, 60)}
        x = box.x + 10
        bw = (box.w - 20 - 3 * 4) // 4
        for key, c in cols.items():
            pdraw.rect(s, (225, 215, 200), (x, box.bottom - 16, bw, 8), border_radius=4)
            pdraw.rect(s, c, (x, box.bottom - 16, max(2, int(bw * dog.stats[key])), 8), border_radius=4)
            x += bw + 4

    def draw(self):
        s = self.screen
        s.blit(self.house.bg, (0, 0))
        held = self.drag["dog"] if self.drag and self.drag["moved"] else None
        if held:
            room = self.house.room_at(self.mouse)
            if room:
                pdraw.rect(s, (255, 230, 90), self.house.rooms[room], 4, border_radius=4)
                if room == "sovrum" and self.house.bed_rect.collidepoint(self.mouse):
                    pdraw.rect(s, (255, 255, 255), self.house.bed_rect.inflate(-20, -40).move(0, 30), 3, border_radius=10)
        if any(d.state == "dressing" for d in self.dogs):
            self.draw_wardrobe_open(s)
        for dog in sorted((d for d in self.dogs if not d.held), key=lambda d: d.y):
            self.draw_dog(s, dog)
            if dog.in_tub:      # kroppen nedsänkt: vattnet och karets framvägg ritas över hunden
                self.draw_tub_front(s, dog)
        self.panel.draw(s, self.placed_ids(), held.t.id if held and self.drag["new"] else None)
        self.toolbar.draw(s, self.tool, self.audio.muted, self.toolbar.hit(self.mouse))
        if not self.dogs and not held:
            self.draw_hint(s)
        elif not held and not any(d.state != "idle" for d in self.dogs):
            pass
        if held:
            self.draw_dog(s, held)
        else:
            hov = self.dog_at(self.mouse)
            if hov:
                self.draw_label(s, hov)
        self.fx.draw(s)
        if self.mouse[1] < 640 and self.mouse[0] > 172 and not held:
            draw_icon(s, {"pet": "pet", "food": "food", "water": "water", "play": "ball", "sleep": "sleep"}[self.tool],
                      self.mouse[0] + 22, self.mouse[1] + 22, 18)

    def draw_hint(self, s):
        text = self.big.render("Dra en hund från listan till vänster in i huset!", True, INK)
        r = text.get_rect(center=(720, 330)).inflate(40, 30)
        r.left = 236
        pdraw.rect(s, (255, 252, 240), r, border_radius=16)
        pdraw.rect(s, (190, 150, 110), r, 3, border_radius=16)
        s.blit(text, text.get_rect(center=r.center))
        ax = 196 + int(math.sin(self.time * 5) * 6)
        pdraw.polygon(s, (250, 170, 60), [(ax, 330), (ax + 26, 314), (ax + 26, 346)])
