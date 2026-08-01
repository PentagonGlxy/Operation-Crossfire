"""
waves.py — mission director: budget-based enemy composition, pacing,
intermission supply drops, boss waves, and the victory condition.
"""
from __future__ import annotations

import math
import random

from . import settings as S


class WaveDirector:
    def __init__(self, level):
        self.level = level
        self.wave = 0
        self.state = "intermission"     # intermission | active | clear
        self.state_t = 2.5              # first-wave countdown
        self.budget = 0
        self.spent = 0
        self.spawn_timer = 0.0
        self.spawn_interval = 1.4
        self.pending = []               # queued enemy types
        self.banner_t = 0.0
        self.clear_t = 0.0
        self.done = False
        self.rng = random.Random()

    # ------------------------------------------------------------- control
    def start_wave(self):
        self.wave += 1
        self.state = "active"
        self.budget = S.WAVE_BUDGET_BASE + self.wave * S.WAVE_BUDGET_GROWTH
        self.spent = 0
        self.spawn_timer = 0.0
        self.spawn_interval = max(0.45, 1.5 - self.wave * 0.09)
        self.banner_t = 2.2
        self._compose()
        lvl = self.level
        lvl.sfx.play("wave_banner")
        if self.wave in S.BOSS_WAVES:
            lvl.sfx.play("boss_roar", 0.8)

    def _compose(self):
        """Fill the spawn queue from the budget using the wave's roster."""
        w = self.wave
        roster = ["grunt"]
        if w >= 2:
            roster.append("runner")
        if w >= 3:
            roster.append("shooter")
        if w >= 4:
            roster.append("brute")
        if w >= 5:
            roster.append("sniper")
        if w >= 6:
            roster.append("drone")
        weights = {"grunt": 5, "runner": 3, "shooter": 3, "brute": 2,
                   "sniper": 1, "drone": 2}
        self.pending = []
        while self.spent < self.budget:
            kind = self.rng.choices(roster, weights=[weights[k] for k in roster])[0]
            cost = self._cost(kind)
            if self.spent + cost > self.budget:
                if kind == "grunt":
                    break
                continue
            self.pending.append(kind)
            self.spent += cost

    def _cost(self, kind):
        from .enemies import ENEMY_TYPES
        return ENEMY_TYPES[kind]["cost"]

    # -------------------------------------------------------------- update
    def update(self, dt, level):
        self.state_t -= dt
        if self.banner_t > 0:
            self.banner_t -= dt
        if self.state == "intermission":
            if self.state_t <= 0:
                self.start_wave()
        elif self.state == "active":
            # boss wave: spawn boss then trickle adds
            if self.wave in S.BOSS_WAVES and self.wave not in level.bosses_spawned:
                self._spawn_boss(level)
            if self.pending:
                self.spawn_timer -= dt
                if self.spawn_timer <= 0:
                    kind = self.pending.pop(0)
                    self._spawn_enemy(level, kind)
                    self.spawn_timer = self.spawn_interval * self.rng.uniform(0.6, 1.3)
            if not self.pending and not level.enemies:
                self.state = "clear"
                self.clear_t = 0.0
        elif self.state == "clear":
            self.clear_t += dt
            if self.clear_t < 0.4:
                if level.cleared_this_wave != self.wave:
                    level.cleared_this_wave = self.wave
                    level.on_wave_clear()
            if self.clear_t >= S.WAVE_INTERMISSION:
                if self.wave >= S.TOTAL_WAVES:
                    self.done = True
                    level.on_mission_complete()
                else:
                    self.state = "intermission"
                    self.state_t = S.WAVE_INTERMISSION
                    level.on_intermission()

    def _spawn_boss(self, level):
        from .enemies import Boss
        key = "titan" if self.wave == 10 else "brutex"
        level.bosses_spawned.add(self.wave)
        x, y = level.world.spawn
        # boss spawns far from player
        px, py = level.player.x, level.player.y
        best = None
        best_d = -1
        for sx, sy in level.world.enemy_spawns:
            d = math.hypot(sx - px, sy - py)
            if d > best_d:
                best_d = d
                best = (sx, sy)
        boss = Boss(key, best[0], best[1], level)
        level.enemies.append(boss)
        level.sfx.play("boss_roar")
        level.floaters.add(best[0], best[1] - 60, key.upper(), (255, 70, 85), 34)
        level.camera.add_shake(0.5)

    def _spawn_enemy(self, level, kind):
        px, py = level.player.x, level.player.y
        w = level.world
        # spawn in a ring around the operator so the action stays hot
        spot = None
        for _ in range(24):
            a = self.rng.uniform(0, 6.283)
            d = self.rng.uniform(520.0, 900.0)
            sx = px + math.cos(a) * d
            sy = py + math.sin(a) * d
            tx = int(sx // S.TILE_SIZE)
            ty = int(sy // S.TILE_SIZE)
            if w.walkable(tx, ty) and not w.hazard_at(tx, ty):
                spot = (sx, sy)
                break
        if spot is None:
            best, best_d = None, -1
            for sx, sy in w.enemy_spawns:
                d = math.hypot(sx - px, sy - py)
                if d > best_d:
                    best_d = d
                    best = (sx, sy)
            spot = best
        elite = self.rng.random() < min(0.45, S.ELITE_CHANCE_BASE +
                                        self.wave * S.ELITE_CHANCE_GROWTH)
        level.spawn_enemy(kind, spot[0], spot[1], elite=elite)

    # ------------------------------------------------------------- info
    @property
    def remaining(self):
        return len(self.pending) + len(self.level.enemies)

    def wave_label(self):
        return f"WAVE {self.wave} / {S.TOTAL_WAVES}"
