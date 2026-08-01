"""
hud.py — in-mission tactical interface: vitals, weapon card, wave banner,
combo/score, minimap, crosshair, hitmarkers, damage vignette, medkit ring.
"""
from __future__ import annotations

import math

import pygame

from . import settings as S
from . import theme


class HUD:
    def __init__(self):
        self.hitmarker_t = 0.0
        self.hitmarker_kill = False
        self.banner_slide = 0.0
        self.damage_dir = None
        self.damage_t = 0.0
        self.crosshair_img = None
        self._font_cache = {}

    def on_hit(self, kill=False):
        self.hitmarker_t = 0.22
        self.hitmarker_kill = kill

    # -------------------------------------------------------------- draw
    def draw(self, screen, level):
        p = level.player
        self.damage_t = max(0.0, self.damage_t - 1 / 60.0)
        # ---- minimap (top right)
        mm = level.world.minimap_small
        mmx = S.SCREEN_WIDTH - mm.get_width() - 16
        mmy = 16
        screen.blit(mm, (mmx, mmy))
        pygame.draw.rect(screen, theme.EDGE, (mmx - 2, mmy - 2,
                                              mm.get_width() + 4,
                                              mm.get_height() + 4), 1)
        # entities on minimap
        scale_x = mm.get_width() / level.world.w
        scale_y = mm.get_height() / level.world.h
        for e in level.enemies:
            if e.spawn_t > 0:
                continue
            mx = mmx + int(e.x * scale_x)
            my = mmy + int(e.y * scale_y)
            pygame.draw.rect(screen, theme.RED, (mx - 1, my - 1, 3, 3))
        for pk in level.pickups:
            if pk.type == "gem":
                continue
            mx = mmx + int(pk.x * scale_x)
            my = mmy + int(pk.y * scale_y)
            pygame.draw.rect(screen, theme.GREEN, (mx, my, 2, 2))
        px = mmx + int(p.x * scale_x)
        py = mmy + int(p.y * scale_y)
        pygame.draw.circle(screen, theme.CYAN, (px, py), 3)
        pygame.draw.circle(screen, theme.CYAN, (px, py), 3, 1)
        theme.draw_text(screen, level.mapdef["codename"], 13, (mmx, mmy - 14),
                        theme.TEXT_DIM, anchor="topleft", mono=True)

        # ---- top-left: score / combo / wave
        theme.draw_text(screen, f"SCORE {level.score:08d}", 24, (20, 16),
                        theme.TEXT, spacing=2)
        if level.combo > 1:
            ct = level.combo_t / S.COMBO_WINDOW
            col = theme.AMBER if level.combo < 6 else theme.RED
            theme.draw_text(screen, f"x{level.combo} COMBO", 20,
                            (20, 44), col, spacing=2)
            bar = pygame.Rect(20, 70, 120, 5)
            pygame.draw.rect(screen, (40, 40, 46), bar)
            pygame.draw.rect(screen, col, (bar.x, bar.y, int(bar.w * ct), bar.h))
        theme.draw_text(screen, level.waves.wave_label(), 15, (20, 84),
                        theme.CYAN, mono=True)
        remaining = level.waves.remaining
        if remaining > 0:
            theme.draw_text(screen, f"HOSTILES: {remaining}", 15, (20, 104),
                            theme.TEXT_DIM, mono=True)

        # ---- vitals (bottom-left)
        self._draw_vitals(screen, p)

        # ---- weapon card (bottom-right)
        self._draw_weapon_card(screen, p, level)

        # ---- medkits (above vitals)
        for i in range(S.PLAYER_MEDKIT_MAX):
            x = 26 + i * 26
            y = S.SCREEN_HEIGHT - 108
            on = i < p.medkits
            box = pygame.Rect(x, y, 20, 20)
            pygame.draw.rect(screen, (30, 40, 30) if on else (26, 28, 32), box,
                             border_radius=3)
            pygame.draw.rect(screen, theme.GREEN if on else theme.TEXT_FAINT,
                             box, 1, border_radius=3)
            if on:
                pygame.draw.rect(screen, theme.GREEN, (x + 8, y + 3, 4, 14))
                pygame.draw.rect(screen, theme.GREEN, (x + 3, y + 8, 14, 4))
        if p.medkit_t > 0:
            prog = 1.0 - p.medkit_t / S.PLAYER_MEDKIT_TIME
            rect = pygame.Rect(22, y - 30, 130, 8)
            pygame.draw.rect(screen, (40, 40, 46), rect)
            pygame.draw.rect(screen, theme.GREEN,
                             (rect.x, rect.y, int(rect.w * prog), rect.h))
            theme.draw_text(screen, "APPLYING MEDKIT", 13, (22, y - 48),
                            theme.GREEN, mono=True)

        # ---- wave banner
        self._draw_banner(screen, level)

        # ---- boss bar
        boss = next((e for e in level.enemies if e.is_boss and e.spawn_t <= 0),
                    None)
        if boss is not None:
            bw = 560
            bx = (S.SCREEN_WIDTH - bw) // 2
            by = 66
            pygame.draw.rect(screen, (30, 24, 26),
                             (bx - 3, by - 3, bw + 6, 22), border_radius=4)
            frac = max(0.0, boss.hp / boss.max_hp)
            fill = pygame.Rect(bx, by, int(bw * frac), 16)
            pygame.draw.rect(screen, theme.RED, fill, border_radius=2)
            theme.draw_text(screen, boss.data["name"], 16,
                            (S.SCREEN_WIDTH // 2, by - 18), theme.RED,
                            anchor="center", spacing=3)

        # ---- crosshair
        self._draw_crosshair(screen, p, level)

        # ---- hitmarker
        if self.hitmarker_t > 0:
            self.hitmarker_t -= 1 / 60.0
            mx, my = pygame.mouse.get_pos()
            col = theme.RED if self.hitmarker_kill else theme.TEXT
            r = 10 + int((1 - self.hitmarker_t / 0.22) * 6)
            for a in (45, 135, 225, 315):
                a = math.radians(a)
                x1 = mx + math.cos(a) * r
                y1 = my + math.sin(a) * r
                x2 = mx + math.cos(a) * (r + 7)
                y2 = my + math.sin(a) * (r + 7)
                pygame.draw.line(screen, col, (x1, y1), (x2, y2), 2)

        # ---- damage vignette
        if p.hurt_t > 0 or self.damage_t > 0:
            d = max(p.hurt_t / 0.5, self.damage_t / 0.4)
            if p.health < 25:
                d = max(d, 0.35)
            red = pygame.Surface((S.SCREEN_WIDTH, S.SCREEN_HEIGHT))
            pygame.draw.circle(red, (140, 10, 10), (S.SCREEN_WIDTH // 2,
                                                    S.SCREEN_HEIGHT // 2),
                               S.SCREEN_HEIGHT // 2)
            red.set_alpha(int(120 * d))
            screen.blit(red, (0, 0))

        # ---- low ammo flash on weapon card
        theme.scanlines(screen, alpha=14, step=4)

    # -------------------------------------------------------------- parts
    def _draw_vitals(self, screen, p):
        x0, y0 = 20, S.SCREEN_HEIGHT - 86
        w = 300
        # health
        self._bar(screen, x0, y0, w, 22, p.health / S.PLAYER_MAX_HEALTH,
                  theme.GREEN, "HP", f"{int(p.health)}")
        # armor
        self._bar(screen, x0, y0 + 28, w, 18, p.armor / S.PLAYER_MAX_ARMOR,
                  theme.CYAN, "ARMOR", f"{int(p.armor)}")
        # stamina
        self._bar(screen, x0, y0 + 52, w, 10, p.stamina / S.PLAYER_STAMINA_MAX,
                  theme.AMBER if p.sprint else theme.TEXT_DIM, "STAMINA", "")

    def _bar(self, screen, x, y, w, h, frac, col, label, value):
        pygame.draw.rect(screen, (18, 24, 30), (x, y, w, h), border_radius=3)
        pygame.draw.rect(screen, theme.EDGE, (x, y, w, h), 1, border_radius=3)
        frac = max(0.0, min(1.0, frac))
        if frac > 0:
            fill = pygame.Rect(x + 2, y + 2, int((w - 4) * frac), h - 4)
            pygame.draw.rect(screen, col, fill, border_radius=2)
            # shine
            pygame.draw.line(screen, (255, 255, 255),
                             (fill.x, fill.y + 1), (fill.right, fill.y + 1), 1)
        theme.draw_text(screen, label, 14, (x + 8, y + h // 2 - 8), theme.TEXT,
                        mono=True, spacing=1)
        if value:
            theme.draw_text(screen, value, 15, (x + w - 8, y + h // 2 - 9),
                            theme.TEXT, anchor="topright", mono=True)

    def _draw_weapon_card(self, screen, p, level):
        w = p.weapon
        if w is None:
            return
        data = w.data
        cw, ch = 260, 92
        x = S.SCREEN_WIDTH - cw - 20
        y = S.SCREEN_HEIGHT - ch - 16
        panel = theme.panel(cw, ch, base=theme.BG_PANEL, edge=theme.EDGE)
        screen.blit(panel, (x, y))
        # accent strip
        pygame.draw.rect(screen, data["tracer"],
                         (x, y, 4, ch))
        theme.draw_text(screen, data["name"], 17, (x + 14, y + 8), theme.TEXT,
                        spacing=2)
        ammo_total = w.ammo_total(level.ammo_pools)
        if ammo_total == float("inf"):
            ammo_str = "INF"
        else:
            ammo_str = f"{w.mag} / {int(ammo_total)}"
        col = theme.GREEN if w.mag > 0 else theme.RED
        if w.reload_t > 0:
            col = theme.AMBER
        theme.draw_text(screen, ammo_str, 30, (x + 14, y + 34), col, mono=True,
                        spacing=1)
        # slot label
        slot = w.data["slot"].upper()
        theme.draw_text(screen, f"[{slot}]  QTY {w.mag:02d}", 14,
                        (x + cw - 12, y + 44), theme.TEXT_DIM,
                        anchor="topright", mono=True)
        # reload bar
        if w.reload_t > 0:
            prog = 1.0 - w.reload_t / w.reload_time
            bar = pygame.Rect(x + 14, y + 72, cw - 28, 8)
            pygame.draw.rect(screen, (40, 40, 46), bar)
            pygame.draw.rect(screen, theme.AMBER,
                             (bar.x, bar.y, int(bar.w * prog), bar.h))
            theme.draw_text(screen, "RELOADING", 13, (bar.x + bar.w // 2,
                                                      bar.y - 14),
                            theme.AMBER, anchor="center", mono=True)
        else:
            # bloom indicator
            bloom = w.bloom
            for i in range(5):
                on = bloom > i * 0.02
                pygame.draw.rect(screen, theme.AMBER if on else theme.BG_PANEL_3,
                                 (x + 14 + i * 9, y + 72, 7, 5))
        # switch flash
        if w.switch_t > 0:
            ov = pygame.Surface((cw, ch), pygame.SRCALPHA)
            ov.fill((255, 255, 255, int(60 * w.switch_t / 0.35)))
            screen.blit(ov, (x, y))

    def _draw_banner(self, screen, level):
        wd = level.waves
        if wd.state == "active" and wd.banner_t > 0:
            self.banner_slide = min(1.0, self.banner_slide + 1 / 30.0)
        elif wd.state == "intermission":
            self.banner_slide = min(1.0, self.banner_slide + 1 / 30.0)
        else:
            self.banner_slide = max(0.0, self.banner_slide - 1 / 40.0)
        if self.banner_slide <= 0.01:
            return
        slide = self.banner_slide
        y = int(20 + (1 - slide) * -60)
        cx = S.SCREEN_WIDTH // 2
        if wd.state == "intermission":
            t = max(0.0, wd.state_t)
            theme.draw_text(screen, "NEXT WAVE IN", 20, (cx, y + 26),
                            theme.CYAN, anchor="center", spacing=4)
            theme.draw_text(screen, f"{t:.1f}", 44, (cx, y + 52), theme.TEXT,
                            anchor="center", mono=True)
            theme.draw_text(screen, wd.wave_label(), 15, (cx, y + 100),
                            theme.TEXT_DIM, anchor="center", spacing=2)
        elif wd.state == "active":
            is_boss = wd.wave in S.BOSS_WAVES
            theme.draw_text(screen, "WAVE", 18, (cx, y), theme.CYAN,
                            anchor="center", spacing=6)
            theme.draw_text(screen, str(wd.wave), 64, (cx, y + 34),
                            theme.RED if is_boss else theme.TEXT,
                            anchor="center", spacing=6)
            if is_boss:
                theme.draw_text(screen, "!! HOSTILE COMMAND UNIT DETECTED !!",
                                14, (cx, y + 104), theme.RED, anchor="center",
                                spacing=2)

    def _draw_crosshair(self, screen, p, level):
        mx, my = pygame.mouse.get_pos()
        w = p.weapon
        bloom = w.bloom * 60 if w is not None else 0.0
        gap = 7 + bloom
        col = theme.CYAN if w is None or w.mag > 0 else theme.RED
        for a in (0, 90, 180, 270):
            a = math.radians(a)
            x1 = mx + math.cos(a) * gap
            y1 = my + math.sin(a) * gap
            x2 = mx + math.cos(a) * (gap + 8)
            y2 = my + math.sin(a) * (gap + 8)
            pygame.draw.line(screen, col, (x1, y1), (x2, y2), 2)
        pygame.draw.circle(screen, col, (mx, my), 2)
        # enemy under crosshair
        if p.invuln > 0 and p.dodge_t > 0:
            theme.draw_text(screen, "DODGE", 14, (mx, my + 24), theme.CYAN,
                            anchor="center", mono=True)
