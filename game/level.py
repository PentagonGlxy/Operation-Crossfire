"""
level.py — mission state: owns the world, player, enemies, bullets, pickups,
particles, camera, wave director, score/combo, and all damage routing.
"""
from __future__ import annotations

import math
import random

import pygame

from . import settings as S
from . import theme
from . import weapons
from .camera import Camera
from .enemies import Enemy
from .particles import ParticleSystem, Floaters
from .pickups import Pickup
from .waves import WaveDirector
from .world import World


class Level:
    def __init__(self, mapdef, sfx, save):
        self.mapdef = mapdef
        self.sfx = sfx
        self.save = save
        self.rng = random.Random()
        self.world = World(mapdef)
        self.camera = Camera()
        self.particles = ParticleSystem()
        self.floaters = Floaters()
        self.player = None
        self.enemies: list[Enemy] = []
        self.bullets: list[weapons.Bullet] = []
        self.explosions: list[weapons.Explosion] = []
        self.pickups: list[Pickup] = []
        self.noise_events = []
        self.ammo_pools = {"light": 60, "heavy": 4}
        self.waves = WaveDirector(self)
        self.time = 0.0
        self.dt = 1 / S.FPS
        self.hitstop = 0.0
        self.score = 0
        self.combo = 0
        self.combo_t = 0.0
        self.kills = 0
        self.shots = 0
        self.hits = 0
        self.damage_dealt = 0.0
        self.bosses_spawned = set()
        self.cleared_this_wave = 0
        self.hud = None
        self.over = False          # mission over (death or victory)
        self.victory = False
        self.death_t = 0.0
        self.ambient_t = 0.0
        self.slowmo = 0.0
        self.light_surface = None
        self.light_gradient = self._make_light_gradient()
        self.vignette = self._make_vignette()
        self._build_level()

    # ------------------------------------------------------------- setup
    def _build_level(self):
        from .player import Player
        self.player = Player(self.world.spawn[0], self.world.spawn[1], self)
        self.camera.reset(self.world.spawn[0], self.world.spawn[1])
        # starter pickups: a couple of weapons at the start area
        self.pickups.append(Pickup("medkit", self.world.spawn[0] + 130,
                                   self.world.spawn[1] + 60))
        self.pickups.append(Pickup("ammo_light", self.world.spawn[0] - 130,
                                   self.world.spawn[1] + 60))
        self.player.medkits = 1
        self._register_barrels()

    def _make_light_gradient(self):
        r = 320
        surf = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        for i in range(r, 0, -2):
            a = int(255 * (1.0 - i / r) ** 1.6)
            pygame.draw.circle(surf, (255, 240, 210, a), (r, r), i)
        return surf

    def _make_vignette(self):
        surf = pygame.Surface((S.SCREEN_WIDTH, S.SCREEN_HEIGHT), pygame.SRCALPHA)
        for i in range(0, 220, 4):
            a = int(70 * (i / 220) ** 2)
            pygame.draw.rect(surf, (0, 0, 0, a),
                             (0, 0, S.SCREEN_WIDTH, S.SCREEN_HEIGHT),
                             i, border_radius=0)
        return surf

    # ------------------------------------------------------------ spawning
    def spawn_enemy(self, kind, x, y, elite=False):
        if len(self.enemies) >= S.ENEMY_MAX_ALIVE:
            return None
        e = Enemy(kind, x, y, self, elite=elite)
        self.enemies.append(e)
        return e

    # ------------------------------------------------------------ scoring
    def add_score(self, amount, x=None, y=None, combo=True):
        if combo and amount > 0:
            self.combo = min(S.COMBO_MAX, self.combo + 1)
            self.combo_t = S.COMBO_WINDOW
            mult = self.combo
        else:
            mult = 1
        gained = amount * mult
        self.score += gained
        if x is not None and gained > 0:
            self.floaters.add(x, y, f"+{gained}", theme.AMBER if mult > 1
                              else theme.TEXT, 20)
            if mult > 1 and mult % 3 == 0:
                self.sfx.play("combo_up", 0.5)
        return gained

    # ------------------------------------------------------------- damage
    def damage_player(self, dmg, angle, source=None):
        self.player.take_damage(dmg, angle, source)

    def damage_enemy(self, enemy, dmg, angle, source="player", knock=1.0,
                     silent=False):
        if enemy.dead:
            return
        if source == "player":
            self.hits += 1
            self.damage_dealt += dmg
            if self.hud:
                self.hud.on_hit()
            if S.SHOW_DAMAGE_NUMBERS:
                crit = dmg >= 40
                self.floaters.add(enemy.x, enemy.y - enemy.radius - 8,
                                  str(int(round(dmg))),
                                  theme.RED if crit else theme.TEXT_DIM,
                                  24 if crit else 17)
        enemy.take_damage(dmg, angle, self, knock=knock, silent=silent)

    def kill_enemy(self, enemy):
        if enemy in self.enemies:
            self.enemies.remove(enemy)
        self.kills += 1
        if self.hud:
            self.hud.on_hit(kill=True)
        is_boss = enemy.is_boss
        base = int(enemy.score)
        self.add_score(base, enemy.x, enemy.y - 20, combo=not is_boss)
        # drops
        if is_boss:
            self.pickups.append(Pickup("medkit", enemy.x + 20, enemy.y))
            self.pickups.append(Pickup("armor", enemy.x - 20, enemy.y))
            self.pickups.append(Pickup("ammo_heavy", enemy.x, enemy.y + 20))
            self.pickups.append(Pickup("weapon", enemy.x, enemy.y - 20,
                                       weapon_key=self._drop_weapon()))
        else:
            r = self.rng.random()
            if enemy.elite:
                self.pickups.append(Pickup("medkit", enemy.x, enemy.y))
                if r < 0.6:
                    self.pickups.append(Pickup("weapon", enemy.x + 24, enemy.y,
                                               weapon_key=self._drop_weapon()))
            elif r < 0.06:
                self.pickups.append(Pickup("medkit", enemy.x, enemy.y))
            elif r < 0.13:
                self.pickups.append(Pickup("armor", enemy.x, enemy.y))
            elif r < 0.24:
                self.pickups.append(Pickup("ammo_light", enemy.x, enemy.y))
            if self.rng.random() < 0.22:
                self.pickups.append(Pickup("gem", enemy.x + self.rng.uniform(-14, 14),
                                           enemy.y + self.rng.uniform(-14, 14)))
        # fx
        self.particles.blood(enemy.x, enemy.y, enemy.hit_angle, 16)
        self.particles.burst(enemy.x, enemy.y, 6, enemy.color, 180, 0.3, 3,
                             "circle")
        self.world.decals.blood(enemy.x, enemy.y, enemy.hit_angle)
        self.sfx.play("kill", 0.6)
        self.camera.add_shake(0.12 if not is_boss else 0.5)
        self.hitstop = max(self.hitstop, S.HITSTOP_KILL_TIME)
        if is_boss:
            self.slowmo = 0.5
            self.sfx.play("wave_clear")
            self.floaters.add(enemy.x, enemy.y - 60, "BOSS DOWN", theme.AMBER, 34)

    def _drop_weapon(self):
        owned = {w.key for w in self.player.weapons.values() if w is not None}
        owned.add("pistol")
        candidates = [k for k, d in weapons.WEAPONS.items() if k not in owned]
        if not candidates:
            return "rifle"
        # prefer higher-tier weapons
        return self.rng.choice(candidates)

    def explode(self, x, y, radius, dmg, from_enemy=False, source=None):
        self.explosions.append(weapons.Explosion(x, y, radius, dmg, from_enemy))
        self.particles.explosion(x, y, radius * 0.8)
        self.world.decals.scorch(x, y, radius * 0.5)
        self.sfx.play("explosion" if not from_enemy else "explosion", 0.8)
        self.camera.add_shake(0.35 if not from_enemy else 0.2)
        self.noise_events.append((x, y, 640.0, self.time))
        # damage entities
        if not from_enemy:
            for e in list(self.enemies):
                d = math.hypot(e.x - x, e.y - y)
                if d < radius + e.radius:
                    fall = 1.0 - d / (radius + e.radius)
                    self.damage_enemy(e, dmg * (0.4 + 0.6 * fall),
                                      math.atan2(e.y - y, e.x - x),
                                      knock=1.6)
        else:
            p = self.player
            d = math.hypot(p.x - x, p.y - y)
            if d < radius + p.radius:
                fall = 1.0 - d / (radius + p.radius)
                self.damage_player(dmg * (0.4 + 0.6 * fall),
                                   math.atan2(p.y - y, p.x - x))
        # chain barrels
        for barrel in list(getattr(self, "barrels", [])):
            if barrel is not None and barrel["alive"]:
                d = math.hypot(barrel["x"] - x, barrel["y"] - y)
                if d < radius * 1.6:
                    self.destroy_barrel(barrel)

    # ------------------------------------------------------------ barrels
    def _register_barrels(self):
        self.barrels = []
        for ty in range(self.world.rows):
            for tx in range(self.world.cols):
                if self.world.tiles[ty][tx] == S.TILE_BLOCK and \
                        self.world.deco[ty][tx] == 8 and self.rng.random() < 0.25:
                    cx = tx * S.TILE_SIZE + S.TILE_SIZE // 2
                    cy = ty * S.TILE_SIZE + S.TILE_SIZE // 2
                    self.barrels.append({"x": cx, "y": cy, "alive": True})

    def destroy_barrel(self, barrel):
        barrel["alive"] = False
        self.explode(barrel["x"], barrel["y"], S.BARREL_EXPLOSION_RADIUS,
                     S.BARREL_EXPLOSION_DAMAGE)

    # -------------------------------------------------------------- update
    def update(self, dt, input_mgr):
        if self.over:
            self.death_t += dt
            self.particles.update(dt)
            self.floaters.update(dt)
            return
        if self.hitstop > 0:
            self.hitstop -= dt
            return
        self.dt = dt
        self.time += dt
        if self.slowmo > 0:
            self.slowmo -= dt
            dt *= 0.25

        # combo decay
        if self.combo_t > 0:
            self.combo_t -= dt
            if self.combo_t <= 0:
                self.combo = 0

        # player
        self.player.update(dt, input_mgr, self.world)
        if self.player.dead:
            return

        # enemies
        for e in list(self.enemies):
            e.update(dt, self)
        # separation
        self._separate()

        # bullets
        self._update_bullets(dt)

        # explosions
        for ex in list(self.explosions):
            ex.life -= dt
            if ex.life <= 0:
                self.explosions.remove(ex)

        # pickups
        for pk in list(self.pickups):
            pk.update(dt)
            pk.try_collect(self)
            if pk.taken:
                self.pickups.remove(pk)

        # wave director
        self.waves.update(dt, self)

        # lava hazard on player
        if self.world.hazard_at(int(self.player.x // S.TILE_SIZE),
                                int(self.player.y // S.TILE_SIZE)):
            self.damage_player(16 * dt, 0.0)
            if self.rng.random() < dt * 6:
                self.particles.burst(self.player.x, self.player.y, 4,
                                     (255, 130, 40), 100, 0.4, 3, "circle")
                self.sfx.play("tick", 0.15)

        # noise events decay
        self.noise_events = [n for n in self.noise_events
                             if self.time - n[3] < 1.2]

        # ambient
        self.ambient_t -= dt
        if self.ambient_t <= 0:
            self.ambient_t = 0.15
            self._ambient_puff()

        # particles / floaters / camera
        self.particles.update(dt)
        self.floaters.update(dt)
        self.camera.update(dt, (self.player.x, self.player.y),
                           aim_pos=None,
                           bounds=(self.world.w, self.world.h))

    def _ambient_puff(self):
        kind = self.mapdef.get("ambient", "dust")
        x = self.camera.x + self.rng.uniform(-S.SCREEN_WIDTH // 2,
                                             S.SCREEN_WIDTH // 2)
        y = self.camera.y + self.rng.uniform(-S.SCREEN_HEIGHT // 2,
                                             S.SCREEN_HEIGHT // 2)
        tx = int(x // S.TILE_SIZE)
        ty = int(y // S.TILE_SIZE)
        if not self.world.walkable(tx, ty):
            return
        if kind == "dust":
            self.particles.spawn(x, y, self.rng.uniform(-8, 8),
                                 self.rng.uniform(-14, -4),
                                 self.rng.uniform(2, 4), self.rng.uniform(1, 2),
                                 (120, 120, 118, 60), drag=0.2, shape="circle",
                                 fade=True)
        elif kind == "embers":
            self.particles.spawn(x, y, self.rng.uniform(-12, 12),
                                 self.rng.uniform(-30, -10),
                                 self.rng.uniform(1.5, 3), self.rng.uniform(1, 2),
                                 (255, 150, 60, 160), drag=0.2, shape="circle",
                                 glow=True, fade=True)
        elif kind == "mist":
            self.particles.spawn(x, y, self.rng.uniform(6, 16), 0,
                                 self.rng.uniform(2, 4), self.rng.uniform(10, 22),
                                 (110, 130, 140, 30), drag=0.1, shape="circle",
                                 fade=True)

    def _separate(self):
        es = self.enemies
        n = len(es)
        if n < 2:
            return
        rr = S.ENEMY_SEPARATION
        for i in range(n):
            ei = es[i]
            for j in range(i + 1, n):
                ej = es[j]
                dx = ei.x - ej.x
                dy = ei.y - ej.y
                d2 = dx * dx + dy * dy
                rr = ei.radius + ej.radius + 4
                if d2 < rr * rr and d2 > 0.01:
                    d = math.sqrt(d2)
                    push = (rr - d) / d * 0.5
                    ei.x += dx * push
                    ei.y += dy * push
                    ej.x -= dx * push
                    ej.y -= dy * push

    def _update_bullets(self, dt):
        world = self.world
        for b in list(self.bullets):
            b.update(dt)
            if b.dead:
                self.bullets.remove(b)
                continue
            tx = int(b.x // S.TILE_SIZE)
            ty = int(b.y // S.TILE_SIZE)
            if world.solid_at(tx, ty):
                self._bullet_hit_wall(b, tx, ty)
                continue
            # barrels
            hit = False
            for barrel in self.barrels:
                if barrel["alive"] and math.hypot(barrel["x"] - b.x,
                                                  barrel["y"] - b.y) < 26:
                    self.destroy_barrel(barrel)
                    b.dead = True
                    hit = True
                    break
            if hit:
                continue
            # hit entities
            hit = False
            if b.from_enemy:
                p = self.player
                if not p.dead and p.invuln <= 0 and \
                        math.hypot(p.x - b.x, p.y - b.y) < p.radius + b.radius:
                    self.damage_player(b.dmg, math.atan2(b.vy, b.vx))
                    self.particles.blood(b.x, b.y, math.atan2(b.vy, b.vx), 6)
                    b.dead = True
                    hit = True
            else:
                for e in list(self.enemies):
                    if e.spawn_t > 0:
                        continue
                    if math.hypot(e.x - b.x, e.y - b.y) < e.radius + b.radius:
                        self.damage_enemy(e, b.dmg, math.atan2(b.vy, b.vx),
                                          knock=1.0)
                        self.particles.blood(b.x, b.y, math.atan2(b.vy, b.vx), 4)
                        self.hits += 1
                        if b.pierce > 0:
                            b.pierce -= 1
                            if b.pierce < 0:
                                b.dead = True
                        else:
                            b.dead = True
                        hit = True
                        if b.aoe > 0:
                            self._bullet_explode(b)
                        break
            if b.dead:
                continue
            if hit:
                continue
            # tracer trail
            if self.rng.random() < 0.5:
                self.particles.spawn(b.x, b.y, 0, 0, 0.12, b.size,
                                     (*b.color, 120), drag=0, shape="circle",
                                     glow=True, fade=True)

    def _bullet_hit_wall(self, b, tx, ty):
        cx = tx * S.TILE_SIZE + S.TILE_SIZE // 2
        cy = ty * S.TILE_SIZE + S.TILE_SIZE // 2
        a = math.atan2(b.y - cy, b.x - cx)
        self.particles.sparks(b.x, b.y, a, 5)
        if b.aoe > 0:
            self._bullet_explode(b)
        else:
            b.dead = True

    def _bullet_explode(self, b):
        self.explode(b.x, b.y, b.aoe, b.dmg * 1.6, from_enemy=b.from_enemy)
        b.dead = True

    # ------------------------------------------------------------- events
    def on_player_death(self):
        self.over = True
        self.victory = False
        self.death_t = 0.0
        self.slowmo = 0.6
        self.sfx.play("game_over")
        self.camera.add_shake(0.8)
        self.particles.blood(self.player.x, self.player.y, 0, 40)
        self.particles.explosion(self.player.x, self.player.y, 70)
        self.save.update_best(self.score, self.waves.wave)
        self.save.save()

    def on_mission_complete(self):
        self.over = True
        self.victory = True
        self.death_t = 0.0
        self.sfx.play("victory")
        self.save.update_best(self.score, S.TOTAL_WAVES)
        self.save.save()

    def on_wave_clear(self):
        bonus = S.SCORE_PER_WAVE_BONUS_BASE + self.waves.wave * \
            S.SCORE_PER_WAVE_BONUS_GROWTH
        self.add_score(bonus, self.player.x, self.player.y - 40, combo=False)
        self.sfx.play("wave_clear")
        self.floaters.add(self.player.x, self.player.y - 70, "WAVE CLEAR",
                          theme.GREEN, 30)

    def on_intermission(self):
        # supply drop near player
        choices = ["medkit", "armor", "ammo_light"]
        if self.waves.wave >= 4:
            choices.append("ammo_heavy")
        kind = self.rng.choice(choices)
        if self.waves.wave >= 3 and self.rng.random() < 0.5:
            kind = "weapon"
        pk = Pickup(kind, self.player.x + 40, self.player.y + 40)
        if kind == "weapon":
            owned = {w.key for w in self.player.weapons.values() if w is not None}
            owned.add("pistol")
            cands = [k for k in weapons.WEAPONS if k not in owned]
            pk.weapon_key = self.rng.choice(cands) if cands else "rifle"
        self.pickups.append(pk)
        self.player.health = min(S.PLAYER_MAX_HEALTH, self.player.health + 15)

    # ------------------------------------------------------------- drawing
    def draw(self, screen, show_hud_bg=True):
        world = self.world
        world.draw(screen, self.camera)
        ox, oy = self.camera.offset
        # pickups
        for pk in self.pickups:
            pk.draw(screen, (ox, oy))
        # enemies
        for e in self.enemies:
            e.draw(screen, (ox, oy), debug=S.DEBUG and S.SHOW_HITBOXES)
        # player
        self.player.draw(screen, (ox, oy), debug=S.DEBUG and S.SHOW_HITBOXES)
        # bullets
        for b in self.bullets:
            x, y = b.x + ox, b.y + oy
            pygame.draw.circle(screen, b.color, (int(x), int(y)), b.size)
            tail_x = x - b.vx * 0.012
            tail_y = y - b.vy * 0.012
            pygame.draw.line(screen, (*b.color, 100), (x, y), (tail_x, tail_y), 1)
        # explosions
        for ex in self.explosions:
            t = ex.life / ex.max_life
            r = int(ex.radius * (1.0 + (1.0 - t) * 0.6))
            flash = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(flash, (255, 200, 120, int(150 * t)), (r, r), r)
            pygame.draw.circle(flash, (255, 255, 255, int(200 * t)), (r, r),
                               int(r * 0.5))
            screen.blit(flash, (ex.x + ox - r, ex.y + oy - r))
        # particles
        self.particles.draw(screen, (ox, oy))
        self.floaters.draw(screen, (ox, oy))
        # lighting
        if S.LIGHTING_ENABLED:
            self._draw_lighting(screen, ox, oy)
        # vignette
        screen.blit(self.vignette, (0, 0))
        # low-hp pulse
        p = self.player
        if p is not None and not p.dead and p.health < 35:
            pulse = (math.sin(self.time * 6) * 0.5 + 0.5) * 0.5
            red = pygame.Surface((S.SCREEN_WIDTH, S.SCREEN_HEIGHT))
            red.fill((120, 0, 0))
            red.set_alpha(int(40 + 50 * pulse))
            screen.blit(red, (0, 0))

    def _draw_lighting(self, screen, ox, oy):
        if self.light_surface is None:
            self.light_surface = pygame.Surface((S.SCREEN_WIDTH, S.SCREEN_HEIGHT))
            self.light_surface.fill((14, 18, 26))
        dark = self.light_surface
        dark.fill((14, 18, 26))
        # player light
        p = self.player
        if p is not None and not p.dead:
            dark.blit(self.light_gradient, (p.x + ox - 320, p.y + oy - 320),
                      special_flags=pygame.BLEND_ADD)
        # muzzle lights (recent shots)
        for b in self.bullets[-6:]:
            dark.blit(self.light_gradient, (b.x + ox - 160, b.y + oy - 160),
                      special_flags=pygame.BLEND_ADD)
        # explosion lights
        for ex in self.explosions:
            r = int(ex.radius * 2)
            dark.blit(pygame.transform.smoothscale(self.light_gradient, (r, r)),
                      (ex.x + ox - r // 2, ex.y + oy - r // 2),
                      special_flags=pygame.BLEND_ADD)
        # lava glow
        if self.mapdef["key"] == "volcanic":
            w = self.world
            for ty in range(w.rows):
                for tx in range(w.cols):
                    if w.tiles[ty][tx] == S.TILE_LAVA:
                        gx = tx * S.TILE_SIZE + S.TILE_SIZE // 2 + ox
                        gy = ty * S.TILE_SIZE + S.TILE_SIZE // 2 + oy
                        if 0 <= gx <= S.SCREEN_WIDTH and 0 <= gy <= S.SCREEN_HEIGHT:
                            dark.blit(self.light_gradient, (gx - 140, gy - 140),
                                      special_flags=pygame.BLEND_ADD)
        dark.set_alpha(185)
        screen.blit(dark, (0, 0))
