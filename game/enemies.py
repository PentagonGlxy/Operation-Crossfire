"""
enemies.py — hostile AI for OPERATION CROSSFIRE v2.0.

Six archetypes + elite variants + two bosses, driven by a finite-state
machine (patrol -> investigate -> chase -> attack -> search) over a shared
sensor suite: vision cone with line-of-sight, hearing (noise events), and
grid A* pathfinding with waypoint string-pulling.
"""
from __future__ import annotations

import math
import random

import pygame

from . import settings as S
from . import theme
from . import weapons

# ---------------------------------------------------------------------------
# Bestiary
# ---------------------------------------------------------------------------
ENEMY_TYPES = {
    "grunt": {
        "name": "GRUNT", "hp": 42, "speed": 118.0, "dmg": 12, "radius": 15,
        "melee": True, "color": (198, 62, 62), "score": 100, "cost": 1,
        "vision": 520.0, "attack_range": 44.0, "windup": 0.42, "cooldown": 1.1,
    },
    "runner": {
        "name": "RUNNER", "hp": 22, "speed": 232.0, "dmg": 8, "radius": 12,
        "melee": True, "color": (232, 128, 44), "score": 120, "cost": 1,
        "vision": 480.0, "attack_range": 40.0, "windup": 0.26, "cooldown": 0.9,
    },
    "shooter": {
        "name": "GUNNER", "hp": 52, "speed": 104.0, "dmg": 9, "radius": 15,
        "melee": False, "color": (86, 122, 214), "score": 180, "cost": 2,
        "vision": 560.0, "range": 380.0, "burst": 3, "burst_gap": 0.14,
        "cooldown": 2.2, "bullet_speed": 420.0, "spread": 0.09,
    },
    "brute": {
        "name": "BRUTE", "hp": 190, "speed": 72.0, "dmg": 26, "radius": 22,
        "melee": True, "color": (124, 64, 168), "score": 350, "cost": 3,
        "vision": 500.0, "attack_range": 56.0, "windup": 0.7, "cooldown": 1.7,
        "knock_resist": 0.65,
    },
    "sniper": {
        "name": "WITCH", "hp": 58, "speed": 86.0, "dmg": 30, "radius": 14,
        "melee": False, "color": (214, 82, 196), "score": 300, "cost": 2,
        "vision": 720.0, "range": 640.0, "burst": 1, "burst_gap": 0.0,
        "cooldown": 3.2, "bullet_speed": 900.0, "spread": 0.01, "telegraph": 0.9,
    },
    "drone": {
        "name": "DRONE", "hp": 30, "speed": 168.0, "dmg": 7, "radius": 11,
        "melee": False, "color": (92, 214, 118), "score": 150, "cost": 1,
        "vision": 500.0, "range": 300.0, "burst": 2, "burst_gap": 0.1,
        "cooldown": 1.6, "bullet_speed": 340.0, "spread": 0.14, "flies": True,
    },
}

BOSSES = {
    "brutex": {
        "name": "BRUTE-X", "hp": 1300, "speed": 82.0, "dmg": 30, "radius": 30,
        "melee": True, "color": (170, 80, 210), "score": 2000, "cost": 99,
        "vision": 560.0, "attack_range": 64.0, "windup": 0.55, "cooldown": 1.4,
        "knock_resist": 0.85, "boss": True, "slam": True, "charge": False,
    },
    "titan": {
        "name": "TITAN", "hp": 4200, "speed": 88.0, "dmg": 42, "radius": 38,
        "melee": True, "color": (232, 90, 60), "score": 10000, "cost": 99,
        "vision": 600.0, "attack_range": 80.0, "windup": 0.8, "cooldown": 1.6,
        "knock_resist": 0.9, "boss": True, "slam": True, "charge": True,
        "spawns": ("grunt", "grunt", "runner"),
    },
}


