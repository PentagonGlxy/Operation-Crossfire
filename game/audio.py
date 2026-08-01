"""
audio.py — fully procedural audio for OPERATION CROSSFIRE v2.0.

Every sound in the game is synthesized at startup: gunshots, impacts,
explosions, UI blips, plus a four-layer generative music loop whose intensity
scales with the wave. No audio asset files required.
"""
from __future__ import annotations

import array
import math
import random

import pygame

# ---------------------------------------------------------------------------
# Low-level synthesis
# ---------------------------------------------------------------------------
SR = 44100

_SIN = [math.sin(2.0 * math.pi * i / 2048.0) for i in range(2048)]


def _tone(freq, dur, vol=0.5, shape="square", attack=0.002, release=0.05,
          decay=0.0, sustain=1.0, slide=0.0, duty=0.5):
    """Synthesize one note -> stereo 16-bit bytes."""
    n = int(SR * dur)
    out = array.array("h")
    step = freq / SR
    ph = 0.0
    a = max(attack, 0.0005)
    d = max(decay, 0.0)
    r = max(release, 0.0005)
    rel_start = max(0.0, dur - r)
    for i in range(n):
        t = i / SR
        f = freq * (1.0 + slide * (t / dur))
        step = f / SR
        ph = (ph + step) % 1.0
        if shape == "sine":
            v = _SIN[int(ph * 2048) & 2047]
        elif shape == "triangle":
            v = 1.0 - 4.0 * abs(ph - 0.5) if ph < 1.0 else -1.0
        elif shape == "saw":
            v = 2.0 * ph - 1.0
        elif shape == "noise":
            v = random.uniform(-1, 1)
        else:  # square
            v = 1.0 if ph < duty else -1.0
        if t < a:
            env = t / a
        elif t < a + d:
            env = 1.0 - (1.0 - sustain) * ((t - a) / max(d, 0.0001))
        elif t >= rel_start:
            env = sustain * max(0.0, 1.0 - (t - rel_start) / r)
        else:
            env = sustain
        s = max(-1.0, min(1.0, v * env * vol))
        out.append(int(s * 32767))
    return _stereo(out)


def _noise(dur, vol=0.5, attack=0.001, release=0.05, lowpass=0.0,
           decay=0.0, sustain=1.0):
    """Filtered-noise burst (explosions, impacts, footsteps)."""
    n = int(SR * dur)
    out = array.array("h")
    r = max(release, 0.0005)
    rel_start = max(0.0, dur - r)
    lp = 0.0
    for i in range(n):
        t = i / SR
        w = random.uniform(-1, 1)
        if lowpass > 0:
            lp += (w - lp) * lowpass
            w = lp
        if t < attack:
            env = t / max(attack, 0.0005)
        elif t < attack + decay:
            env = 1.0 - (1.0 - sustain) * ((t - attack) / max(decay, 0.0001))
        elif t >= rel_start:
            env = sustain * max(0.0, 1.0 - (t - rel_start) / r)
        else:
            env = sustain
        out.append(int(max(-1.0, min(1.0, w * env * vol)) * 32767))
    return _stereo(out)


def _stereo(mono: array.array) -> bytes:
    st = array.array("h")
    st.frombytes(mono.tobytes())
    # duplicate channel
    st2 = array.array("h")
    st2.frombytes(mono.tobytes())
    out = array.array("h")
    out.frombytes(mono.tobytes())
    out2 = array.array("h")
    out2.frombytes(mono.tobytes())
    inter = array.array("h")
    for i in range(len(out)):
        inter.append(out[i])
        inter.append(out2[i])
    return inter.tobytes()


def _note_freq(midi: float) -> float:
    return 440.0 * 2.0 ** ((midi - 69) / 12.0)


