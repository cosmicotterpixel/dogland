"""Syntetiserad musik och ljud (inga ljudfiler behövs). Tyst om ingen ljudenhet finns."""
import array
import math
import random
import os
import threading

import pygame

RATE = 22050
SOUND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "sounds")
# riktiga ljudfiler för långvariga ljud; saknas filen används ett syntetiskt ljud (reserv)
LOOP_FILES = {"eat": "crunch.wav", "drink": "drinking.wav"}
# ljud när hundarna pratar med varandra: varje ord har sin egen röst (syntetiskt skall om filen saknas)
TALK_FILES = {"Bark": "woff1.wav", "Woof": "woff2.wav"}


def _env(i, n, attack=0.01, release=0.4):
    t = i / RATE
    d = n / RATE
    a = min(1.0, t / attack) if attack else 1.0
    r = min(1.0, max(0.0, (d - t) / (d * release))) if release else 1.0
    return a * r


def tone(dur, freq, amp=0.4, wave="sine", attack=0.005, release=0.6, vib=0.0, harm=0.0):
    n = int(dur * RATE)
    out, ph = [], 0.0
    for i in range(n):
        f = freq(i / n) if callable(freq) else freq
        if vib:
            f *= 1 + vib * math.sin(i / RATE * 40)
        ph += f / RATE
        if wave == "sine":
            v = math.sin(6.2832 * ph)
        elif wave == "tri":
            v = 4 * abs(ph % 1 - 0.5) - 1
        else:
            v = 1 if (ph % 1) < 0.5 else -1
        if harm:
            v += harm * math.sin(6.2832 * ph * 2)
        out.append(v * amp * _env(i, n, attack, release))
    return out


def noise(dur, amp=0.3, lp=0.3, attack=0.003, release=0.7):
    n = int(dur * RATE)
    out, y = [], 0.0
    for i in range(n):
        y += lp * (random.uniform(-1, 1) - y)
        out.append(y * amp * _env(i, n, attack, release))
    return out


def mix(*parts, offsets=None):
    offsets = offsets or [0.0] * len(parts)
    n = max(int(o * RATE) + len(p) for p, o in zip(parts, offsets))
    out = [0.0] * n
    for p, o in zip(parts, offsets):
        s = int(o * RATE)
        for i, v in enumerate(p):
            out[s + i] += v
    return out


def seq(parts, gap=0.0):
    offs, t = [], 0.0
    for p in parts:
        offs.append(t)
        t += len(p) / RATE + gap
    return mix(*parts, offsets=offs)


def note(n):
    return 261.63 * 2 ** (n / 12)


