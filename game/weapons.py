"""
weapons.py — arsenal, weapon state (ammo/reload/bloom), bullets, explosions.

Six weapons, two ammo pools, full game-feel wiring: recoil kick, spread bloom,
tracers, shell casings, muzzle flash, muzzle-noise events for enemy hearing.
"""
from __future__ import annotations

import math

from . import settings as S

# ---------------------------------------------------------------------------
# Arsenal
# ---------------------------------------------------------------------------
WEAPONS = {
    "pistol": {
        "name": "MK-9 SIDEARM", "slot": "secondary", "dmg": 24, "rpm": 340,
        "pellets": 1, "spread": 0.045, "speed": 780.0, "mag": 12,
        "reserve": 0, "reload": 0.9, "auto": False, "pierce": 0, "aoe": 0.0,
        "kick": 1.4, "bloom": 0.010, "tracer": (255, 224, 150), "size": 3,
        "ammo": "light", "noise": 280.0, "unlock": S.UNLOCK_PISTOL,
        "desc": "Standard sidearm. Reliable. Always yours.",
    },
    "smg": {
        "name": "VIPER-9 SMG", "slot": "primary", "dmg": 10, "rpm": 880,
        "pellets": 1, "spread": 0.075, "speed": 720.0, "mag": 34,
        "reserve": 120, "reload": 1.4, "auto": True, "pierce": 0, "aoe": 0.0,
        "kick": 0.7, "bloom": 0.020, "tracer": (255, 200, 110), "size": 3,
        "ammo": "light", "noise": 320.0, "unlock": S.UNLOCK_SMG,
        "desc": "Close-quarters hose. Spray and pray, properly.",
    },
    "shotgun": {
        "name": "BREACHER-12", "slot": "primary", "dmg": 9, "rpm": 95,
        "pellets": 9, "spread": 0.17, "speed": 640.0, "mag": 6,
        "reserve": 24, "reload": 2.0, "auto": False, "pierce": 0, "aoe": 0.0,
        "kick": 3.4, "bloom": 0.030, "tracer": (255, 180, 90), "size": 4,
        "ammo": "light", "noise": 460.0, "unlock": S.UNLOCK_SHOTGUN,
        "desc": "Room clearer. Every pellet counts up close.",
    },
    "rifle": {
        "name": "TALON-7 AR", "slot": "primary", "dmg": 27, "rpm": 620,
        "pellets": 1, "spread": 0.052, "speed": 860.0, "mag": 28,
        "reserve": 90, "reload": 1.6, "auto": True, "pierce": 1, "aoe": 0.0,
        "kick": 1.1, "bloom": 0.015, "tracer": (255, 240, 190), "size": 3,
        "ammo": "light", "noise": 360.0, "unlock": S.UNLOCK_RIFLE,
        "desc": "The workhorse. Pierces one target.",
    },
    "sniper": {
        "name": "LONGBOW DMR", "slot": "primary", "dmg": 96, "rpm": 60,
        "pellets": 1, "spread": 0.003, "speed": 1500.0, "mag": 5,
        "reserve": 20, "reload": 2.2, "auto": False, "pierce": 4, "aoe": 0.0,
        "kick": 4.5, "bloom": 0.004, "tracer": (150, 240, 255), "size": 5,
        "ammo": "light", "noise": 620.0, "unlock": S.UNLOCK_SNIPER,
        "desc": "One shot, one line of bodies.",
    },
    "launcher": {
        "name": "THUNDER MK.II", "slot": "heavy", "dmg": 46, "rpm": 70,
        "pellets": 1, "spread": 0.008, "speed": 560.0, "mag": 2,
        "reserve": 8, "reload": 2.6, "auto": False, "pierce": 0, "aoe": 130.0,
        "kick": 6.0, "bloom": 0.010, "tracer": (255, 150, 90), "size": 6,
        "ammo": "heavy", "noise": 720.0, "unlock": S.UNLOCK_LAUNCHER,
        "desc": "Heavy ordnance. Deletes zip codes.",
    },
}

SLOT_ORDER = ["primary", "secondary", "heavy"]


