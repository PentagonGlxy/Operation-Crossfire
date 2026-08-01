"""pickups.py — loot: medkits, armor, ammo, weapon drops, score gems."""
from __future__ import annotations

import math

import pygame

from . import settings as S
from . import theme


class Pickup:
    TYPES = ("medkit", "armor", "ammo_light", "ammo_heavy", "weapon", "gem")

    def __init__(self, ptype, x, y, weapon_key=None):
        self.type = ptype
        self.x, self.y = float(x), float(y)
        self.weapon_key = weapon_key
        self.bob_t = 0.0
        self.life = 999.0 if ptype != "gem" else 9.0
        self.taken = False

    def update(self, dt):
        self.bob_t += dt
        self.life -= dt
        if self.life <= 0:
            self.taken = True

    def try_collect(self, level):
        p = level.player
        dx, dy = p.x - self.x, p.y - self.y
        dist = math.hypot(dx, dy)
        magnet = 96.0
        if dist < magnet:
            pull = (1.0 - dist / magnet) * 620.0 * level.dt
            self.x += dx / max(1.0, dist) * pull
            self.y += dy / max(1.0, dist) * pull
        if dist < 30:
            self.taken = True
            self.collect(level)
            return True
        return False

    def collect(self, level):
        p = level.player
        sfx = level.sfx
        fx = level.particles
        if self.type == "medkit":
            p.medkits = min(S.PLAYER_MEDKIT_MAX, p.medkits + 1)
            level.floaters.add(self.x, self.y - 20, "MEDKIT +1", theme.GREEN, 20)
            sfx.play("pickup")
        elif self.type == "armor":
            gain = min(S.ARMOR_PICKUP_VALUE, S.PLAYER_MAX_ARMOR - p.armor)
            p.armor += gain
            level.floaters.add(self.x, self.y - 20, f"ARMOR +{int(gain)}",
                               theme.CYAN, 20)
            sfx.play("armor")
            fx.burst(self.x, self.y, 8, theme.CYAN, 120, 0.4, 3, "circle")
        elif self.type == "ammo_light":
            level.ammo_pools["light"] += S.AMMO_LIGHT_PICKUP
            level.floaters.add(self.x, self.y - 20, "AMMO +" + str(S.AMMO_LIGHT_PICKUP),
                               theme.AMBER, 20)
            sfx.play("pickup")
        elif self.type == "ammo_heavy":
            level.ammo_pools["heavy"] += S.AMMO_HEAVY_PICKUP
            level.floaters.add(self.x, self.y - 20, "ROCKETS +" + str(S.AMMO_HEAVY_PICKUP),
                               theme.AMBER, 20)
            sfx.play("pickup")
        elif self.type == "weapon":
            added = p.add_weapon(self.weapon_key, sfx)
            name = weapons_name(self.weapon_key)
            if added:
                level.floaters.add(self.x, self.y - 24, name, theme.PURPLE, 24)
            else:
                level.floaters.add(self.x, self.y - 24, name + " -> AMMO",
                                   theme.AMBER, 20)
        elif self.type == "gem":
            level.add_score(S.GEM_SCORE, self.x, self.y, combo=False)
            sfx.play("gem", 0.5)

    def draw(self, surf, offset):
        ox, oy = offset
        x = self.x + ox
        y = self.y + oy + math.sin(self.bob_t * 3.0) * 4
        if self.type == "medkit":
            self._draw_box(surf, x, y, (200, 60, 60), cross=True)
        elif self.type == "armor":
            self._draw_box(surf, x, y, (60, 140, 200), plate=True)
        elif self.type == "ammo_light":
            self._draw_box(surf, x, y, (220, 180, 80), bullets=True)
        elif self.type == "ammo_heavy":
            self._draw_box(surf, x, y, (230, 120, 60), rocket=True)
        elif self.type == "weapon":
            col = theme.PURPLE
            glow = pygame.Surface((44, 44), pygame.SRCALPHA)
            pygame.draw.circle(glow, (*col, 90), (22, 22), 18)
            surf.blit(glow, (x - 22, y - 22))
            self._draw_box(surf, x, y, col, star=True)
            theme.draw_text(surf, weapons_name(self.weapon_key), 12, (x, y - 26),
                            theme.PURPLE, anchor="center", mono=True)
        elif self.type == "gem":
            s = 5 + math.sin(self.bob_t * 4) * 1.5
            pts = [(x, y - s * 2), (x + s, y), (x, y + s * 2), (x - s, y)]
            pygame.draw.polygon(surf, theme.CYAN, pts)
            pygame.draw.polygon(surf, (255, 255, 255), pts, 1)

    def _draw_box(self, surf, x, y, col, **mark):
        r = 12
        box = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
        pygame.draw.rect(box, col, (1, 1, r * 2, r * 2), border_radius=3)
        pygame.draw.rect(box, (255, 255, 255), (1, 1, r * 2, 5), border_radius=3)
        pygame.draw.rect(box, (20, 20, 20), (1, 1, r * 2, r * 2), 1, border_radius=3)
        if mark.get("cross"):
            pygame.draw.rect(box, (255, 255, 255), (r - 2, 6, 4, r * 2 - 12))
            pygame.draw.rect(box, (255, 255, 255), (6, r - 2, r * 2 - 12, 4))
        if mark.get("plate"):
            pygame.draw.rect(box, (200, 230, 255), (7, 6, r * 2 - 14, r * 2 - 12),
                             border_radius=2)
        if mark.get("bullets"):
            for i in range(3):
                pygame.draw.rect(box, (255, 230, 140), (8, 7 + i * 5, 9, 3),
                                 border_radius=1)
        if mark.get("rocket"):
            pygame.draw.rect(box, (255, 255, 255), (6, 8, r + 4, 7), border_radius=2)
            pygame.draw.rect(box, (255, 120, 60), (6, 8, 5, 7))
        if mark.get("star"):
            pygame.draw.polygon(box, (255, 255, 255),
                                [(r + 1, 5), (r + 4, 11), (r + 10, 11),
                                 (r + 6, 15), (r + 8, 21), (r + 1, 17),
                                 (r - 6, 21), (r - 4, 15), (r - 8, 11),
                                 (r - 2, 11)])
        surf.blit(box, box.get_rect(center=(x, y)))


def weapons_name(key):
    from .weapons import WEAPONS
    return WEAPONS[key]["name"]