class Audio:
    def __init__(self, enabled=True):
        self.ok = False
        self.muted = False
        self.sounds = {}
        self.music = None
        self.music_ready = threading.Event()
        self._music_chan = None
        if not enabled:
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(RATE, -16, 2, 512)
            self.ok = True
        except pygame.error:
            return
        try:
            self._build_sounds()
            threading.Thread(target=self._build_music, daemon=True).start()
        except Exception as e:  # ljudet får aldrig krascha spelet
            print("Ljud avstängt:", e)
            self.ok = False

    # ------------------------------------------------------------------ skapa ljud
    def _make_sound(self, mono):
        """Mono-sampel -> Sound med så många kanaler som mixern fick (på t.ex. 5.1-ljud i
        Windows är det fler än två)."""
        channels = pygame.mixer.get_init()[2]
        buf = array.array("h", bytes(2 * channels * len(mono)))
        for c in range(channels):
            buf[c::channels] = mono
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _sound(self, name, samples, vol=0.8):
        buf = array.array("h")
        for v in samples:
            s = int(max(-1.0, min(1.0, v)) * 32767)
            buf.append(s)
        snd = self._make_sound(buf)
        snd.set_volume(vol)
        self.sounds[name] = snd

    def _build_sounds(self):
        for k, base in enumerate((520, 420, 610)):
            def bark(base=base):
                return tone(0.16, lambda t: base * (1.25 - 0.55 * t), 0.5, "tri", 0.004, 0.7, harm=0.5)
            self._sound("bark%d" % k, seq([bark(), bark()], 0.07), 0.7)
        self._sound("pet", seq([tone(0.12, lambda t: 700 + 500 * t, 0.35), tone(0.16, lambda t: 900 + 400 * t, 0.3)], 0.02), 0.7)
        self.file_sounds = {}
        for kind, fname in LOOP_FILES.items():
            try:
                snd = pygame.mixer.Sound(os.path.join(SOUND_DIR, fname))
                snd.set_volume(0.9)
                self.file_sounds[kind] = snd
            except (pygame.error, FileNotFoundError, OSError):
                pass
        self.talk_sounds = {}
        for word, fname in TALK_FILES.items():
            try:
                snd = pygame.mixer.Sound(os.path.join(SOUND_DIR, fname))
                snd.set_volume(0.9)
                self.talk_sounds[word] = snd
            except (pygame.error, FileNotFoundError, OSError):
                pass
        for k in range(3):      # syntetiskt dricksljud: några bubbliga klunkar
            parts, offs, t0 = [], [], 0.0
            for _ in range(random.randint(3, 4)):
                f0 = random.uniform(250, 420)
                parts.append(tone(0.09, lambda x, f0=f0: f0 + 500 * x, 0.3, "sine", 0.005, 0.6))
                offs.append(t0)
                t0 += random.uniform(0.09, 0.14)
            self._sound("drink%d" % k, mix(*parts, offsets=offs), 0.7)
        for k in range(3):      # krasande torrfoder: flera snabba, spröda knastringar
            parts, offs, t0 = [], [], 0.0
            for _ in range(random.randint(3, 5)):
                parts.append(noise(random.uniform(0.012, 0.03), random.uniform(0.6, 1.0), random.uniform(0.6, 0.95), 0.0005, 0.9))
                offs.append(t0)
                t0 += random.uniform(0.015, 0.04)
            parts.append(tone(0.05, lambda t: 220 - 80 * t, 0.25, "sine", 0.002, 0.9))   # dovt tugg under
            offs.append(0.0)
            self._sound("crunch%d" % k, mix(*parts, offsets=offs), 0.9)
        self._sound("slurp", tone(0.08, lambda t: 300 + 700 * t, 0.3), 0.6)
        self._sound("bounce", tone(0.1, lambda t: 320 - 150 * t, 0.5), 0.6)
        self._sound("pop", tone(0.07, lambda t: 400 + 500 * t, 0.4), 0.6)
        self._sound("thud", mix(tone(0.12, lambda t: 140 - 70 * t, 0.7), noise(0.05, 0.2, 0.15)), 0.8)
        self._sound("snore", tone(0.9, 110, 0.12, "sine", 0.3, 0.7, vib=0.05), 0.5)
        self._sound("whine", seq([tone(0.25, lambda t: 620 - 150 * t, 0.3, "sine", 0.03, 0.6, vib=0.03), tone(0.35, lambda t: 470 - 160 * t, 0.28, "sine", 0.02, 0.8, vib=0.03)], 0.03), 0.6)
        self._sound("click", tone(0.04, 900, 0.3), 0.5)
        self._sound("splash", noise(0.35, 0.4, 0.6, 0.01, 0.9), 0.6)
        self._sound("happy", seq([tone(0.11, note(n), 0.3, "tri") for n in (0, 4, 7, 12)]), 0.7)

    def _build_music(self):
        try:
            beat = 0.6
            chords = [(0, (4, 7)), (-3, (0, 4)), (-7, (-3, 0)), (-5, (-1, 2))] * 2   # C Am F G
            lead_notes = [12, 16, 19, 16, 14, 19, 16, 14, 12, 16, 21, 19, 14, 17, 19, 16]
            lead_notes += [12, 14, 16, 19, 21, 19, 16, 14, 12, 16, 19, 16, 14, 11, 14, 7]
            parts, offs = [], []
            for bar, (root, tri) in enumerate(chords):
                t0 = bar * 4 * beat
                parts.append(tone(beat * 2.0, note(root - 12), 0.14, "tri", 0.02, 0.5)); offs.append(t0)
                parts.append(tone(beat * 2.0, note(root - 12), 0.14, "tri", 0.02, 0.5)); offs.append(t0 + 2 * beat)
                for i in range(4):
                    for iv in tri:
                        parts.append(tone(beat * 0.5, note(iv), 0.05, "sine", 0.01, 0.7)); offs.append(t0 + i * beat + 0.02)
            for k, n in enumerate(lead_notes):
                parts.append(tone(beat * 0.9, note(n), 0.09, "sine", 0.01, 0.6, vib=0.004)); offs.append(k * beat * 2 / 2)
            samples = mix(*parts, offsets=offs)
            buf = array.array("h")
            for v in samples:
                s = int(max(-1, min(1, v)) * 32767)
                buf.append(s)
            self.music = self._make_sound(buf)
            self.music.set_volume(0.0 if self.muted else 0.35)
            self.music.play(loops=-1)
        except Exception as e:
            print("Musik avstängd:", e)
        self.music_ready.set()

    # ------------------------------------------------------------------ styrning
    def play(self, name, variant=None):
        if not self.ok or self.muted:
            return
        if variant is not None:
            name = "%s%d" % (name, variant)
        snd = self.sounds.get(name)
        if snd:
            snd.play()

    def play_loop(self, kind):
        """Anropas ofta medan en hund äter ("eat") eller dricker ("drink"): spelar ljudfilen och
        startar om den när den tagit slut, utan att stapla. Syntetiskt ljud om filen saknas."""
        if not self.ok or self.muted:
            return
        snd = self.file_sounds.get(kind)
        if snd is not None:
            if snd.get_num_channels() == 0:
                snd.play()
        elif not any(s.get_num_channels() for k, s in self.sounds.items() if k.startswith(kind) or k.startswith("crunch" if kind == "eat" else kind)):
            self.play("crunch" if kind == "eat" else "drink", random.randrange(3))

    def play_talk(self, word, variant=0):
        """En hund säger sitt ord ("Bark"/"Woof") i ett samtal."""
        if not self.ok or self.muted:
            return
        snd = self.talk_sounds.get(word)
        if snd is not None:
            snd.play()
        else:
            self.play("bark", variant)

    def stop_loop(self, kind):
        snd = self.file_sounds.get(kind)
        if self.ok and snd is not None:
            snd.fadeout(250)

    def toggle_mute(self):
        self.muted = not self.muted
        self.set_muted(self.muted)

    def set_muted(self, m):
        self.muted = m
        if self.music:
            self.music.set_volume(0.0 if m else 0.35)
