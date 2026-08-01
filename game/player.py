"""
player.py — the operator: movement (accel/friction), sprint + stamina,
dodge roll with i-frames, armor/health, medkit channel, weapon slots,
and a fully procedural soldier render with legs/arms/weapon.
"""
from __future__ import annotations

import math

import pygame

from . import settings as S
from . import theme
from . import weapons


class Player:
    def __init__(self, x, y, level):
        self.level = level
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0
        self.radius = S.PLAYER_RADIUS
        self.health = S.PLAYER_MAX_HEALTH
        self.armor = S.PLAYER_MAX_ARMOR
        self.stamina = S.PLAYER_STAMINA_MAX
        self.sprint = False
        self.face = 0.0
        self.dodge_t = 0.0
        self.dodge_dir = 0.0
        self.invuln = 0.0
        self.medkits = S.PLAYER_MEDKIT_MAX
        self.medkit_t = 0.0
        self.medkit_used = False
        self.weapons: dict[str, weapons.WeaponState] = {
            "primary": None, "secondary": weapons.WeaponState("pistol"),
            "heavy": None}
        self.slot = "secondary"
        self.hurt_t = 0.0
        self.move_anim = 0.0
        self.dodge_flash = 0.0
        self.dead = False
        self.step_t = 0.0

    # ------------------------------------------------------------- weapons
    @property
    def weapon(self) -> weapons.WeaponState:
        return self.weapons[self.slot]

    def add_weapon(self, key, sfx=None):
        slot = weapons.WEAPONS[key]["slot"]
        cur = self.weapons[slot]
        if cur is not None and cur.key == key:
            # convert to ammo
            ammo_pool = "heavy" if weapons.WEAPONS[key]["ammo"] == "heavy" else "light"
            gain = S.AMMO_HEAVY_PICKUP if ammo_pool == "heavy" else 40
            self.level.ammo_pools[ammo_pool] += gain
            if sfx:
                sfx.play("pickup")
            return False
        self.weapons[slot] = weapons.WeaponState(key)
        self.slot = slot
        if sfx:
            sfx.play("weapon")
        return True

    def switch_slot(self, slot):
        if self.weapons[slot] is None:
            return
        if slot == self.slot:
            return
        self.slot = slot
        self.weapon.switch_t = 0.35
        self.level.sfx.play("switch")

    def switch_cycle(self, direction=1):
        order = [s for s in weapons.SLOT_ORDER if self.weapons[s] is not None]
        if len(order) < 2:
            return
        i = order.index(self.slot)
        self.switch_slot(order[(i + direction) % len(order)])

    def try_reload(self):
        if self.weapon.start_reload(self.level.sfx, self.level.ammo_pools):
            self.level.sfx.play("reload_mag", 0.5)

    # -------------------------------------------------------------- update
    def update(self, dt, input_mgr, world):
        if self.dead:
            return
        lvl = self.level
        # --- movement input
        mx = input_mgr.axis("move_x")
        my = input_mgr.axis("move_y")
        length = math.hypot(mx, my)
        if length > 1.0:
            mx /= length
            my /= length
        moving = length > 0.05
        self.sprint = input_mgr.down("sprint") and moving and self.stamina > 1.0 \
            and self.dodge_t <= 0 and self.medkit_t <= 0
        if self.sprint:
            self.stamina = max(0.0, self.stamina - S.PLAYER_STAMINA_DRAIN * dt)
        else:
            self.stamina = min(S.PLAYER_STAMINA_MAX,
                               self.stamina + S.PLAYER_STAMINA_REGEN * dt)

        # dodge
        if input_mgr.pressed("dodge") and self.dodge_t <= 0 and \
                self.stamina >= S.PLAYER_DODGE_COST and self.medkit_t <= 0:
            self.dodge_t = S.PLAYER_DODGE_TIME
            self.invuln = S.PLAYER_INVULN_TIME
            self.stamina -= S.PLAYER_DODGE_COST
            if moving:
                self.dodge_dir = math.atan2(my, mx)
            else:
                self.dodge_dir = self.face
            self.dodge_flash = 0.18
            lvl.sfx.play("dodge")
            lvl.particles.burst(self.x, self.y, 10, theme.CYAN_DIM, 140,
                                0.3, 3, "circle")

        speed = S.PLAYER_BASE_SPEED
        if self.sprint:
            speed *= S.PLAYER_SPRINT_MULTIPLIER
        if self.dodge_t > 0:
            speed = S.PLAYER_DODGE_SPEED
            self.dodge_t -= dt
            # sprint-dodge costs stamina while rolling? no, single cost
        if world.slow_at(self.x, self.y):
            speed *= 0.55

        target_vx = mx * speed
        target_vy = my * speed
        if self.dodge_t > 0:
            target_vx = math.cos(self.dodge_dir) * S.PLAYER_DODGE_SPEED
            target_vy = math.sin(self.dodge_dir) * S.PLAYER_DODGE_SPEED
        if self.medkit_t > 0:
            target_vx = target_vy = 0.0
        accel = S.PLAYER_ACCEL if moving or self.dodge_t > 0 else S.PLAYER_FRICTION
        self.vx += (target_vx - self.vx) * min(1.0, accel * dt / 140.0)
        self.vy += (target_vy - self.vy) * min(1.0, accel * dt / 140.0)
        if not moving and self.dodge_t <= 0:
            damp = max(0.0, 1.0 - S.PLAYER_FRICTION * dt / 120.0)
            self.vx *= damp
            self.vy *= damp
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.x, self.y = world.collide_circle(self.x, self.y, self.radius)

        # aim
        ax, ay = input_mgr.mouse_pos()
        cam = lvl.camera
        wx = ax - cam.offset[0]
        wy = ay - cam.offset[1]
        self.face = math.atan2(wy - self.y, wx - self.x)

        # timers
        if self.invuln > 0:
            self.invuln -= dt
        if self.dodge_flash > 0:
            self.dodge_flash -= dt
        if self.hurt_t > 0:
            self.hurt_t -= dt
        if self.medkit_t > 0:
            self.medkit_t -= dt
            if self.medkit_t <= 0:
                heal = min(S.PLAYER_MEDKIT_HEAL, S.PLAYER_MAX_HEALTH - self.health)
                self.health += heal
                lvl.floaters.add(self.x, self.y - 30, f"+{int(heal)}", theme.GREEN, 24)
                lvl.particles.burst(self.x, self.y, 14, theme.GREEN, 120, 0.5, 3,
                                    "circle")
                lvl.sfx.play("medkit")

        # weapons
        for w in self.weapons.values():
            if w is not None:
                w.update(dt)
        w = self.weapon
        firing = input_mgr.down("fire") and w.data.get("auto", False) or \
            (input_mgr.pressed("fire") and not w.data.get("auto", False))
        if firing and w.can_fire() and self.medkit_t <= 0:
            mx2, my2 = input_mgr.mouse_pos()
            aim_x = mx2 - cam.offset[0]
            aim_y = my2 - cam.offset[1]
            a = math.atan2(aim_y - self.y, aim_x - self.x)
            bx = self.x + math.cos(a) * (self.radius + 14)
            by = self.y + math.sin(a) * (self.radius + 14)
            weapons.spawn_bullets(lvl, bx, by, a + lvl.rng.uniform(-1, 1) * w.bloom,
                                  w.key)
            w.mag -= 1
            w.fire_timer = 60.0 / w.data["rpm"]
            w.bloom = min(0.3, w.bloom + w.data["bloom"])
            w.switch_t = max(w.switch_t, 0.0)
            if w.mag <= 0:
                self.try_reload()
        elif input_mgr.pressed("reload"):
            self.try_reload()

        if input_mgr.pressed("medkit"):
            if self.medkits > 0 and self.health < S.PLAYER_MAX_HEALTH and \
                    self.medkit_t <= 0:
                self.medkits -= 1
                self.medkit_t = S.PLAYER_MEDKIT_TIME
                lvl.sfx.play("reload_start")
        # weapon switching
        if input_mgr.pressed("slot1"):
            self.switch_slot("primary")
        elif input_mgr.pressed("slot2"):
            self.switch_slot("secondary")
        elif input_mgr.pressed("slot3"):
            self.switch_slot("heavy")
        if input_mgr.pressed("wheel_up"):
            self.switch_cycle(-1)
        if input_mgr.pressed("wheel_down"):
            self.switch_cycle(1)

        # footsteps
        if moving and not self.sprint:
            self.step_t -= dt
            if self.step_t <= 0:
                self.step_t = 0.32
                lvl.sfx.play("step", 0.12)
                if lvl.rng.random() < 0.3:
                    lvl.noise_events.append((self.x, self.y, 90.0, lvl.time))
        if self.sprint:
            self.step_t -= dt
            if self.step_t <= 0:
                self.step_t = 0.18
                lvl.sfx.play("step", 0.2)
                lvl.noise_events.append((self.x, self.y, 130.0, lvl.time))
        self.move_anim += dt * (6.0 if moving else 0.0)

    # -------------------------------------------------------------- damage
    def take_damage(self, dmg, angle, source=None):
        if self.dead or self.invuln > 0 or self.dodge_t > 0:
            return
        lvl = self.level
        absorbed = min(self.armor, dmg * S.PLAYER_ARMOR_ABSORB)
        self.armor -= absorbed
        hp_dmg = dmg - absorbed
        if hp_dmg > 0:
            self.health -= hp_dmg
        self.hurt_t = 0.5
        lvl.camera.add_shake(0.3 + dmg / 160.0)
        lvl.hitstop = max(lvl.hitstop, S.HITSTOP_BIG_HIT_TIME * 0.6)
        lvl.sfx.play("hurt" if dmg < 30 else "hurt_crit", 0.7)
        lvl.particles.blood(self.x, self.y, angle, 8)
        if source is not None and hasattr(source, "x"):
            k = math.atan2(self.y - source.y, self.x - source.x)
            self.vx += math.cos(k) * 90
            self.vy += math.sin(k) * 90
        if self.health <= 0:
            self.health = 0
            self.dead = True
            lvl.on_player_death()

    # ------------------------------------------------------------- drawing
    def draw(self, surf, offset, debug=False):
        ox, oy = offset
        x, y = self.x + ox, self.y + oy
        # shadow
        pygame.draw.ellipse(surf, (0, 0, 0, 90),
                            (x - 14, y - 10, 28, 20))
        # dodge trail
        if self.dodge_flash > 0 or self.dodge_t > 0:
            trail = pygame.Surface((44, 44), pygame.SRCALPHA)
            pygame.draw.circle(trail, (53, 224, 255, 70), (22, 22), 20)
            surf.blit(trail, (x - 22, y - 22))
        # legs
        if abs(self.vx) > 8 or abs(self.vy) > 8:
            swing = math.sin(self.move_anim * 1.6) * 5
            dirn = math.atan2(self.vy, self.vx)
            for side in (-1, 1):
                lx = x - math.cos(dirn + math.pi / 2) * side * 5
                ly = y - math.sin(dirn + math.pi / 2) * side * 5
                off = swing * side
                pygame.draw.circle(surf, (34, 42, 50),
                                   (int(lx + off * 0.5), int(ly + off * 0.3)), 5)
        # body
        col = (86, 160, 196) if self.invuln > 0 and int(self.invuln * 14) % 2 == 0 \
            else (74, 140, 176)
        pygame.draw.circle(surf, col, (int(x), int(y)), self.radius)
        pygame.draw.circle(surf, (38, 70, 92), (int(x), int(y)), self.radius, 2)
        # armor plates
        pygame.draw.arc(surf, (120, 190, 220),
                        pygame.Rect(x - 10, y - 10, 20, 20), -2.6, -0.5, 3)
        # weapon
        w = self.weapon
        if w is not None:
            a = self.face
            gun_len = 20 + w.data["kick"] * 2
            gx = x + math.cos(a) * (self.radius - 2)
            gy = y + math.sin(a) * (self.radius - 2)
            gun = pygame.Surface((gun_len + 6, 7), pygame.SRCALPHA)
            pygame.draw.rect(gun, (30, 32, 38), (0, 0, gun_len, 7),
                             border_radius=3)
            pygame.draw.rect(gun, (70, 74, 84), (0, 0, gun_len - 4, 3),
                             border_radius=2)
            gun = pygame.transform.rotate(gun, -math.degrees(a))
            surf.blit(gun, gun.get_rect(center=(gx, gy)))
        # visor
        vx = x + math.cos(self.face) * 7
        vy = y + math.sin(self.face) * 7
        pygame.draw.circle(surf, (18, 24, 30), (int(vx), int(vy)), 7)
        pygame.draw.circle(surf, (150, 235, 255), (int(vx), int(vy)), 3)
        # medkit channel ring
        if self.medkit_t > 0:
            prog = 1.0 - self.medkit_t / S.PLAYER_MEDKIT_TIME
            rect = pygame.Rect(x - 22, y - 22, 44, 44)
            pygame.draw.arc(surf, theme.GREEN, rect, -math.pi / 2,
                            -math.pi / 2 + prog * 2 * math.pi, 4)
            theme.draw_text(surf, "MEDKIT", 13, (x, y - 34), theme.GREEN,
                            anchor="center", mono=True)
        if debug:
            pygame.draw.circle(surf, theme.RED, (int(x), int(y)), self.radius, 1)
