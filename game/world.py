"""
world.py — tile grid, collision, line-of-sight, chunk baking, minimap.

The map is baked into per-chunk surfaces once at load (floor + walls + props),
so runtime rendering is just visible-chunk blits plus dynamic layers
(decals, entities, lighting).
"""
from __future__ import annotations

import math
import random

import pygame

from . import settings as S
from .particles import Decals

SOLID = {S.TILE_WALL, S.TILE_COVER, S.TILE_BLOCK}
HAZARD = {S.TILE_LAVA}
SLOW = {S.TILE_WATER}


class World:
    def __init__(self, mapdef):
        self.mapdef = mapdef
        self.cols = mapdef["cols"]
        self.rows = mapdef["rows"]
        self.tiles = mapdef["tiles"]
        self.deco = mapdef["deco"]
        self.w = self.cols * S.TILE_SIZE
        self.h = self.rows * S.TILE_SIZE
        self.spawn = tuple(mapdef["spawn"])
        self.enemy_spawns = [tuple(p) for p in mapdef["enemy_spawns"]]
        self.decals = Decals(self.w, self.h)
        self.chunks: dict = {}
        self._bake_chunks()
        self.minimap = self._bake_minimap()
        self.minimap_small = pygame.transform.smoothscale(
            self.minimap, (220, int(220 * self.rows / self.cols)))
        self.minimap_small.set_alpha(200)

    # ------------------------------------------------------------------ tiles
    def tile_at(self, x, y):
        tx = int(x) // S.TILE_SIZE
        ty = int(y) // S.TILE_SIZE
        if 0 <= tx < self.cols and 0 <= ty < self.rows:
            return self.tiles[ty][tx]
        return S.TILE_WALL

    def solid_at(self, tx, ty):
        if tx < 0 or ty < 0 or tx >= self.cols or ty >= self.rows:
            return True
        return self.tiles[ty][tx] in SOLID

    def walkable(self, tx, ty):
        if tx < 0 or ty < 0 or tx >= self.cols or ty >= self.rows:
            return False
        return self.tiles[ty][tx] not in SOLID

    def hazard_at(self, tx, ty):
        if 0 <= tx < self.cols and 0 <= ty < self.rows:
            return self.tiles[ty][tx] in HAZARD
        return False

    def slow_at(self, x, y):
        return self.tile_at(x, y) in SLOW

    def tile_center(self, tx, ty):
        return (tx * S.TILE_SIZE + S.TILE_SIZE // 2,
                ty * S.TILE_SIZE + S.TILE_SIZE // 2)

    def collide_circle(self, x, y, radius):
        """Push a circle out of solid tiles. Mutates (x, y) -> new position."""
        tl = (int((x - radius) // S.TILE_SIZE), int((y - radius) // S.TILE_SIZE))
        br = (int((x + radius) // S.TILE_SIZE), int((y + radius) // S.TILE_SIZE))
        for ty in range(tl[1], br[1] + 1):
            for tx in range(tl[0], br[0] + 1):
                if not self.solid_at(tx, ty):
                    continue
                cx = tx * S.TILE_SIZE + S.TILE_SIZE / 2
                cy = ty * S.TILE_SIZE + S.TILE_SIZE / 2
                dx = x - cx
                dy = y - cy
                d = math.hypot(dx, dy)
                if d < 1e-6:
                    x = cx + radius + 1
                    continue
                if d < radius + S.TILE_SIZE / 2:
                    push = (radius + S.TILE_SIZE / 2 - d)
                    x += dx / d * push
                    y += dy / d * push
        return x, y

    def los(self, x0, y0, x1, y1, block_cover=True):
        """True if a straight line between points is unobstructed."""
        dx = x1 - x0
        dy = y1 - y0
        dist = math.hypot(dx, dy)
        if dist < 1:
            return True
        steps = max(2, int(dist / (S.TILE_SIZE * 0.35)))
        for i in range(1, steps):
            t = i / steps
            tx = int((x0 + dx * t) // S.TILE_SIZE)
            ty = int((y0 + dy * t) // S.TILE_SIZE)
            if self.solid_at(tx, ty):
                return False
        return True

    def los_to_tile(self, x, y, tx, ty):
        return self.los(x, y, tx * S.TILE_SIZE + S.TILE_SIZE / 2,
                        ty * S.TILE_SIZE + S.TILE_SIZE / 2)

    # --------------------------------------------------------------- baking
    def _bake_chunks(self):
        cw = S.CHUNK_SIZE * S.TILE_SIZE
        chx = math.ceil(self.cols / S.CHUNK_SIZE)
        chy = math.ceil(self.rows / S.CHUNK_SIZE)
        for cy in range(chy):
            for cx in range(chx):
                surf = pygame.Surface((cw, cw))
                self._bake_chunk(surf, cx, cy)
                self.chunks[(cx, cy)] = surf

    def _bake_chunk(self, surf, cx, cy):
        m = self.mapdef
        rng = random.Random(cx * 73856093 ^ cy * 19349663)
        floor = m["floor"]
        floor_alt = m["floor_alt"]
        for ty in range(S.CHUNK_SIZE):
            for tx in range(S.CHUNK_SIZE):
                wx = cx * S.CHUNK_SIZE + tx
                wy = cy * S.CHUNK_SIZE + ty
                if wx >= self.cols or wy >= self.rows:
                    continue
                t = self.tiles[wy][wx]
                px = tx * S.TILE_SIZE
                py = ty * S.TILE_SIZE
                if t == S.TILE_EMPTY or t == S.TILE_COVER:
                    col = floor if (wx + wy) % 2 == 0 else floor_alt
                    surf.fill(col, (px, py, S.TILE_SIZE, S.TILE_SIZE))
                    self._draw_floor_deco(surf, rng, wx, wy, px, py)
                elif t == S.TILE_WATER:
                    surf.fill((34, 52, 66), (px, py, S.TILE_SIZE, S.TILE_SIZE))
                    for i in range(3):
                        xo = rng.randint(4, 40)
                        yo = rng.randint(4, 40)
                        pygame.draw.line(surf, (48, 74, 92), (px + xo, py + yo),
                                         (px + xo + rng.randint(6, 20), py + yo))
                elif t == S.TILE_LAVA:
                    col = rng.choice([(196, 58, 18), (214, 76, 22), (176, 44, 14)])
                    surf.fill((40, 22, 20), (px, py, S.TILE_SIZE, S.TILE_SIZE))
                    pygame.draw.rect(surf, col, (px + 3, py + 3, S.TILE_SIZE - 6,
                                                 S.TILE_SIZE - 6),
                                     border_radius=10)
                    pygame.draw.circle(surf, (255, 170, 60),
                                       (px + rng.randint(10, 36), py + rng.randint(10, 36)),
                                       rng.randint(3, 7))
                elif t == S.TILE_BLOCK:
                    surf.fill(floor, (px, py, S.TILE_SIZE, S.TILE_SIZE))
                    self._draw_floor_deco(surf, rng, wx, wy, px, py, faint=True)
                    self._draw_prop(surf, rng, wx, wy, px, py)
                else:  # wall
                    self._draw_wall(surf, rng, wx, wy, px, py)

    def _draw_floor_deco(self, surf, rng, wx, wy, px, py, faint=False):
        d = self.deco[wy][wx]
        if d == 0:
            return
        if d in (1, 2):  # panel seams / cracks
            if d == 1:
                pygame.draw.line(surf, (0, 0, 0), (px + 24, py + 4), (px + 24, py + 44))
            else:
                pygame.draw.line(surf, (0, 0, 0), (px + 4, py + 24), (px + 44, py + 24))
        elif d == 3:  # hazard stripe
            pygame.draw.polygon(surf, (150, 150, 60),
                                [(px, py + 44), (px + 14, py + 44), (px + 30, py + 4),
                                 (px + 44, py + 4), (px + 44, py + 14), (px + 30, py + 44)])
        elif d == 4:  # vent
            pygame.draw.rect(surf, (40, 48, 54), (px + 8, py + 16, 32, 16))
            for i in range(3):
                pygame.draw.line(surf, (90, 100, 108),
                                 (px + 12 + i * 10, py + 17), (px + 12 + i * 10, py + 31))
        elif d == 5:  # wall panel
            pygame.draw.rect(surf, (70, 80, 88), (px + 6, py + 6, 36, 36), 1)
            pygame.draw.rect(surf, (70, 80, 88), (px + 12, py + 12, 24, 24), 1)
        elif d == 6:  # rivets
            for i in range(2):
                for j in range(2):
                    pygame.draw.circle(surf, (120, 130, 138),
                                       (px + 10 + i * 28, py + 10 + j * 28), 2)
        elif d == 7:  # warning stripe
            for i in range(6):
                xo = px + i * 8
                col = (160, 150, 50) if i % 2 == 0 else (40, 40, 40)
                pygame.draw.rect(surf, col, (xo, py, 8, 8))
        elif d == 10:  # dock stain
            pygame.draw.circle(surf, (50, 56, 60), (px + 24, py + 24), 14)
        elif d == 11:  # rope coil
            pygame.draw.circle(surf, (120, 110, 90), (px + 24, py + 24), 12, 2)
            pygame.draw.circle(surf, (120, 110, 90), (px + 24, py + 24), 4, 1)
        elif d == 12:  # water foam
            pygame.draw.circle(surf, (90, 130, 150), (px + rng.randint(8, 36),
                                                      py + rng.randint(8, 36)), 3)
        elif d == 13:  # water ripple
            pygame.draw.circle(surf, (60, 90, 110), (px + 24, py + 24), 10, 1)
        elif d == 18:  # carpet
            pygame.draw.rect(surf, (110, 60, 50), (px + 4, py + 4, 40, 40))
            pygame.draw.rect(surf, (90, 44, 38), (px + 8, py + 8, 32, 32), 1)
        elif d == 19:  # wood plank
            pygame.draw.line(surf, (60, 36, 30), (px + 2, py + 24), (px + 46, py + 24))
        elif d == 21:  # manhole
            pygame.draw.circle(surf, (36, 40, 46), (px + 24, py + 24), 12, 2)
            pygame.draw.line(surf, (36, 40, 46), (px + 12, py + 24), (px + 36, py + 24))
        elif d == 22:  # street cracks
            pygame.draw.line(surf, (30, 33, 38), (px + 6, py + 8), (px + 38, py + 40))
        elif d == 24:  # ash
            pygame.draw.circle(surf, (90, 84, 78), (px + rng.randint(6, 40),
                                                    py + rng.randint(6, 40)), 2)
        elif d == 25:  # fissure glow
            pygame.draw.line(surf, (255, 120, 40), (px + 10, py + 12),
                             (px + 36, py + 34), 2)
        elif d == 26:  # rock strata
            for i in range(3):
                pygame.draw.line(surf, (60, 50, 46),
                                 (px + 4, py + 10 + i * 12), (px + 44, py + 6 + i * 12))
        elif d == 27:  # lava vein
            pygame.draw.line(surf, (220, 80, 30), (px + 6, py + 6), (px + 40, py + 40), 3)

    def _draw_wall(self, surf, rng, wx, wy, px, py):
        m = self.mapdef
        wall = m["wall"]
        edge = m["wall_edge"]
        # base
        pygame.draw.rect(surf, wall, (px, py, S.TILE_SIZE, S.TILE_SIZE))
        # top face (isometric-ish)
        pygame.draw.polygon(surf, tuple(min(255, c + 26) for c in wall),
                            [(px, py), (px + S.TILE_SIZE, py),
                             (px + S.TILE_SIZE - 6, py + 6), (px + 6, py + 6)])
        # edge highlight where open space is below/right
        if wy + 1 < self.rows and self.tiles[wy + 1][wx] not in SOLID:
            pygame.draw.rect(surf, edge, (px, py + S.TILE_SIZE - 4, S.TILE_SIZE, 4))
        if wx + 1 < self.cols and self.tiles[wy][wx + 1] not in SOLID:
            pygame.draw.rect(surf, edge, (px + S.TILE_SIZE - 4, py, 4, S.TILE_SIZE))
        d = self.deco[wy][wx]
        if d == 5:
            pygame.draw.rect(surf, (60, 68, 76), (px + 8, py + 8, 32, 32), 2)
            pygame.draw.rect(surf, (60, 68, 76), (px + 14, py + 14, 20, 20), 1)
        elif d == 6:
            for i in range(2):
                for j in range(2):
                    pygame.draw.circle(surf, (130, 140, 148),
                                       (px + 10 + i * 28, py + 10 + j * 28), 2)
        elif d == 7:
            for i in range(6):
                xo = px + i * 8
                col = (170, 160, 55) if i % 2 == 0 else (50, 50, 50)
                pygame.draw.rect(surf, col, (xo, py, 8, 6))

    def _draw_prop(self, surf, rng, wx, wy, px, py):
        d = self.deco[wy][wx]
        if d == 8:  # container
            col = rng.choice([(120, 62, 40), (52, 82, 110), (96, 100, 60),
                              (110, 60, 60)])
            pygame.draw.rect(surf, col, (px + 2, py + 2, S.TILE_SIZE - 4,
                                         S.TILE_SIZE - 4), border_radius=2)
            pygame.draw.rect(surf, tuple(min(255, c + 30) for c in col),
                             (px + 2, py + 2, S.TILE_SIZE - 4, 8))
            for i in range(4):
                pygame.draw.line(surf, (20, 20, 20), (px + 8, py + 16 + i * 8),
                                 (px + 40, py + 16 + i * 8))
        elif d == 9:  # crane base
            pygame.draw.rect(surf, (110, 70, 30), (px + 2, py + 2, S.TILE_SIZE - 4,
                                                   S.TILE_SIZE - 4))
            pygame.draw.rect(surf, (140, 95, 45), (px + 8, py + 8, S.TILE_SIZE - 16,
                                                   S.TILE_SIZE - 16), 3)
        elif d == 14:  # sofa
            pygame.draw.rect(surf, (90, 40, 60), (px + 4, py + 4, S.TILE_SIZE - 8,
                                                  S.TILE_SIZE - 8), border_radius=6)
            pygame.draw.rect(surf, (110, 55, 75), (px + 4, py + 4, S.TILE_SIZE - 8, 12),
                             border_radius=6)
        elif d == 15:  # table
            pygame.draw.rect(surf, (70, 50, 34), (px + 6, py + 6, S.TILE_SIZE - 12,
                                                  S.TILE_SIZE - 12), border_radius=3)
            pygame.draw.circle(surf, (90, 66, 44), (px + 24, py + 24), 12)
        elif d == 16:  # bookshelf
            pygame.draw.rect(surf, (58, 40, 28), (px + 4, py + 4, S.TILE_SIZE - 8,
                                                  S.TILE_SIZE - 8))
            for i in range(3):
                col = rng.choice([(120, 40, 40), (40, 70, 110), (70, 110, 60),
                                  (110, 100, 40)])
                pygame.draw.rect(surf, col, (px + 6, py + 6 + i * 13, S.TILE_SIZE - 12, 8))
        elif d == 17:  # plant
            pygame.draw.circle(surf, (46, 60, 40), (px + 24, py + 24), 14)
            pygame.draw.circle(surf, (60, 84, 52), (px + 24, py + 24), 10)
            pygame.draw.circle(surf, (30, 40, 28), (px + 18, py + 36), 6)
        elif d == 20:  # car
            col = rng.choice([(150, 60, 50), (60, 70, 120), (70, 110, 80),
                              (120, 110, 60)])
            pygame.draw.rect(surf, col, (px + 2, py + 10, S.TILE_SIZE * 2 - 4,
                                         S.TILE_SIZE - 20), border_radius=8)
            pygame.draw.rect(surf, (160, 190, 210), (px + 14, py + 14, 20, 14),
                             border_radius=3)
            pygame.draw.rect(surf, (160, 190, 210), (px + 38, py + 14, 20, 14),
                             border_radius=3)
            pygame.draw.circle(surf, (20, 20, 20), (px + 16, py + S.TILE_SIZE - 6), 7)
            pygame.draw.circle(surf, (20, 20, 20), (px + S.TILE_SIZE + 4, py + S.TILE_SIZE - 6), 7)
        elif d == 23:  # obsidian shard
            pts = [(px + 8, py + 40), (px + 20, py + 8), (px + 34, py + 12),
                   (px + 42, py + 40)]
            pygame.draw.polygon(surf, (56, 52, 62), pts)
            pygame.draw.polygon(surf, (96, 92, 104), pts, 2)

    def _bake_minimap(self):
        scale = 3
        surf = pygame.Surface((self.cols * scale, self.rows * scale))
        surf.fill((10, 14, 19))
        for ty in range(self.rows):
            for tx in range(self.cols):
                t = self.tiles[ty][tx]
                if t in SOLID:
                    surf.fill((70, 86, 100), (tx * scale, ty * scale, scale, scale))
                elif t == S.TILE_LAVA:
                    surf.fill((180, 60, 24), (tx * scale, ty * scale, scale, scale))
                elif t == S.TILE_WATER:
                    surf.fill((30, 60, 80), (tx * scale, ty * scale, scale, scale))
        sx, sy = self.spawn
        pygame.draw.circle(surf, (53, 224, 255), (int(sx * scale / S.TILE_SIZE),
                                                  int(sy * scale / S.TILE_SIZE)), 4)
        return surf

    # -------------------------------------------------------------- drawing
    def draw(self, screen, camera):
        ox, oy = camera.offset
        view = pygame.Rect(-ox, -oy, S.SCREEN_WIDTH, S.SCREEN_HEIGHT)
        c0x = max(0, view.left // (S.CHUNK_SIZE * S.TILE_SIZE))
        c0y = max(0, view.top // (S.CHUNK_SIZE * S.TILE_SIZE))
        c1x = min(self.cols // S.CHUNK_SIZE,
                  (view.right + S.CHUNK_SIZE * S.TILE_SIZE - 1) //
                  (S.CHUNK_SIZE * S.TILE_SIZE))
        c1y = min(self.rows // S.CHUNK_SIZE,
                  (view.bottom + S.CHUNK_SIZE * S.TILE_SIZE - 1) //
                  (S.CHUNK_SIZE * S.TILE_SIZE))
        cw = S.CHUNK_SIZE * S.TILE_SIZE
        for cy in range(c0y, c1y + 1):
            for cx in range(c0x, c1x + 1):
                surf = self.chunks.get((cx, cy))
                if surf is None:
                    continue
                screen.blit(surf, (cx * cw + ox, cy * cw + oy))
        self.decals.draw(screen, (ox, oy))

    def draw_minimap(self, screen, x, y, alpha=210):
        mm = self.minimap_small
        mm.set_alpha(alpha)
        screen.blit(mm, (x, y))
        pygame.draw.rect(screen, (46, 64, 82), (x - 2, y - 2, mm.get_width() + 4,
                                                mm.get_height() + 4), 1)
