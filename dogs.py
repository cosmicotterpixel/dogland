"""Hundar: inläsning av sprites från assets/dogs/ samt själva Dog-klassen.

Varje bildfil i assets/dogs/ blir en hund. Namnet kommer från filnamnet.
En extra "hållen"-bild (när man lyfter/drar hunden) hittas automatiskt om filnamnet
innehåller något av orden holding / hallen / hållen / held / lyft, t.ex.
    Nisse.png  +  Holding_Nisse.png   (eller Nisse_holding.png)
"""
import math
import os
import random
import re

import pygame

import save

EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif")
HELD_WORDS = {"holding", "hold", "hallen", "hållen", "held", "lyft", "hand"}
SLEEP_WORDS = {"sleeping", "sleep", "sover", "sovande", "sova"}
SAD_WORDS = {"sad", "ledsen", "ledsna", "ledsam"}
CLOTHING_WORDS = {"clothing", "clothes", "kläder", "klader", "outfit", "dressed"}
WEAR_SECS = 300.0            # så länge har hunden kläderna på (5 minuter)
DIRTY_WORDS = {"dirty", "smutsig", "smutsiga", "smutsigt"}
DIRTY_EVERY = (240.0, 600.0)  # en hund (som har smutsig bild) blir smutsig efter så här många sekunder, slumpat
ALONE_AFTER = 60.0           # sekunder ensam i ett rum innan hunden blir ensam och ledsen
SPRITE_BOX = (170, 150)      # hundens storlek i huset (max bredd, max höjd)
THUMB_BOX = (96, 78)         # storlek i hundlistan
WORK_MAX = 640               # bilder förminskas till max så här många pixlar före bakgrundsborttagning
BG_VERSION = 3               # höj om bakgrundsborttagningen ändras (ogiltigförklarar cache)
ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "dogs")


# ---------------------------------------------------------------- sprite-inläsning
def _parse_name(filename):
    """-> (id, visningsnamn, typ) där typ är "base", "held", "sleep", "sad", "dirty" eller "clothing"."""
    stem = os.path.splitext(filename)[0]
    tokens = [t for t in re.split(r"[_\-\s]+", stem) if t]
    kind = "base"
    if any(t.lower() in HELD_WORDS for t in tokens):
        kind = "held"
    elif any(t.lower() in SLEEP_WORDS for t in tokens):
        kind = "sleep"
    elif any(t.lower() in SAD_WORDS for t in tokens):
        kind = "sad"
    elif any(t.lower() in DIRTY_WORDS for t in tokens):
        kind = "dirty"
    elif any(t.lower() in CLOTHING_WORDS for t in tokens):
        kind = "clothing"
    rest = [t for t in tokens if t.lower() not in HELD_WORDS | SLEEP_WORDS | SAD_WORDS | DIRTY_WORDS | CLOTHING_WORDS] or tokens
    name = " ".join(t if (t[:1].isupper() or any(c.isupper() for c in t)) else t.capitalize() for t in rest)
    return name.lower().replace(" ", "-"), name, kind


