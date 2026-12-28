"""Röktest: kör spelet headless.   python smoke_test.py"""
import os
import sys
import tempfile

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
tmp = tempfile.mkdtemp(prefix="dogland-test-")
os.environ["DOGLAND_HOME"] = os.path.join(tmp, "home")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame  # noqa: E402

import dogs  # noqa: E402
import save  # noqa: E402
from game import Game, WIDTH, HEIGHT  # noqa: E402


def ev(g, typ, pos, **kw):
    g.handle_event(pygame.event.Event(typ, pos=pos, button=1, **kw))


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))

    # 0. ät-/dricksljud: filerna finns och Audio klarar både med och utan fil
    sdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "sounds")
    assert os.path.exists(os.path.join(sdir, "crunch.wav")) and os.path.exists(os.path.join(sdir, "drinking.wav"))
    import audio
    a = audio.Audio()
    assert a.ok and set(a.file_sounds) == {"eat", "drink"} and a.file_sounds["drink"].get_length() > 0.5
    for kind in ("eat", "drink"):
        a.play_loop(kind); a.play_loop(kind); a.stop_loop(kind)
    audio.SOUND_DIR = os.path.join(tmp, "finns_inte")
    b = audio.Audio()
    assert b.ok and not b.file_sounds and "crunch0" in b.sounds and "drink0" in b.sounds
    for kind in ("eat", "drink"):
        b.play_loop(kind); b.play_loop(kind); b.stop_loop(kind)
    b.play_talk("Bark"); b.play_talk("Woof")
    assert set(a.talk_sounds) == {"Bark", "Woof"} and not b.talk_sounds
    a.play_talk("Bark"); a.play_talk("Woof")
    audio.SOUND_DIR = sdir

    # 1. bakgrundsborttagning: vit bakgrund blir genomskinlig, hunden består, vitt "öga" inne i hunden består
    img = pygame.Surface((200, 160))
    img.fill((255, 255, 255))
    pygame.draw.ellipse(img, (40, 30, 60), (50, 40, 100, 90))
    pygame.draw.circle(img, (255, 255, 255), (100, 80), 10)
    out = dogs.remove_background(img)
    assert out.get_at((2, 2)).a == 0, "bakgrunden borde vara borta"
    assert out.get_at((100, 100)).a == 255, "hunden borde finnas kvar"
    assert out.get_at((100, 80)).a == 255, "vitt inuti hunden ska stanna"

    # 2. sprite-mapp: en hund med hållen-bild, en utan, en hållen-bild enligt Namn_holding
    d = os.path.join(tmp, "dogs")
    os.makedirs(d)
    for name, col in (("Pelle.png", (200, 120, 60)), ("Holding_Pelle.png", (220, 140, 80)),
                      ("Lilla_Sotis.png", (60, 60, 60)), ("Bamse.png", (150, 100, 70)), ("Sleeping_Pelle.png", (180, 100, 50)), ("Sad_Pelle.jpeg", (120, 80, 50)), ("Dirty_Pelle.png", (90, 60, 40)), ("Clothing_Pelle.png", (60, 160, 90)), ("Bamse_holding.png", (160, 110, 80))):
        s = pygame.Surface((300, 240))
        s.fill((255, 255, 255))
        pygame.draw.ellipse(s, col, (60, 50, 180, 150))
        pygame.image.save(s, os.path.join(d, name))
    types = dogs.load_dog_types(d)
    by = {t.id: t for t in types}
    assert set(by) == {"pelle", "lilla-sotis", "bamse"}, set(by)
    assert by["pelle"].held is not None and by["bamse"].held is not None and by["lilla-sotis"].held is None
    assert by["pelle"].name == "Pelle" and by["lilla-sotis"].name == "Lilla Sotis"
    assert by["pelle"].sprite.get_size() == by["pelle"].held.get_size()
    assert by["pelle"].sleep_l is not None and by["bamse"].sleep_l is None
    assert by["pelle"].clothing is not None and by["bamse"].clothing is None and by["pelle"].clothing.get_size() == by["pelle"].sprite.get_size()
    assert by["pelle"].dirty is not None and by["bamse"].dirty is None and by["pelle"].dirty.get_size() == by["pelle"].sprite.get_size()
    assert by["pelle"].sad is not None and by["bamse"].sad is None and by["pelle"].sad.get_size() == by["pelle"].sprite.get_size()
    assert by["pelle"].sleep_l.get_size() == by["pelle"].sleep_r.get_size()[::1]
    assert by["pelle"].sprite.get_width() <= dogs.SPRITE_BOX[0]

    # 3. tom mapp -> platshållare
    e = os.path.join(tmp, "empty")
    os.makedirs(e)
    assert all(t.placeholder for t in dogs.load_dog_types(e))

    # 4. spelet: dra in hundar, interagera, spara, ladda
    g = Game(screen, dog_dir=d)
    g.audio.music_ready.wait(30)
    for _ in range(30):
        g.update(1 / 60)
        g.draw()
    for i in range(3):
        a = g.panel.item_rect(i).center
        ev(g, pygame.MOUSEBUTTONDOWN, a)
        for k in range(1, 9):
            p = (a[0] + (450 + i * 250 - a[0]) * k // 8, a[1] + (450 - a[1]) * k // 8)
            ev(g, pygame.MOUSEMOTION, p, rel=(0, 0), buttons=(1, 0, 0))
            g.update(1 / 60)
            g.draw()
        ev(g, pygame.MOUSEBUTTONUP, (450 + i * 250, 450))
    assert len(g.dogs) == 3, len(g.dogs)
    for _ in range(90):
        g.update(1 / 60)
    for tool in ("pet", "food", "water", "play", "sleep", "sleep"):
        g.tool = tool
        for dog in g.dogs:
            g.interact(dog)
        for _ in range(240):
            g.update(1 / 60)
            g.draw()
    # släpp i sängen / badkaret / utanför
    dog = g.dogs[0]
    for target in (g.house.bed_rect.center, g.house.tub_rect.center, (900, 650)):
        ev(g, pygame.MOUSEBUTTONDOWN, (int(dog.x), int(dog.y) - 40))
        ev(g, pygame.MOUSEMOTION, (target[0] - 5, target[1]), rel=(0, 0), buttons=(1, 0, 0))
        ev(g, pygame.MOUSEMOTION, target, rel=(0, 0), buttons=(1, 0, 0))
        g.draw()
        ev(g, pygame.MOUSEBUTTONUP, target)
        for _ in range(60):
            g.update(1 / 60)
        g.draw()
    # hundar som pratar: två lediga hundar i samma rum möts och säger Bark/Woof, aldrig samma ord samtidigt
    for dg in g.dogs:
        dg.state, dg.partner, dg.in_tub, dg.on_bed, dg.held, dg.z = "idle", None, False, False, False, 0.0
        dg.room, dg.x, dg.y = "vardagsrum", 600 + 120 * g.dogs.index(dg), 520
        dg.timer = 99
    g.social_t = 0
    said, chats = set(), 0
    for _ in range(60 * 14):
        g.update(1 / 60)
        words = [dg.say for dg in g.dogs if dg.say]
        assert len(words) <= 1 or len(set(words)) == len(words), words
        said.update(words)
        chats += any(dg.state == "chat" for dg in g.dogs)
        g.draw()
    assert said & {"Bark", "Woof"} and chats, (said, chats)
    # klapp ger glad reaktion som vanligt (ingen klapp-ledsenhet finns längre)
    for dg in g.dogs:
        dg.state, dg.partner, dg.timer = "idle", None, 99
        assert not hasattr(dg, "unpetted") and not hasattr(dg, "sad")
        g.tool = "pet"
        g.interact(dg)
        assert dg.state == "happy"
    for _ in range(120):
        g.update(1 / 60)
        g.draw()
    g.social_t = 99

    # smutsig: bara hundar med smutsig bild blir det; ren igen när den släpps i badkaret; sparas
    pel = [x for x in g.dogs if x.t.id == "pelle"][0]
    pel.room, pel.state, pel.timer = "vardagsrum", "idle", 99
    pel.in_tub, pel.dirty, pel.dirty_t = False, False, 0.05
    others = [x for x in g.dogs if x is not pel]
    for k, x in enumerate(others):
        x.x, x.y = 600 + 70 * k, 330 + 100 * (k % 2)
        x.room, x.state = "vardagsrum", "idle"
    pel.x, pel.y = 1000, 520
    for x in others:
        x.dirty_t = 0.05
    for _ in range(20):
        g.update(1 / 60)
        g.draw()
    assert pel.dirty and pel.image() is pel.t.dirty or pel.image() is pel.t.dirty_flip
    assert not any(x.dirty for x in others if x.t.dirty is None)
    assert g.save()
    g4 = Game(screen, dog_dir=d)
    assert [x for x in g4.dogs if x.t.id == "pelle"][0].dirty
    ev(g, pygame.MOUSEBUTTONDOWN, (int(pel.x), int(pel.y) - 40))
    ev(g, pygame.MOUSEMOTION, g.house.tub_water.center, rel=(0, 0), buttons=(1, 0, 0))
    ev(g, pygame.MOUSEBUTTONUP, g.house.tub_water.center)
    assert pel.in_tub and not pel.dirty, "badat: ren"
    for _ in range(120):
        g.update(1 / 60)
        g.draw()
    for x in g.dogs:
        x.dirty, x.dirty_t = False, 9999.0
        x.in_tub = False
        x.room, x.x, x.y, x.state = "vardagsrum", 700, 520, "idle"

    # garderob: hund i sovrummet med klädbild går dit, klär på sig, tar av efter WEAR_SECS; sparas
    pel = [x for x in g.dogs if x.t.id == "pelle"][0]
    for k, x in enumerate(g.dogs):
        x.room, x.state, x.timer, x.dirty, x.dirty_t, x.lonely, x.dressed = "kok", "idle", 99, False, 9999.0, False, False
        x.x, x.y = 600 + 80 * k, 520
    pel.room, pel.x, pel.y = "sovrum", 420, 260
    g.dress_t = 0
    for _ in range(40):
        g.update(1 / 60)
        if pel.state == "to_wardrobe":
            break
    import random as _r
    _r.seed(1)
    for _ in range(40):
        if pel.state == "to_wardrobe":
            break
        g.dress_t = 0
        g.update(1 / 60)
    assert pel.state == "to_wardrobe", pel.state
    for _ in range(60 * 12):
        g.update(1 / 60)
        g.draw()
        if pel.dressed:
            break
    assert pel.dressed and pel.image() is pel.t.clothing or pel.image() is pel.t.clothing_flip
    assert g.save()
    assert [x for x in Game(screen, dog_dir=d).dogs if x.t.id == "pelle"][0].dressed
    pel.wear_t = 0.05
    for _ in range(10):
        g.update(1 / 60)
    assert not pel.dressed, "kläderna ska tas av"
    for x in g.dogs:
        x.dressed, x.dirty_t = False, 9999.0
        x.room, x.x, x.y, x.state = "vardagsrum", 700, 520, "idle"

    # ensam i ett rum -> ensam och ledsen; sällskap -> glad igen; klapp hjälper inte
    lone = g.dogs[0]
    lone.room, lone.x, lone.y, lone.state, lone.timer = "kok", 400, 520, "idle", 99
    lone.alone_t = dogs.ALONE_AFTER - 0.1
    for _ in range(30):
        g.update(1 / 60)
        g.draw()
    assert lone.lonely and not any(x.lonely for x in g.dogs[1:])
    g.tool = "pet"
    g.interact(lone)
    assert lone.lonely, "klapp löser inte ensamheten"
    lone.state, lone.timer = "idle", 99
    other = g.dogs[1]
    other.room, other.x, other.y = "kok", 600, 520        # sällskap
    for _ in range(10):
        g.update(1 / 60)
    assert not lone.lonely and lone.state == "happy" and lone.alone_t == 0.0
    for _ in range(120):
        g.update(1 / 60)
        g.draw()
    for dg in g.dogs:
        dg.room, dg.x, dg.y, dg.state = "vardagsrum", 700, 520, "idle"
        dg.lonely, dg.alone_t = False, 0.0
    g.social_t = 99

    # en dragen hund avbryter samtalet utan krasch
    g.social_t = 0
    for _ in range(200):
        g.update(1 / 60)
    g.dogs[0].held = True
    for _ in range(30):
        g.update(1 / 60)
    g.dogs[0].held = False
    g.dogs[0].state = "idle"
    assert g.dogs[1].partner is None or g.dogs[1].partner is not g.dogs[0] or g.dogs[1].state != "chat"

    # hund tillbaka till listan
    n = len(g.dogs)
    ev(g, pygame.MOUSEBUTTONDOWN, (int(dog.x), int(dog.y) - 40))
    ev(g, pygame.MOUSEMOTION, (80, 300), rel=(0, 0), buttons=(1, 0, 0))
    ev(g, pygame.MOUSEBUTTONUP, (80, 300))
    assert len(g.dogs) == n - 1
    assert g.save() and os.path.exists(save.save_path())
    ids = sorted(x.t.id for x in g.dogs)
    g2 = Game(screen, dog_dir=d)
    assert sorted(x.t.id for x in g2.dogs) == ids, "sparningen borde laddas om"
    for _ in range(60):
        g2.update(1 / 60)
        g2.draw()
    # gammal sparfil med klapp-fält (unpetted) ska laddas utan krasch
    import json
    old = {"version": 1, "dogs": [{"id": "pelle", "room": "kok", "x": 500, "y": 520, "unpetted": 99.0, "stats": {}}]}
    with open(save.save_path(), "w", encoding="utf-8") as f:
        json.dump(old, f)
    g3 = Game(screen, dog_dir=d)
    assert len(g3.dogs) == 1 and not g3.dogs[0].lonely
    g3.update(1 / 60)
    # trasig sparfil får inte krascha
    with open(save.save_path(), "w", encoding="utf-8") as f:
        f.write("{trasig")
    Game(screen, dog_dir=d)
    print("OK – röktesten gick igenom")


if __name__ == "__main__":
    main()
