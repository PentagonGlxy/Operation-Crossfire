"""save.py — persistent player profile: best score, best wave, preferences."""
from __future__ import annotations

import json
import os

from . import settings as S


class Save:
    def __init__(self):
        self.best_score = 0
        self.best_wave = 0
        self.master_volume = S.MASTER_VOLUME
        self.sfx_volume = S.SFX_VOLUME
        self.music_volume = S.MUSIC_VOLUME
        self.screen_shake = True
        self.particles_quality = True
        self.lighting = True
        self.show_fps = S.SHOW_FPS
        self.fullscreen = S.FULLSCREEN
        self.load()

    def path(self):
        return os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), S.SAVE_PATH)

    def load(self):
        try:
            with open(self.path()) as f:
                data = json.load(f)
            for k, v in data.items():
                if hasattr(self, k):
                    setattr(self, k, v)
        except (OSError, json.JSONDecodeError):
            pass

    def save(self):
        os.makedirs(os.path.dirname(self.path()), exist_ok=True)
        try:
            with open(self.path(), "w") as f:
                json.dump(self.__dict__, f, indent=2)
        except OSError:
            pass

    def update_best(self, score, wave):
        if score > self.best_score:
            self.best_score = score
        if wave > self.best_wave:
            self.best_wave = wave

    def unlocked_weapons(self):
        from . import weapons
        return [k for k, d in weapons.WEAPONS.items()
                if self.best_score >= d["unlock"]]