# ---------------------------------------------------------------------------
# SFX bank
# ---------------------------------------------------------------------------
class SfxBank:
    """Pre-built sound effects, played through the mixer."""

    def __init__(self):
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self._build()

    def _add(self, name, data):
        self.sounds[name] = pygame.mixer.Sound(buffer=data)

    def _build(self):
        # --- weapons -------------------------------------------------------
        self._add("pistol", _tone(680, 0.09, 0.5, "square", 0.001, 0.05,
                                  decay=0.02, sustain=0.35, slide=-0.3))
        self._add("smg", _tone(520, 0.055, 0.42, "square", 0.001, 0.03,
                               decay=0.01, sustain=0.3, slide=-0.25))
        self._add("shotgun", _noise(0.28, 0.65, 0.001, 0.16, lowpass=0.25) +
                  _tone(140, 0.22, 0.6, "square", 0.001, 0.12, slide=-0.5))
        self._add("rifle", _tone(430, 0.07, 0.45, "square", 0.001, 0.04,
                                 decay=0.015, sustain=0.3, slide=-0.28))
        self._add("sniper", _noise(0.4, 0.7, 0.001, 0.3, lowpass=0.18) +
                   _tone(220, 0.3, 0.55, "square", 0.001, 0.2, slide=-0.4))
        self._add("launcher", _noise(0.35, 0.6, 0.002, 0.25, lowpass=0.2) +
                   _tone(110, 0.35, 0.5, "saw", 0.002, 0.25, slide=-0.3))
        self._add("dry", _tone(900, 0.03, 0.2, "square", 0.001, 0.02))
        self._add("reload_start", _tone(300, 0.04, 0.3, "square", 0.001, 0.03))
        self._add("reload_end", _tone(420, 0.05, 0.35, "square", 0.001, 0.03))
        self._add("reload_mag", _noise(0.05, 0.25, 0.001, 0.04, lowpass=0.6))
        self._add("switch", _tone(500, 0.045, 0.3, "square", 0.001, 0.03, slide=0.3))
        self._add("enemy_shot", _tone(360, 0.06, 0.3, "square", 0.001, 0.04,
                                      decay=0.01, sustain=0.3, slide=-0.2))
        # --- impacts -------------------------------------------------------
        self._add("hit", _noise(0.06, 0.4, 0.001, 0.05, lowpass=0.5))
        self._add("hit_heavy", _noise(0.1, 0.5, 0.001, 0.08, lowpass=0.4))
        self._add("kill", _noise(0.12, 0.45, 0.001, 0.1, lowpass=0.45))
        self._add("explosion", _noise(0.7, 0.8, 0.002, 0.55, lowpass=0.12) +
                   _tone(70, 0.6, 0.7, "saw", 0.002, 0.5, slide=-0.5))
        self._add("barrel", _noise(0.5, 0.7, 0.002, 0.4, lowpass=0.15) +
                   _tone(90, 0.45, 0.6, "saw", 0.002, 0.35, slide=-0.45))
        # --- player --------------------------------------------------------
        self._add("hurt", _tone(180, 0.16, 0.5, "saw", 0.002, 0.12, slide=-0.4))
        self._add("hurt_crit", _tone(140, 0.25, 0.6, "saw", 0.002, 0.2, slide=-0.5) +
                   _noise(0.2, 0.3, 0.001, 0.15, lowpass=0.3))
        self._add("dodge", _noise(0.12, 0.3, 0.002, 0.1, lowpass=0.7))
        self._add("step", _noise(0.04, 0.14, 0.001, 0.03, lowpass=0.55))
        self._add("medkit", _tone(520, 0.12, 0.4, "sine", 0.01, 0.1, slide=0.3) +
                   _tone(780, 0.16, 0.35, "sine", 0.01, 0.14, slide=0.2))
        self._add("pickup", _tone(660, 0.07, 0.4, "square", 0.001, 0.06) +
                   _tone(880, 0.09, 0.4, "square", 0.001, 0.08))
        self._add("gem", _tone(980, 0.05, 0.3, "sine", 0.001, 0.04) +
                   _tone(1318, 0.08, 0.3, "sine", 0.001, 0.07))
        self._add("armor", _tone(300, 0.1, 0.35, "square", 0.001, 0.08, slide=0.5) +
                   _noise(0.06, 0.2, 0.001, 0.05, lowpass=0.5))
        self._add("weapon", _tone(440, 0.1, 0.4, "square", 0.001, 0.08, slide=0.6) +
                   _tone(660, 0.14, 0.4, "square", 0.002, 0.12, slide=0.4))
        # --- waves / UI ----------------------------------------------------
        self._add("wave_banner", _tone(392, 0.14, 0.4, "square", 0.005, 0.12) +
                   _tone(523, 0.18, 0.4, "square", 0.005, 0.16) +
                   _tone(784, 0.22, 0.35, "square", 0.005, 0.2))
        self._add("boss_roar", _tone(98, 0.8, 0.7, "saw", 0.02, 0.6, slide=-0.35) +
                   _noise(0.6, 0.5, 0.01, 0.5, lowpass=0.2))
        self._add("wave_clear", _tone(523, 0.1, 0.35, "square", 0.002, 0.08) +
                   _tone(659, 0.12, 0.35, "square", 0.002, 0.1) +
                   _tone(784, 0.16, 0.35, "square", 0.002, 0.14))
        self._add("combo_up", _tone(880, 0.05, 0.3, "sine", 0.001, 0.04) +
                   _tone(1174, 0.07, 0.3, "sine", 0.001, 0.06))
        self._add("ui_hover", _tone(1200, 0.025, 0.16, "sine", 0.001, 0.02))
        self._add("ui_confirm", _tone(700, 0.06, 0.35, "square", 0.001, 0.05) +
                   _tone(1050, 0.08, 0.3, "square", 0.001, 0.07))
        self._add("ui_back", _tone(500, 0.06, 0.3, "square", 0.001, 0.05, slide=-0.3))
        self._add("ui_error", _tone(220, 0.12, 0.35, "saw", 0.002, 0.1))
        self._add("game_over", _tone(392, 0.3, 0.4, "saw", 0.01, 0.25, slide=-0.2) +
                   _tone(311, 0.45, 0.4, "saw", 0.01, 0.4, slide=-0.25) +
                   _tone(233, 0.8, 0.4, "saw", 0.01, 0.75, slide=-0.3))
        self._add("victory", _tone(523, 0.14, 0.35, "square", 0.005, 0.12) +
                   _tone(659, 0.14, 0.35, "square", 0.005, 0.12) +
                   _tone(784, 0.2, 0.4, "square", 0.005, 0.18) +
                   _tone(1046, 0.35, 0.4, "square", 0.005, 0.32))
        self._add("tick", _tone(1000, 0.02, 0.12, "square", 0.001, 0.015))

    def play(self, name, vol=1.0, pitch_shift=1.0):
        snd = self.sounds.get(name)
        if not snd:
            return
        snd.set_volume(max(0.0, min(1.0, vol)))
        ch = snd.play()
        if ch and pitch_shift != 1.0:
            pass  # no pitch shifting without resampling; volume control only
        return ch

    def play_variant(self, name, vol=1.0, jitter=0.15):
        """Play with randomized volume for organic repetition."""
        self.play(name, vol * random.uniform(1.0 - jitter, 1.0))


