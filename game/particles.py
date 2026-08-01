"""
particles.py — pooled particle system, floating combat text, and decals.

Particles are simple rects/sprites with velocity, drag and lifetime; the pool
is capped. Decals (blood, scorch) are blitted onto a dynamic surface aligned
to the world so they persist cheaply.
"""
from __future__ import annotations

import math
import random

import pygame

from . import settings as S


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "size", "color",
                 "drag", "gravity", "fade", "shape", "rot", "vrot", "glow")

    def __init__(self):
        self.x = self.y = 0.0
        self.vx = self.vy = 0.0
        self.life = 0.0
        self.max_life = 1.0
        self.size = 2
        self.color = (255, 255, 255)
        self.drag = 0.0
        self.gravity = 0.0
        self.fade = True
        self.shape = "rect"
        self.rot = 0.0
        self.vrot = 0.0
        self.glow = False


class ParticleSystem:
    def __init__(self):
        self.pool: list[Particle] = []
        self.active: list[Particle] = []
        for _ in range(S.MAX_PARTICLES):
            self.pool.append(Particle())

    def spawn(self, x, y, vx, vy, life, size, color, *, drag=3.0,
              gravity=0.0, shape="rect", rot=0.0, vrot=0.0, glow=False,
              fade=True):
        if not self.pool:
            return None
        p = self.pool.pop()
        p.x, p.y = x, y
        p.vx, p.vy = vx, vy
        p.life = life
        p.max_life = life
        p.size = size
        p.color = color[:3]
        p.drag = drag
        p.gravity = gravity
        p.shape = shape
        p.rot = rot
        p.vrot = vrot
        p.glow = glow
        p.fade = fade
        self.active.append(p)
        return p

    # -- canned effects -----------------------------------------------------
    def burst(self, x, y, count, color, speed, life=0.5, size=3, shape="rect",
              spread=6.283, angle=None, drag=3.0, gravity=0.0, glow=False):
        for _ in range(count):
            a = random.uniform(0, spread) if angle is None else \
                angle + random.uniform(-0.35, 0.35)
            sp = speed * random.uniform(0.25, 1.0)
            self.spawn(x, y, math.cos(a) * sp, math.sin(a) * sp,
                       life * random.uniform(0.6, 1.3), size * random.uniform(0.6, 1.4),
                       color, drag=drag, shape=shape, gravity=gravity, glow=glow)

    def blood(self, x, y, angle, amount=12):
        for _ in range(amount):
            a = angle + random.uniform(-1.2, 1.2)
            sp = random.uniform(40, 260)
            col = random.choice([(150, 24, 28), (178, 30, 34), (120, 20, 24)])
            self.spawn(x, y, math.cos(a) * sp, math.sin(a) * sp,
                       random.uniform(0.25, 0.6), random.uniform(1.5, 3.5),
                       col, drag=5.0, shape="circle")

    def sparks(self, x, y, angle, count=8, color=(255, 230, 120)):
        for _ in range(count):
            a = angle + random.uniform(-0.5, 0.5)
            sp = random.uniform(120, 520)
            self.spawn(x, y, math.cos(a) * sp, math.sin(a) * sp,
                       random.uniform(0.1, 0.35), random.uniform(1, 2.5),
                       color, drag=6.0, glow=True, shape="circle")

    def smoke(self, x, y, count=6, color=(90, 95, 100)):
        for _ in range(count):
            a = random.uniform(0, 6.283)
            sp = random.uniform(10, 60)
            self.spawn(x, y, math.cos(a) * sp, math.sin(a) * sp - 20,
                       random.uniform(0.5, 1.1), random.uniform(6, 14),
                       color, drag=1.5, shape="circle", fade=True)

    def shell(self, x, y, angle):
        a = angle + math.pi / 2 + random.uniform(-0.5, 0.5)
        sp = random.uniform(90, 200)
        self.spawn(x, y, math.cos(a) * sp, math.sin(a) * sp - 40,
                   random.uniform(0.4, 0.8), 3, (216, 178, 92),
                   drag=2.5, gravity=420.0, shape="shell", vrot=random.uniform(-12, 12))

    def muzzle_flash(self, x, y, angle, size=16):
        for _ in range(5):
            a = angle + random.uniform(-0.6, 0.6)
            sp = random.uniform(30, 160)
            self.spawn(x, y, math.cos(a) * sp, math.sin(a) * sp,
                       random.uniform(0.04, 0.12), random.uniform(2, 6),
                       random.choice([(255, 220, 130), (255, 170, 70), (255, 250, 200)]),
                       drag=8.0, glow=True, shape="circle")

    def explosion(self, x, y, radius=90):
        self.burst(x, y, 26, (255, 180, 80), 420, 0.35, 5, "circle", glow=True)
        self.burst(x, y, 14, (255, 240, 200), 300, 0.22, 4, "circle", glow=True)
        self.burst(x, y, 18, (255, 90, 40), 200, 0.5, 4, "circle", glow=True)
        self.smoke(x, y, 12)
        for _ in range(8):
            a = random.uniform(0, 6.283)
            sp = random.uniform(100, 380)
            self.spawn(x, y, math.cos(a) * sp, math.sin(a) * sp,
                       0.3, random.uniform(2, 4), (60, 60, 60), drag=4.0,
                       shape="circle")

    def update(self, dt):
        alive = []
        for p in self.active:
            p.life -= dt
            if p.life <= 0:
                self.pool.append(p)
                continue
            p.x += p.vx * dt
            p.y += p.vy * dt
            f = 1.0 / (1.0 + p.drag * dt)
            p.vx *= f
            p.vy *= f
            p.vy += p.gravity * dt
            p.rot += p.vrot * dt
            alive.append(p)
        self.active = alive

    def draw(self, surf, offset=(0, 0), world=True):
        ox, oy = offset
        for p in self.active:
            t = p.life / p.max_life
            x = p.x + ox
            y = p.y + oy
            if world and (x < -40 or x > S.SCREEN_WIDTH + 40 or
                          y < -40 or y > S.SCREEN_HEIGHT + 40):
                continue
            size = max(1, int(p.size * (0.4 + 0.6 * t)))
            alpha = int(255 * min(1.0, t * 2.2)) if p.fade else 255
            if p.shape == "circle":
                if p.glow:
                    glow = pygame.Surface((size * 4, size * 4), pygame.SRCALPHA)
                    pygame.draw.circle(glow, (*p.color, alpha // 2),
                                       (size * 2, size * 2), size * 2)
                    surf.blit(glow, (x - size * 2, y - size * 2))
                pygame.draw.circle(surf, p.color, (int(x), int(y)), size)
            elif p.shape == "shell":
                r = pygame.Rect(0, 0, size * 2, size)
                r.center = (int(x), int(y))
                s = pygame.Surface(r.size, pygame.SRCALPHA)
                pygame.draw.rect(s, p.color, s.get_rect())
                s = pygame.transform.rotate(s, p.rot)
                surf.blit(s, s.get_rect(center=(x, y)))
            else:
                r = pygame.Rect(0, 0, size, size)
                r.center = (int(x), int(y))
                pygame.draw.rect(surf, p.color, r)


class Floaters:
    """Rising damage numbers / score popups."""

    def __init__(self):
        self.items = []

    def add(self, x, y, text, color, size=22, world=True):
        self.items.append({"x": x, "y": y, "text": text, "color": color,
                           "size": size, "life": S.DAMAGE_NUMBER_LIFETIME,
                           "max": S.DAMAGE_NUMBER_LIFETIME, "world": world})

    def update(self, dt):
        for it in self.items:
            it["life"] -= dt
            it["y"] -= 46 * dt
        self.items = [i for i in self.items if i["life"] > 0]

    def draw(self, surf, offset=(0, 0)):
        from . import theme
        for it in self.items:
            t = it["life"] / it["max"]
            alpha = int(255 * min(1.0, t * 3))
            x = it["x"] + offset[0]
            y = it["y"] + offset[1]
            img = theme.text(it["text"], it["size"], it["color"], bold=True)
            img.set_alpha(alpha)
            r = img.get_rect(center=(int(x), int(y)))
            sh = theme.text(it["text"], it["size"], (0, 0, 0), bold=True)
            sh.set_alpha(alpha // 2)
            surf.blit(sh, (r.x + 2, r.y + 2))
            surf.blit(img, r)


class Decals:
    """World-space decals (blood, scorch) drawn on a persistent surface."""

    def __init__(self, world_w, world_h):
        self.surface = pygame.Surface((world_w, world_h), pygame.SRCALPHA)
        self.count = 0

    def blood(self, x, y, angle=None):
        if self.count >= S.BLOOD_DECALS_MAX:
            return
        self.count += 1
        if angle is None:
            angle = random.uniform(0, 6.283)
        for _ in range(random.randint(4, 8)):
            a = angle + random.uniform(-1.4, 1.4)
            d = random.uniform(4, 26)
            r = random.randint(2, 5)
            col = random.choice([(120, 16, 20, 170), (150, 24, 28, 175),
                                 (100, 14, 18, 160)])
            pygame.draw.circle(self.surface, col,
                               (int(x + math.cos(a) * d), int(y + math.sin(a) * d)), r)

    def scorch(self, x, y, radius=40):
        if self.count >= S.BLOOD_DECALS_MAX:
            return
        self.count += 1
        for _ in range(random.randint(6, 12)):
            a = random.uniform(0, 6.283)
            d = random.uniform(0, radius)
            r = random.randint(4, 12)
            col = (30 + random.randint(0, 25), 28 + random.randint(0, 20),
                   24 + random.randint(0, 15), 140)
            pygame.draw.circle(self.surface, col,
                               (int(x + math.cos(a) * d), int(y + math.sin(a) * d)), r)

    def draw(self, surf, offset=(0, 0)):
        surf.blit(self.surface, offset)
