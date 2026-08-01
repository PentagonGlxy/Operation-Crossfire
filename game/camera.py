"""camera.py — smooth follow camera with aim lookahead and impact shake."""
from __future__ import annotations

import math
import random

import pygame

from . import settings as S


class Camera:
    def __init__(self):
        self.x = 0.0
        self.y = 0.0
        self.shake = 0.0
        self.shake_angle = 0.0
        self.kick = 0.0          # recoil kick magnitude
        self.kick_dir = 0.0
        self.trauma = 0.0

    def reset(self, x, y):
        self.x, self.y = x, y
        self.shake = 0.0
        self.kick = 0.0
        self.trauma = 0.0

    def add_shake(self, amount):
        if S.SCREEN_SHAKE_ENABLED:
            self.trauma = min(1.0, self.trauma + amount)

    def add_kick(self, amount, direction):
        self.kick = min(30.0, self.kick + amount)
        self.kick_dir = direction

    def update(self, dt, target_pos, aim_pos=None, bounds=None):
        # follow with lerp
        self.x += (target_pos[0] - self.x) * min(1.0, S.CAMERA_LERP * 60 * dt)
        self.y += (target_pos[1] - self.y) * min(1.0, S.CAMERA_LERP * 60 * dt)
        if aim_pos is not None:
            la = S.CAMERA_LOOKAHEAD
            self.x += (aim_pos[0] - self.x) * la * min(1.0, dt * 4.0) * 0.4
            self.y += (aim_pos[1] - self.y) * la * min(1.0, dt * 4.0) * 0.4
        if bounds:
            half_w = S.SCREEN_WIDTH / 2.0
            half_h = S.SCREEN_HEIGHT / 2.0
            self.x = max(half_w, min(bounds[0] - half_w, self.x))
            self.y = max(half_h, min(bounds[1] - half_h, self.y))
        # decay trauma
        self.trauma = max(0.0, self.trauma - S.CAMERA_SHAKE_DECAY * dt)
        self.shake = self.trauma ** 2 * S.CAMERA_SHAKE_MAX
        self.shake_angle = random.uniform(-1.0, 1.0) * self.shake * 0.12
        # recoil kick decays
        self.kick = max(0.0, self.kick - 140.0 * dt)

    @property
    def offset(self):
        """Screen-space offset to apply when drawing the world."""
        ox = -self.x + S.HALF_WIDTH
        oy = -self.y + S.HALF_HEIGHT
        if self.shake > 0.5:
            ox += random.uniform(-self.shake, self.shake)
            oy += random.uniform(-self.shake, self.shake)
        if self.kick > 0.5:
            kx = math.cos(self.kick_dir) * self.kick
            ky = math.sin(self.kick_dir) * self.kick
            ox -= kx
            oy -= ky
        return ox, oy

    def screen_rect(self):
        ox, oy = self.offset
        return pygame.Rect(-ox, -oy, S.SCREEN_WIDTH, S.SCREEN_HEIGHT)