class Enemy:
    def __init__(self, etype, x, y, level, elite=False):
        data = ENEMY_TYPES[etype]
        self.type = etype
        self.data = data
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0
        self.rng = random.Random()
        self.elite = elite
        self.boss = False
        self.hp = data["hp"] * (S.ELITE_HP_MULT if elite else 1.0)
        self.max_hp = self.hp
        self.speed = data["speed"] * (S.ELITE_SPEED_MULT if elite else 1.0)
        self.dmg = data["dmg"] * (S.ELITE_DMG_MULT if elite else 1.0)
        self.radius = data["radius"]
        self.color = data["color"]
        self.score = data["score"] * (S.ELITE_SCORE_MULT if elite else 1.0)
        self.state = "patrol"
        self.state_t = 0.0
        self.attack_t = 0.0
        self.burst_left = 0
        self.burst_t = 0.0
        self.telegraph_t = 0.0
        self.path = []
        self.path_t = 0.0
        self.face = self.rng.uniform(0, 6.283)
        self.patrol_target = None
        self.last_seen = None
        self.search_t = 0.0
        self.flash = 0.0
        self.dead = False
        self.hit_angle = 0.0
        self.knock_vx = self.knock_vy = 0.0
        self.slow = 0.0
        self.charge_t = 0.0
        self.charge_dir = 0.0
        self.charging = False
        self.slam_t = 0.0
        self.spawn_t = 0.6          # brief spawn-in delay
        self.spawn_scale = 0.0
        self.add_hp = 0.0
        self.alert_ring = 0.0
        self.last_hunt = -20.0      # when it last decided to hunt the player

    # ------------------------------------------------------------------ AI
    def update(self, dt, level):
        if self.spawn_t > 0:
            self.spawn_t -= dt
            self.spawn_scale = min(1.0, self.spawn_scale + dt * 4.0)
            return
        self.flash = max(0.0, self.flash - dt)
        self.state_t += dt
        if self.attack_t > 0:
            self.attack_t -= dt
        if self.telegraph_t > 0:
            self.telegraph_t -= dt
        self.slow = max(0.0, self.slow - dt)

        player = level.player
        px, py = player.x, player.y
        dx, dy = px - self.x, py - self.y
        dist = math.hypot(dx, dy) or 1.0
        self.face = math.atan2(dy, dx)

        # hunt instinct: during an active wave, idle hostiles periodically
        # head toward the operator's general area
        if self.state == "patrol" and level.waves.state == "active" and \
                level.time - self.last_hunt > 9.0:
            self.last_hunt = level.time
            self.state = "investigate"
            self.state_t = 0.0
            self.last_seen = (px + self.rng.uniform(-140, 140),
                              py + self.rng.uniform(-140, 140))
            self.path = []

        seen = self._sees(level, px, py, dist)
        if seen:
            self.last_seen = (px, py)
            if self.state not in ("chase", "attack"):
                self.state = "chase"
                self.state_t = 0.0
                self._repath(level)
        else:
            # hearing
            heard = False
            for hx, hy, radius, t in level.noise_events:
                if level.time - t < 1.0:
                    if math.hypot(hx - self.x, hy - self.y) < radius:
                        heard = True
                        self.last_seen = (hx, hy)
                        break
            if heard and self.state not in ("chase",):
                self.state = "investigate"
                self.state_t = 0.0
                self.path = []
            if self.state == "chase":
                self.state = "search"
                self.state_t = 0.0

        # state machine
        if self.state == "patrol":
            self._patrol(dt, level)
        elif self.state == "investigate":
            self._investigate(dt, level)
        elif self.state == "chase":
            self._chase(dt, level, dist)
        elif self.state == "attack":
            self._attack(dt, level)
        elif self.state == "search":
            self._search(dt, level)
        elif self.state == "return":
            self._return(dt, level)

        # movement integration
        speed = self.speed * (0.55 if self.slow > 0 else 1.0)
        if self.charging:
            speed = self.speed * 3.2
            self.vx = math.cos(self.charge_dir) * speed
            self.vy = math.sin(self.charge_dir) * speed
        self.x += (self.vx + self.knock_vx) * dt
        self.y += (self.vy + self.knock_vy) * dt
        self.knock_vx *= max(0.0, 1.0 - 8.0 * dt)
        self.knock_vy *= max(0.0, 1.0 - 8.0 * dt)
        self.x, self.y = level.world.collide_circle(self.x, self.y, self.radius)

        # lava hazard
        if level.world.hazard_at(int(self.x // S.TILE_SIZE), int(self.y // S.TILE_SIZE)):
            level.damage_enemy(self, 14 * dt, 0.0, source="hazard", silent=True)

        # charge / slam timers
        if self.charging:
            self.charge_t -= dt
            if self.charge_t <= 0:
                self.charging = False
                self.vx = self.vy = 0.0
                self.attack_t = max(self.attack_t, 0.6)
        if self.slam_t > 0:
            self.slam_t -= dt
            if self.slam_t <= 0:
                self._do_slam(level)

    def _sees(self, level, px, py, dist):
        if dist > self.data.get("vision", S.ENEMY_VISION_RANGE):
            return False
        a = math.atan2(py - self.y, px - self.x)
        diff = abs((a - self.face + math.pi) % (2 * math.pi) - math.pi)
        fov = S.ENEMY_VISION_FOV / 2 * (math.pi / 180)
        if diff > fov:
            return False
        return level.world.los(self.x, self.y, px, py)

    def _patrol(self, dt, level):
        if self.patrol_target is None or math.hypot(
                self.patrol_target[0] - self.x, self.patrol_target[1] - self.y) < 30:
            self._pick_patrol(level)
        self._steer(level, self.patrol_target[0], self.patrol_target[1])

    def _pick_patrol(self, level):
        w = level.world
        # during waves, patrols drift toward the operator's area
        if level.waves.state == "active" and self.rng.random() < 0.55:
            tx = int((level.player.x + self.rng.uniform(-320, 320)) // S.TILE_SIZE)
            ty = int((level.player.y + self.rng.uniform(-320, 320)) // S.TILE_SIZE)
            if w.walkable(tx, ty) and not w.hazard_at(tx, ty):
                self.patrol_target = w.tile_center(tx, ty)
                return
        for _ in range(12):
            tx = self.rng.randint(2, w.cols - 3)
            ty = self.rng.randint(2, w.rows - 3)
            if w.walkable(tx, ty) and not w.hazard_at(tx, ty):
                self.patrol_target = w.tile_center(tx, ty)
                return
        self.patrol_target = (self.x, self.y)

    def _investigate(self, dt, level):
        if self.last_seen:
            self._steer(level, self.last_seen[0], self.last_seen[1])
            if math.hypot(self.last_seen[0] - self.x, self.last_seen[1] - self.y) < 24:
                self.state = "search"
                self.state_t = 0.0
                self.path = []

    def _chase(self, dt, level, dist):
        data = self.data
        in_range = dist <= data.get("range", data.get("attack_range", 200))
        can_attack = self.attack_t <= 0 and self.telegraph_t <= 0 and not self.charging

        if data.get("melee"):
            if dist <= data["attack_range"] and can_attack:
                self.vx = self.vy = 0.0
                self.state = "attack"
                self.state_t = 0.0
                self.attack_t = data["cooldown"]
                self.alert_ring = data["windup"]
            else:
                self._pursue(level, level.player.x, level.player.y)
                if data.get("charge") and self.rng.random() < dt * 0.3 and dist > 260:
                    self.charging = True
                    self.charge_t = 1.1
                    self.charge_dir = math.atan2(level.player.y - self.y,
                                                 level.player.x - self.x)
                    level.sfx.play("boss_roar")
                    level.camera.add_shake(0.4)
            if data.get("slam") and can_attack and dist <= data["attack_range"] * 1.6:
                if self.slam_t <= 0 and self.rng.random() < dt * 0.8:
                    self.slam_t = 0.6
                    self.alert_ring = 0.0
        else:
            # ranged: keep ideal distance
            ideal = data["range"] * 0.75
            if dist > ideal * 1.25:
                self._pursue(level, level.player.x, level.player.y)
            elif dist < ideal * 0.5:
                self._flee(level, level.player.x, level.player.y)
            else:
                self.vx *= (1.0 - dt * 4.0)
                self.vy *= (1.0 - dt * 4.0)
            if can_attack and in_range and level.world.los(self.x, self.y,
                                                           level.player.x,
                                                           level.player.y):
                self.state = "attack"
                self.state_t = 0.0
                self.attack_t = data["cooldown"]
                self.burst_left = data.get("burst", 1)
                self.burst_t = 0.0
                if data.get("telegraph"):
                    self.telegraph_t = data["telegraph"]
                    self.alert_ring = data["telegraph"]

    def _search(self, dt, level):
        if self.path is None:
            self.search_t -= dt
            self.face += dt * 2.2          # look around
            if self.search_t <= 0:
                self.state = "patrol"
                self.patrol_target = None
                self.path = []
        elif self.last_seen:
            self._steer(level, self.last_seen[0], self.last_seen[1])
            if math.hypot(self.last_seen[0] - self.x, self.last_seen[1] - self.y) < 20:
                self.path = None
                self.search_t = S.ENEMY_SEARCH_TIME
        else:
            self.path = None
            self.search_t = 1.5

    def _return(self, dt, level):
        self._steer(level, self.x, self.y)

    # ------------------------------------------------------------- movement
    def _repath(self, level):
        from .pathfinding import find_path
        px, py = self.last_seen or (level.player.x, level.player.y)
        sx = int(self.x // S.TILE_SIZE)
        sy = int(self.y // S.TILE_SIZE)
        tx = int(px // S.TILE_SIZE)
        ty = int(py // S.TILE_SIZE)
        self.path = find_path(level.world, sx, sy, tx, ty)
        self.path_t = S.ENEMY_PATH_RECALC_TIME

    def _pursue(self, level, tx, ty):
        self.path_t -= 1 / 60.0
        if self.path_t <= 0 or not self.path:
            self._repath(level)
        if self.path:
            # follow first waypoint, pop when close
            wx, wy = level.world.tile_center(*self.path[0])
            if math.hypot(wx - self.x, wy - self.y) < 18:
                self.path.pop(0)
            target = level.world.tile_center(*self.path[0]) if self.path else (tx, ty)
        else:
            target = (tx, ty)
        self._steer(level, target[0], target[1])

    def _flee(self, level, tx, ty):
        a = math.atan2(self.y - ty, self.x - tx)
        self.vx = math.cos(a) * self.speed * 0.9
        self.vy = math.sin(a) * self.speed * 0.9

    def _steer(self, level, tx, ty):
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy) or 1.0
        self.vx = dx / d * self.speed
        self.vy = dy / d * self.speed

    # -------------------------------------------------------------- combat
    def _attack(self, dt, level):
        data = self.data
        if data.get("melee"):
            # wind up, then strike
            if self.alert_ring > 0:
                self.alert_ring -= dt
                if self.alert_ring <= 0:
                    self._melee_strike(level)
                    self.state = "chase"
                    self.state_t = 0.0
            self.vx *= (1.0 - dt * 6.0)
            self.vy *= (1.0 - dt * 6.0)
        else:
            # wait out the telegraph, then fire the burst
            if self.telegraph_t > 0:
                return
            if self.burst_left > 0:
                self.burst_t -= dt
                if self.burst_t <= 0:
                    self._fire_bullet(level)
                    self.burst_left -= 1
                    self.burst_t = data.get("burst_gap", 0.12)
            else:
                self.state = "chase"
                self.state_t = 0.0

    def _melee_strike(self, level):
        data = self.data
        player = level.player
        dist = math.hypot(player.x - self.x, player.y - self.y)
        if dist <= data["attack_range"] + 16:
            level.damage_player(self.dmg, math.atan2(player.y - self.y,
                                                     player.x - self.x),
                                source=self)
        level.particles.burst(self.x + math.cos(self.face) * self.radius,
                              self.y + math.sin(self.face) * self.radius,
                              8, (255, 255, 255), 160, 0.15, 3, "circle")
        level.sfx.play("hit_heavy", 0.5)
        self.attack_t = data["cooldown"]

    def _fire_bullet(self, level):
        data = self.data
        px, py = level.player.x, level.player.y
        a = math.atan2(py - self.y, px - self.x) + self.rng.uniform(-1, 1) * data["spread"]
        bx = self.x + math.cos(a) * (self.radius + 10)
        by = self.y + math.sin(a) * (self.radius + 10)
        level.bullets.append(weapons.Bullet(bx, by, a, data["bullet_speed"],
                                            self.dmg, 0, self, (255, 120, 120),
                                            size=4, from_enemy=True))
        level.particles.muzzle_flash(bx, by, a, size=8)
        level.noise_events.append((self.x, self.y, 220.0, level.time))

    def _do_slam(self, level):
        data = self.data
        level.sfx.play("explosion", 0.7)
        level.camera.add_shake(0.55)
        level.particles.explosion(self.x, self.y, 60)
        px, py = level.player.x, level.player.y
        dist = math.hypot(px - self.x, py - self.y)
        if dist < data["attack_range"] * 2.2:
            dmg = self.dmg * 0.9
            level.damage_player(dmg, math.atan2(py - self.y, px - self.x),
                                source=self)

    # -------------------------------------------------------------- damage
    def take_damage(self, dmg, angle, level, knock=1.0, silent=False):
        self.hp -= dmg
        self.flash = S.ENEMY_DAMAGE_FLASH
        self.hit_angle = angle
        resist = self.data.get("knock_resist", 0.0)
        k = S.ENEMY_KNOCKBACK * knock * (1.0 - resist)
        self.knock_vx += math.cos(angle) * k * 0.3
        self.knock_vy += math.sin(angle) * k * 0.3
        self.state = "chase"
        if self.last_seen is None:
            self.last_seen = (level.player.x, level.player.y)
        if not silent:
            if dmg >= 40 or self.boss:
                level.sfx.play("hit_heavy", 0.6)
            else:
                level.sfx.play("hit", 0.5)
        if self.hp <= 0 and not self.dead:
            self.dead = True
            level.kill_enemy(self)

    # ------------------------------------------------------------- drawing
    def draw(self, surf, offset, debug=False):
        ox, oy = offset
        x, y = self.x + ox, self.y + oy
        s = self.spawn_scale if self.spawn_t > 0 else 1.0
        r = max(2, int(self.radius * s))
        col = self.color
        if self.flash > 0:
            col = (255, 255, 255)
        elif self.elite:
            col = tuple(min(255, c + 60) for c in col)
        if self.boss:
            # boss aura
            aura = pygame.Surface((r * 6, r * 6), pygame.SRCALPHA)
            pulse = 0.5 + 0.5 * math.sin(self.state_t * 5)
            pygame.draw.circle(aura, (*self.color, int(50 + 40 * pulse)),
                               (r * 3, r * 3), r * 3)
            surf.blit(aura, (x - r * 3, y - r * 3))
        # body
        body = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(body, col, (r + 2, r + 2), r)
        pygame.draw.circle(body, tuple(max(0, c - 50) for c in col),
                           (r + 2, r + 2), r, 2)
        # direction eye
        ex = r + 2 + math.cos(self.face) * r * 0.45
        ey = r + 2 + math.sin(self.face) * r * 0.45
        pygame.draw.circle(body, (20, 20, 26), (int(ex), int(ey)), max(2, r // 3))
        # weapon arm for ranged
        if not self.data.get("melee") and not self.boss:
            ax = r + 2 + math.cos(self.face) * r * 1.15
            ay = r + 2 + math.sin(self.face) * r * 1.15
            pygame.draw.line(body, (40, 42, 48), (r + 2, r + 2), (ax, ay), 4)
        body = pygame.transform.rotozoom(body, 0, s)
        surf.blit(body, body.get_rect(center=(x, y)))
        # telegraph rings
        if self.alert_ring > 0:
            data = self.data
            prog = 1.0 - self.alert_ring / max(0.01, data.get("windup", 0.5))
            ring_r = self.radius + 10 + prog * 14
            ring = pygame.Surface((int(ring_r * 2), int(ring_r * 2)), pygame.SRCALPHA)
            pygame.draw.circle(ring, (*theme.RED, int(180 * (1 - prog * 0.6))),
                               (ring.get_width() // 2, ring.get_height() // 2),
                               int(ring_r), 3)
            surf.blit(ring, ring.get_rect(center=(x, y)))
        # hp bar
        if self.hp < self.max_hp or self.elite or self.boss:
            bw = max(20, r * 2)
            bar = pygame.Rect(x - bw // 2, y - r - 12, bw, 5)
            pygame.draw.rect(surf, (30, 30, 36), bar)
            frac = max(0.0, self.hp / self.max_hp)
            fill = pygame.Rect(bar.x, bar.y, int(bar.w * frac), bar.h)
            fcol = theme.GREEN if frac > 0.5 else (theme.WARN if frac > 0.25 else theme.RED)
            pygame.draw.rect(surf, fcol, fill)
            if self.elite:
                theme.draw_text(surf, "ELITE", 12, (x, bar.y - 13), theme.AMBER,
                                anchor="center", mono=True)
            if self.boss:
                theme.draw_text(surf, self.data["name"], 15, (x, bar.y - 15),
                                theme.RED, anchor="center", spacing=2)

    @property
    def is_boss(self):
        return self.data.get("boss", False)


class Boss(Enemy):
    def __init__(self, key, x, y, level):
        data = BOSSES[key]
        super().__init__("brute", x, y, level)  # placeholder base
        self.type = key
        self.data = data
        self.boss = True
        self.hp = data["hp"]
        self.max_hp = data["hp"]
        self.speed = data["speed"]
        self.dmg = data["dmg"]
        self.radius = data["radius"]
        self.color = data["color"]
        self.score = data["score"]
        self.spawn_t = 2.2
        self.add_hp = 0.0
        self.summon_t = 0.0

    def update(self, dt, level):
        super().update(dt, level)
        if self.spawn_t <= 0 and self.data.get("spawns") and self.hp < self.max_hp * 0.5:
            self.summon_t -= dt
            if self.summon_t <= 0:
                self.summon_t = 12.0
                for st in self.data["spawns"]:
                    a = self.rng.uniform(0, 6.283)
                    d = 90 + self.rng.uniform(0, 60)
                    sx = self.x + math.cos(a) * d
                    sy = self.y + math.sin(a) * d
                    level.spawn_enemy(st, sx, sy)
                level.sfx.play("boss_roar", 0.6)
                level.floaters.add(self.x, self.y - 40, "REINFORCEMENTS",
                                   theme.RED, 22)