# ---------------------------------------------------------------------------
# Music engine — generative, intensity-scaled
# ---------------------------------------------------------------------------
class MusicEngine:
    """Four pre-rendered loop layers whose volume follows mission intensity:
    drums -> bass -> arpeggio -> lead. Root key varies per map."""

    def __init__(self, sfx: SfxBank, root_midi=45):  # A2
        pygame.mixer.set_num_channels(16)
        self.layer_sounds = self._render_layers(root_midi)
        self.volumes = [0.0, 0.0, 0.0, 0.0]
        self.intensity = 0.0
        self.target_intensity = 0.0
        self.channels = [pygame.mixer.Channel(8 + i) for i in range(4)]

    def _render_layers(self, root):
        bpm = 118
        beat = 60.0 / bpm
        bar = beat * 4
        bars = 8
        total = bar * bars
        r = root
        minor = [r, r + 3, r + 5, r + 7, r + 10, r + 12]
        prog = [minor[0], minor[3], minor[4], minor[5]]  # i VI VII viii-ish

        # Drums: kick on beats, snare on 2&4, hats on 8ths
        drums = array.array("h")
        kick = _tone(120, 0.12, 0.9, "sine", 0.001, 0.1, slide=-0.7)
        snare = _noise(0.12, 0.5, 0.002, 0.1, lowpass=0.5)
        hat = _noise(0.03, 0.18, 0.001, 0.025, lowpass=0.9)
        n = int(SR * total)

        def mix_into(target, src_bytes, at_sec, vol):
            src = array.array("h")
            src.frombytes(src_bytes)
            at = int(at_sec * SR)
            for i in range(len(src) // 2):
                j = at + i * 2
                if j + 1 < len(target):
                    target[j] = max(-32767, min(32767,
                        target[j] + int(src[i * 2] * vol)))
                    target[j + 1] = max(-32767, min(32767,
                        target[j + 1] + int(src[i * 2 + 1] * vol)))

        drums = array.array("h", [0] * (n * 2))
        for b in range(bars):
            for q in range(4):
                t = (b * 4 + q) * beat
                if q % 2 == 0:
                    mix_into(drums, kick, t, 0.9)
                if q == 1 or q == 3:
                    mix_into(drums, snare, t, 0.5)
                mix_into(drums, hat, t, 0.22)
                mix_into(drums, hat, t + beat / 2, 0.16)

        # Bass: root notes, eighth-note pulse
        bass = array.array("h", [0] * (n * 2))
        for b in range(bars):
            note = prog[b % len(prog)]
            for e in range(8):
                t = (b * 4 + e * 0.5) * beat
                f = _note_freq(note - 12)
                mix_into(bass, _tone(f, 0.24, 0.5, "square", 0.004, 0.18,
                                     sustain=0.6), t, 0.55)

        # Arp: 16th-note pentatonic sparkle
        arp = array.array("h", [0] * (n * 2))
        seq = [0, 2, 4, 2, 0, 2, 4, 7, 0, 2, 4, 2, 0, 2, 4, 7]
        for b in range(bars):
            base = prog[b % len(prog)] + 12
            for s16 in range(16):
                if s16 % 2:
                    continue
                t = (b * 4 + s16 * 0.25) * beat
                note = base + seq[s16 % len(seq)]
                f = _note_freq(note)
                mix_into(arp, _tone(f, 0.14, 0.28, "triangle", 0.004, 0.1,
                                    sustain=0.5), t, 0.4)

        # Lead: sparse motif, only for max intensity
        lead = array.array("h", [0] * (n * 2))
        motif = [(0, 0.0), (3, 2.0), (5, 2.5), (7, 3.0), (5, 3.5), (3, 4.5),
                 (2, 5.0), (0, 5.5)]
        for b in range(bars):
            base = prog[b % len(prog)] + 24
            for iv, tq in motif:
                t = (b * 4 + tq) * beat
                f = _note_freq(base + iv)
                mix_into(lead, _tone(f, 0.5, 0.16, "saw", 0.01, 0.4,
                                     sustain=0.7, slide=0.02), t, 0.5)

        return [pygame.mixer.Sound(buffer=drums.tobytes()),
                pygame.mixer.Sound(buffer=bass.tobytes()),
                pygame.mixer.Sound(buffer=arp.tobytes()),
                pygame.mixer.Sound(buffer=lead.tobytes())]

    def set_intensity(self, value, immediate=False):
        self.target_intensity = max(0.0, min(1.0, value))
        if immediate:
            self.intensity = self.target_intensity

    def update(self, dt):
        # smooth volume towards target
        self.intensity += (self.target_intensity - self.intensity) * \
            min(1.0, dt * 3.0)
        thresholds = (0.0, 0.22, 0.5, 0.75)
        for i, snd in enumerate(self.layer_sounds):
            want = 0.0 if self.intensity < thresholds[i] else \
                min(1.0, (self.intensity - thresholds[i]) * 4.0)
            self.volumes[i] += (want - self.volumes[i]) * min(1.0, dt * 5.0)
            ch = self.channels[i]
            if ch.get_busy():
                ch.set_volume(self.volumes[i])
            elif self.volumes[i] > 0.01:
                ch.play(snd, loops=-1)
                ch.set_volume(self.volumes[i])

    def stop(self, fade_ms=300):
        for ch in self.channels:
            ch.fadeout(fade_ms)