def remove_background(surf, tol=42):
    """Tar bort enfärgad (t.ex. vit) bakgrund som hänger ihop med bildens kant.
    Bilder som redan är genomskinliga i hörnen lämnas orörda."""
    surf = surf.convert_alpha()
    w, h = surf.get_size()
    corners = [surf.get_at(p) for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))]
    if sum(1 for c in corners if c.a < 200) >= 3:
        return surf
    bg = [sum(c[i] for c in corners) // 4 for i in range(3)]
    if max(abs(c[i] - bg[i]) for c in corners for i in range(3)) > 60:
        return surf                      # hörnen olika: ingen enfärgad bakgrund
    data = bytearray(pygame.image.tobytes(surf, "RGBA"))
    br, bgc, bb = bg
    seen = bytearray(w * h)
    removed = bytearray(w * h)

    def dist(i):
        o = i * 4
        return max(abs(data[o] - br), abs(data[o + 1] - bgc), abs(data[o + 2] - bb))

    stack = []
    for x in range(w):
        stack += [x, (h - 1) * w + x]
    for y in range(h):
        stack += [y * w, y * w + w - 1]
    while stack:
        i = stack.pop()
        if seen[i]:
            continue
        seen[i] = 1
        if dist(i) > tol:
            continue
        removed[i] = 1
        data[i * 4 + 3] = 0
        x = i % w
        if x > 0:
            stack.append(i - 1)
        if x < w - 1:
            stack.append(i + 1)
        if i >= w:
            stack.append(i - w)
        if i < w * (h - 1):
            stack.append(i + w)
    # två varv mjuk kant: pixlar vid borttagen yta får alpha efter hur långt de är från bakgrunden
    edge = []
    for _ in range(2):
        edge = []
        for i in range(w * h):
            if removed[i]:
                continue
            x = i % w
            nb = (x > 0 and removed[i - 1]) or (x < w - 1 and removed[i + 1]) or \
                 (i >= w and removed[i - w]) or (i < w * (h - 1) and removed[i + w])
            if nb:
                edge.append(i)
        for i in edge:
            a = min(255, int(dist(i) * 255 / 130))
            data[i * 4 + 3] = min(data[i * 4 + 3], a)
            if a < 200:
                removed[i] = 1
    return pygame.image.frombytes(bytes(data), (w, h), "RGBA").convert_alpha()


def _work_copy(path):
    """Läser bilden, förminskar och tar bort bakgrund. Resultatet cachas i ~/.dogland/cache."""
    st = os.stat(path)
    key = re.sub(r"\W+", "_", os.path.basename(path)) + "_%d_%d_v%d.png" % (st.st_mtime_ns // 1000, st.st_size, BG_VERSION)
    cache = os.path.join(save.save_dir(), "cache", key)
    if os.path.exists(cache):
        try:
            return pygame.image.load(cache).convert_alpha()
        except pygame.error:
            pass
    img = pygame.image.load(path).convert_alpha()
    w, h = img.get_size()
    f = min(1.0, WORK_MAX / max(w, h))
    if f < 1.0:
        img = pygame.transform.smoothscale(img, (max(1, int(w * f)), max(1, int(h * f))))
    img = remove_background(img)
    try:
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        pygame.image.save(img, cache)
    except (OSError, pygame.error):
        pass
    return img


def _fit(surf, box):
    w, h = surf.get_size()
    f = min(box[0] / w, box[1] / h)
    size = (max(1, round(w * f)), max(1, round(h * f)))
    if max(w, h) <= 64:                  # pixelkonst: behåll skarpa pixlar
        return pygame.transform.scale(surf, size)
    return pygame.transform.smoothscale(surf, size)


def _bbox(surf):
    r = surf.get_bounding_rect(min_alpha=20)
    return r if r.width and r.height else surf.get_rect()


def build_sprites(base, **extras):
    """-> dict {"base", "held", "sleep", "sad", "dirty", "clothing"} (saknade poser utelämnas), beskurna och skalade till
    SPRITE_BOX. Är bilderna lika stora beskärs och skalas de lika så att posen inte hoppar."""
    extras = {k: v for k, v in extras.items() if v is not None}
    imgs = dict(extras, base=base)
    if all(x.get_size() == base.get_size() for x in imgs.values()):
        rect = None
        for x in imgs.values():
            rect = _bbox(x) if rect is None else rect.union(_bbox(x))
        f = min(SPRITE_BOX[0] / rect.w, SPRITE_BOX[1] / rect.h)
        size = (max(1, round(rect.w * f)), max(1, round(rect.h * f)))
        return {k: pygame.transform.smoothscale(x.subsurface(rect).copy(), size) for k, x in imgs.items()}
    return {k: _fit(x.subsurface(_bbox(x)).copy(), SPRITE_BOX) for k, x in imgs.items()}


class DogType:
    def __init__(self, dog_id, name, sprite, held=None, placeholder=False, sleep=None, sad=None, dirty=None, clothing=None):
        self.id, self.name, self.sprite, self.held = dog_id, name, sprite, held
        self.placeholder = placeholder
        self.thumb = _fit(sprite, THUMB_BOX)
        self.flip = pygame.transform.flip(sprite, True, False)
        self.held_flip = pygame.transform.flip(held, True, False) if held else None
        # sovpose: ritad stående, roteras 90° så hunden ligger ner (huvudet åt vänster resp. höger)
        self.sleep_l = pygame.transform.rotate(sleep, 90) if sleep else None
        self.sleep_r = pygame.transform.rotate(sleep, -90) if sleep else None
        self.sad = sad
        self.dirty = dirty
        self.clothing = clothing
        self.clothing_flip = pygame.transform.flip(clothing, True, False) if clothing else None
        self.dirty_flip = pygame.transform.flip(dirty, True, False) if dirty else None
        self.sad_flip = pygame.transform.flip(sad, True, False) if sad else None
        self.bark_variant = sum(map(ord, dog_id)) % 3


def make_placeholder(idx):
    """Enkel, TYDLIGT MARKERAD platshållare. Används bara när assets/dogs/ är tom."""
    colors = [(200, 150, 90), (150, 150, 160), (230, 190, 120)]
    c = colors[idx % len(colors)]
    s = pygame.Surface(SPRITE_BOX, pygame.SRCALPHA)
    w, h = SPRITE_BOX
    pygame.draw.ellipse(s, c, (30, 50, 85, 48))
    pygame.draw.circle(s, c, (112, 42), 24)
    pygame.draw.ellipse(s, tuple(x * 2 // 3 for x in c), (96, 14, 14, 28))
    pygame.draw.ellipse(s, tuple(x * 2 // 3 for x in c), (118, 14, 14, 28))
    for x in (40, 62, 92, 108):
        pygame.draw.rect(s, c, (x, 88, 10, 24), border_radius=4)
    pygame.draw.line(s, c, (32, 60), (14, 38), 8)
    pygame.draw.circle(s, (30, 30, 30), (118, 40), 3)
    pygame.draw.circle(s, (30, 30, 30), (134, 46), 4)
    pygame.draw.rect(s, (255, 0, 200), (0, 0, w, h), 3, border_radius=8)
    font = pygame.font.Font(None, 22)
    t = font.render("PLATSHÅLLARE", True, (255, 255, 255))
    pygame.draw.rect(s, (255, 0, 200), (0, h - 24, w, 24), border_radius=6)
    s.blit(t, t.get_rect(center=(w // 2, h - 12)))
    return s


def load_dog_types(folder=None):
    folder = folder or ASSET_DIR
    files = []
    try:
        files = sorted(f for f in os.listdir(folder) if f.lower().endswith(EXTS) and not f.startswith("."))
    except OSError:
        pass
    groups = {}
    for f in files:
        dog_id, name, kind = _parse_name(f)
        g = groups.setdefault(dog_id, {"name": name, "base": None, "held": None, "sleep": None, "sad": None, "dirty": None, "clothing": None})
        if kind != "base":
            g[kind] = f
            if g["base"] is None:
                g["name"] = name
        else:
            g["base"], g["name"] = f, name
    types = []
    for dog_id, g in sorted(groups.items()):
        main = g["base"] or g["held"] or g["sleep"] or g["sad"] or g["dirty"] or g["clothing"]    # bara extra-bild finns: använd den som vanlig också
        try:
            base = _work_copy(os.path.join(folder, main))
            extra = {k: _work_copy(os.path.join(folder, g[k])) for k in ("held", "sleep", "sad", "dirty", "clothing") if g[k] and g["base"]}
            sp = build_sprites(base, **extra)
            sprite, held_s, sleep_s, sad_s = sp["base"], sp.get("held"), sp.get("sleep"), sp.get("sad")
        except (pygame.error, OSError) as e:
            print("Kunde inte läsa hundbild %s: %s" % (main, e))
            continue
        types.append(DogType(dog_id, g["name"], sprite, held_s, sleep=sleep_s, sad=sad_s, dirty=sp.get("dirty"), clothing=sp.get("clothing")))
    if not types:
        for i, n in enumerate(("Platshållare 1", "Platshållare 2")):
            types.append(DogType("_platshallare%d" % (i + 1), n, make_placeholder(i), placeholder=True))
    return types


# ---------------------------------------------------------------- Dog
GRAVITY = 1500.0


class Dog:
    def __init__(self, dtype, x, y, room):
        self.t = dtype
        self.x, self.y, self.room = float(x), float(y), room
        self.stats = {"hunger": 0.8, "thirst": 0.8, "happy": 0.7, "energy": 0.9}
        self.state, self.timer = "idle", random.uniform(1.0, 3.5)
        self.tx, self.ty = self.x, self.y
        self.facing = random.choice((-1, 1))
        self.phase = random.random() * 6.28
        self.t_age = 0.0
        self.held = False
        self.z, self.vz = 0.0, 0.0
        self.squash = 0.0
        self.hops = 0
        self.zzz_t = 0.0
        self.on_bed = False
        self.in_tub = False
        self.alone_t = 0.0       # sekunder ensam i sitt rum
        self.dressed = False     # har kläder på (visar klädbilden)
        self.wear_t = 0.0        # sekunder kvar med kläderna på
        self.dirty = False       # smutsig (visar den smutsiga bilden) tills den badas
        self.dirty_t = random.uniform(*DIRTY_EVERY)
        self.lonely = False      # ensam och ledsen
        self.partner = None      # samtalspartner (andra hunden) när hundarna möts och pratar
        self.word, self.say, self.chat_t = "", "", 0.0
        self.windows = []        # tider (sek) då hunden säger sitt ord i samtalet
        self.wet = 0.0           # sekunder kvar som hunden droppar vatten
        self.drip_t = 0.0

    @property
    def is_sad(self):
        return self.lonely

    # --- interaktioner (returnerar inget; effekter går via game)
    def end_chat(self):
        if self.state in ("meet", "wait", "chat"):
            self.state, self.timer = "idle", random.uniform(2.0, 5.0)
        self.partner, self.say = None, ""

    def wake(self):
        if self.state == "sleep":
            self.state, self.timer, self.on_bed = "idle", 1.0, False

    def start(self, state, dur, hops=0):
        self.wake()
        self.partner, self.say = None, ""
        self.state, self.timer, self.hops = state, dur, hops
        if hops:
            self.hop()

    def hop(self, v=430):
        if self.z <= 0.5:
            self.vz = v

    # --- uppdatering
    def update(self, dt, game):
        self.t_age += dt
        if not self.dirty and self.t.dirty is not None and not self.in_tub and not self.held and self.state != "sleep":
            self.dirty_t -= dt
            if self.dirty_t <= 0:
                self.dirty = True
                game.fx.dust(self.x, self.y)
                game.fx.dust(self.x, self.y - 40)
                game.audio.play("thud")
        if self.dressed:
            self.wear_t -= dt
            if self.wear_t <= 0:                       # tar av sig kläderna igen
                self.dressed = False
                game.fx.dust(self.x, self.y - 50, 8)
                game.fx.stars(self.x, self.y - 60, 4)
                game.audio.play("pop")
        if self.state != "chat" or self.held:
            self.say = ""
        s = self.stats
        slp = self.state == "sleep"
        s["hunger"] = max(0.0, s["hunger"] - 0.004 * dt)
        s["thirst"] = max(0.0, s["thirst"] - 0.005 * dt)
        s["energy"] = min(1.0, s["energy"] + 0.05 * dt) if slp else max(0.0, s["energy"] - 0.003 * dt)
        if min(s["hunger"], s["thirst"], s["energy"]) < 0.25:
            s["happy"] = max(0.0, s["happy"] - 0.01 * dt)
        if self.wet > 0 and not self.in_tub:          # blöt hund droppar (även medan den dras)
            self.wet -= dt
            self.drip_t -= dt
            if self.drip_t <= 0:
                self.drip_t = random.uniform(0.04, 0.09) + (6.0 - min(self.wet, 6.0)) * 0.03
                w, h = self.t.sprite.get_size()
                game.fx.drip(self.x + random.uniform(-w * 0.35, w * 0.35), self.y - self.z - random.uniform(0.05, 0.5) * h)
        if self.held:
            return
        # fysik (höjd över marken)
        if self.z > 0 or self.vz > 0:
            self.vz -= GRAVITY * dt
            self.z += self.vz * dt
            if self.z <= 0:
                self.z = 0
                if self.vz < -250:
                    self.squash = min(1.0, -self.vz / 700)
                    if self.in_tub:
                        game.audio.play("splash")
                        game.fx.bubbles(self.x, self.y - 30, 8)
                    elif self.state in ("happy", "play"):
                        game.audio.play("bounce")
                    else:
                        game.audio.play("thud")
                        game.fx.dust(self.x, self.y)
                self.vz = 0
                if self.hops > 0:
                    self.hops -= 1
                    if self.hops:
                        self.hop()
        self.squash = max(0.0, self.squash - dt * 4)
        st = self.state
        if st == "sleep":
            self.zzz_t -= dt
            if self.zzz_t <= 0:
                self.zzz_t = 1.1
                game.fx.zzz(self.x + 24, self.y - 80)
                game.audio.play("snore")
            return
        self.timer -= dt
        if st == "idle":
            if self.in_tub:
                self.timer = 1.0          # badar: går inte iväg
            elif self.is_sad:
                self.timer = 1.0          # ledsen: sitter still
            elif self.timer <= 0:
                lo, hi = game.house.floor_band(self.room)
                bx0, bx1 = game.house.x_range(self.room, self.t.sprite.get_width())
                self.tx = min(bx1, max(bx0, self.x + random.uniform(-150, 150)))
                self.ty = random.uniform(lo, hi)
                self.state = "walk"
        elif st == "walk":
            dx, dy = self.tx - self.x, self.ty - self.y
            d = math.hypot(dx, dy)
            if d < 3:
                self.state, self.timer = "idle", random.uniform(2.0, 6.0)
            else:
                sp = 45 * dt
                self.x += dx / d * min(sp, d)
                self.y += dy / d * min(sp, d)
                if abs(dx) > 2:
                    self.facing = 1 if dx > 0 else -1
        elif st in ("meet", "wait", "chat"):
            self.update_social(dt, game)
        elif st == "to_wardrobe":
            dx, dy = self.tx - self.x, self.ty - self.y
            d = math.hypot(dx, dy)
            if abs(dx) > 2:
                self.facing = 1 if dx > 0 else -1
            if d < 4:
                self.state, self.timer, self.facing = "dressing", 1.8, 1
                game.audio.play("click")
            else:
                step = min(75 * dt, d)
                self.x += dx / d * step
                self.y += dy / d * step
        elif st == "dressing":
            if int(self.t_age * 6) != int((self.t_age - dt) * 6):
                game.fx.stars(self.x, self.y - 60, 1)
            if self.timer <= 0:
                self.dressed, self.wear_t = True, WEAR_SECS
                self.state, self.timer = "idle", random.uniform(2.0, 4.0)
                game.fx.stars(self.x, self.y - 70, 8)
                game.fx.hearts(self.x, self.y - 100, 3)
                game.audio.play("happy")
        elif st in ("eat", "drink"):
            if int(self.t_age * 4) != int((self.t_age - dt) * 4):
                if st == "eat":
                    game.fx.crumbs(self.x + self.facing * 42, self.y - 12, 2)
                    game.audio.play_loop("eat")
                else:
                    game.fx.drops(self.x + self.facing * 42, self.y - 14, 2)
                    game.audio.play_loop("drink")
            if self.timer <= 0:
                game.audio.stop_loop("eat" if st == "eat" else "drink")
                s["hunger" if st == "eat" else "thirst"] = min(1.0, s["hunger" if st == "eat" else "thirst"] + 0.5)
                self.finish_happy(game)
        elif st == "play":
            if self.hops == 0 and self.z <= 0 and self.timer > 0.3:
                self.hops = 1
                self.hop(380)
            if self.timer <= 0:
                s["energy"] = max(0.0, s["energy"] - 0.12)
                self.finish_happy(game)
        elif st == "happy":
            if self.timer <= 0:
                self.state, self.timer = "idle", random.uniform(1.0, 3.0)

    def update_social(self, dt, game):
        p = self.partner
        if p is None or p.held or p not in game.dogs or p.partner is not self or p.room != self.room \
                or p.state not in ("meet", "wait", "chat"):
            self.end_chat()
            return
        st = self.state
        if st == "wait":
            self.facing = 1 if p.x > self.x else -1
            if self.timer <= 0:
                self.end_chat()
        elif st == "meet":
            gap = 0.8 * (self.t.sprite.get_width() + p.t.sprite.get_width()) / 2
            side = -1 if self.x < p.x else 1
            lo, hi = game.house.floor_band(self.room)
            x0, x1 = game.house.x_range(self.room, self.t.sprite.get_width())
            tx, ty = min(x1, max(x0, p.x + side * gap)), min(hi, max(lo, p.y))
            dx, dy = tx - self.x, ty - self.y
            d = math.hypot(dx, dy)
            if abs(dx) > 2:
                self.facing = 1 if dx > 0 else -1
            if d < 4 or self.timer < -14:
                game.start_chat(self, p)
            else:
                step = min(85 * dt, d)
                self.x += dx / d * step
                self.y += dy / d * step
        else:   # chat
            self.chat_t += dt
            self.facing = 1 if p.x > self.x else -1
            said = any(a <= self.chat_t < b for a, b in self.windows)
            text = self.word if said else ""
            if text and not self.say:
                game.audio.play_talk(self.word, self.t.bark_variant)
            self.say = text
            if self.chat_t >= 4.5:
                self.end_chat()

    def finish_happy(self, game):
        self.stats["happy"] = min(1.0, self.stats["happy"] + 0.2)
        self.state, self.timer = "happy", 1.2
        game.fx.hearts(self.x, self.y - 90, 4)
        game.fx.stars(self.x, self.y - 70, 5)
        game.audio.play("happy")
        self.start("happy", 1.2, hops=2)

    # --- utseende
    def pose(self):
        """-> (dy, sx, sy, vinkel i grader)"""
        t = self.t_age + self.phase
        dy, sx, sy, ang = -self.z, 1.0, 1.0, 0.0
        sq = self.squash
        sx, sy = sx + 0.22 * sq, sy - 0.22 * sq
        st = self.state
        if self.held:
            ang = math.sin(t * 5) * 5
            sy = 1.0 + 0.03 * math.sin(t * 8)
        elif st == "sleep" and self.t.sleep_l is not None:
            sy = 1.0 + 0.02 * math.sin(t * 2)
            dy += 8
        elif st == "sleep":
            sx, sy, ang = 1.08, 0.74 + 0.025 * math.sin(t * 2), 0
        elif st == "walk":
            dy -= abs(math.sin(t * 9)) * 4
            ang = math.sin(t * 9) * 3
        elif st == "chat" and self.say:
            dy -= abs(math.sin(t * 10)) * 3
            ang = math.sin(t * 12) * 3
        elif st in ("eat", "drink"):
            ang = (math.sin(t * 16) * 5 + 5) * -self.facing
            sy = 1 - 0.05 * abs(math.sin(t * 16))
        elif st == "happy" or st == "play":
            ang = math.sin(t * 14) * 7
        elif self.is_sad:
            sy -= 0.03 + 0.01 * math.sin(t * 1.5)
            ang = -1.5
        else:
            sy += 0.018 * math.sin(t * 2.4)
            sx -= 0.008 * math.sin(t * 2.4)
        return dy, sx, sy, ang

    def sleeps_left(self):
        """Huvudet åt vänster (mot kudden i sängen), annars åt det håll hunden tittar."""
        return self.on_bed or self.facing < 0

    def image(self):
        if self.dirty and self.t.dirty is not None and not (self.state == "sleep" and self.t.sleep_l is not None):
            return self.t.dirty if self.facing >= 0 else self.t.dirty_flip
        if self.state == "sleep" and not self.held and self.t.sleep_l is not None:
            return self.t.sleep_l if self.sleeps_left() else self.t.sleep_r
        if self.held and self.t.held is not None:
            return self.t.held if self.facing >= 0 else self.t.held_flip
        if self.is_sad and self.t.sad is not None and self.state in ("idle", "walk", "meet", "wait", "chat"):
            return self.t.sad if self.facing >= 0 else self.t.sad_flip
        if self.dressed and self.t.clothing is not None:
            return self.t.clothing if self.facing >= 0 else self.t.clothing_flip
        return self.t.sprite if self.facing >= 0 else self.t.flip

    def render(self):
        """-> (Surface, rect) färdigt transformerad, med midbottom vid hundens fötter."""
        dy, sx, sy, ang = self.pose()
        img = self.image()
        w, h = img.get_size()
        size = (max(1, int(w * sx)), max(1, int(h * sy)))
        if size != (w, h):
            img = pygame.transform.smoothscale(img, size)
        if abs(ang) > 0.3:
            img = pygame.transform.rotate(img, ang)
        rect = img.get_rect(midbottom=(int(self.x), int(self.y + dy - (14 if self.held else 0))))
        return img, rect

    def hit_rect(self):
        w, h = self.t.sprite.get_size()
        return pygame.Rect(int(self.x - w / 2), int(self.y - self.z - h), w, h)

    def most_urgent(self):
        s = self.stats
        for key in ("hunger", "thirst", "energy"):
            if s[key] < 0.25 and not (key == "energy" and self.state == "sleep"):
                return {"hunger": "food", "thirst": "water", "energy": "sleep"}[key]
        return None