class WeaponState:
    """Per-slot runtime state: mag, reserve, reload timer, spread bloom."""

    def __init__(self, key: str):
        self.key = key
        data = WEAPONS[key]
        self.mag = data["mag"]
        self.reserve = data["reserve"]
        self.reload_t = 0.0
        self.reload_time = data["reload"]
        self.fire_timer = 0.0
        self.bloom = 0.0
        self.switch_t = 0.0

    @property
    def data(self):
        return WEAPONS[self.key]

    def update(self, dt):
        if self.fire_timer > 0:
            self.fire_timer -= dt
        if self.reload_t > 0:
            self.reload_t -= dt
            if self.reload_t <= 0:
                self._finish_reload()
        if self.switch_t > 0:
            self.switch_t -= dt
        self.bloom = max(0.0, self.bloom - dt * 0.35)

    def can_fire(self):
        return (self.fire_timer <= 0 and self.reload_t <= 0 and
                self.switch_t <= 0 and self.mag > 0)

    def start_reload(self, sfx=None, ammo_pools=None):
        if self.reload_t > 0 or self.mag >= self.data["mag"]:
            return False
        data = self.data
        if data["reserve"] == 0:
            # infinite ammo (pistol): reload just refills the magazine
            self.reload_t = data["reload"]
            if sfx:
                sfx.play("reload_start")
            return True
        pool = ammo_pools.get(data["ammo"], 0) if ammo_pools else self.reserve
        if pool <= 0 and self.reserve <= 0:
            return False
        self.reload_t = data["reload"]
        if sfx:
            sfx.play("reload_start")
        return True

    def _finish_reload(self):
        data = self.data
        if data["reserve"] == 0:
            self.mag = data["mag"]   # infinite pool
            return
        need = data["mag"] - self.mag
        take = min(need, self.reserve)
        self.reserve -= take
        self.mag += take

    def ammo_total(self, ammo_pools):
        data = self.data
        if data["reserve"] == 0:
            return float("inf")
        return self.reserve + ammo_pools.get(data["ammo"], 0)


class Bullet:
    __slots__ = ("x", "y", "vx", "vy", "dmg", "pierce", "owner", "life",
                 "radius", "color", "size", "aoe", "from_enemy", "dead")

    def __init__(self, x, y, angle, speed, dmg, pierce, owner, color,
                 size=3, aoe=0.0, from_enemy=False):
        self.x, self.y = x, y
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.dmg = dmg
        self.pierce = pierce
        self.owner = owner
        self.life = S.BULLET_LIFETIME
        self.radius = size
        self.color = color
        self.size = size
        self.aoe = aoe
        self.from_enemy = from_enemy
        self.dead = False

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        if self.life <= 0:
            self.dead = True


class Explosion:
    __slots__ = ("x", "y", "radius", "dmg", "from_enemy", "life", "max_life")

    def __init__(self, x, y, radius, dmg, from_enemy=False):
        self.x, self.y = x, y
        self.radius = radius
        self.dmg = dmg
        self.from_enemy = from_enemy
        self.life = 0.5
        self.max_life = 0.5


def spawn_bullets(level, x, y, angle, weapon_key, owner="player", from_enemy=False):
    """Fire one trigger pull for the given weapon, spawning bullets + juice."""
    data = WEAPONS[weapon_key]
    sfx = level.sfx
    n = data["pellets"]
    level.shots += n
    sfx.play_variant(weapon_key if not from_enemy else "enemy_shot")
    for i in range(n):
        a = angle + data["spread"] * (level.rng.uniform(-1, 1) if n == 1
                                      else (i / max(1, n - 1) - 0.5) * 2 * data["spread"])
        speed = data["speed"] * level.rng.uniform(0.96, 1.04)
        bullet = Bullet(x, y, a, speed, data["dmg"], data["pierce"], owner,
                        data["tracer"], size=data["size"], aoe=data["aoe"],
                        from_enemy=from_enemy)
        level.bullets.append(bullet)
    # juice
    if not from_enemy:
        level.particles.muzzle_flash(x, y, angle, size=14 + data["kick"] * 3)
        if weapon_key in ("pistol", "smg", "rifle"):
            level.particles.shell(x, y, angle)
        if data["aoe"] > 0:
            level.particles.smoke(x, y, 4)
        level.camera.add_kick(data["kick"] * 0.8, angle)
    # noise event for enemy hearing
    level.noise_events.append((x, y, data["noise"] * (0.5 if from_enemy else 1.0),
                               level.time))
    return bullet
