"""
screens.py — every non-gameplay screen of OPERATION CROSSFIRE v2.0:
boot splash, main menu, map select + armory, mission briefing, settings,
pause, game over and victory. All drawn procedurally in one design language.
"""
from __future__ import annotations

import math
import random

import pygame

from . import settings as S
from . import theme
from . import weapons


# ---------------------------------------------------------------------------
# Shared pieces
# ---------------------------------------------------------------------------
class MenuBackground:
    """Animated tactical backdrop: grid, drifting particles, scanlines."""

    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.t = 0.0
        self.particles = []
        self.sweep = 0.0

    def update(self, dt):
        self.t += dt
        self.sweep = (self.sweep + dt * 0.05) % 1.2
        if self.rng.random() < dt * 30:
            self.particles.append({
                "x": self.rng.uniform(0, S.SCREEN_WIDTH),
                "y": S.SCREEN_HEIGHT + 10,
                "vy": self.rng.uniform(-40, -14),
                "vx": self.rng.uniform(-8, 8),
                "size": self.rng.uniform(1, 3),
                "life": self.rng.uniform(2, 5),
            })
        for p in self.particles:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["life"] -= dt
        self.particles = [p for p in self.particles if p["life"] > 0]

    def draw(self, surf, accent=theme.ACCENT):
        surf.fill(theme.BG_DEEP)
        # grid
        step = 64
        for x in range(0, S.SCREEN_WIDTH, step):
            pygame.draw.line(surf, (14, 20, 27), (x, 0), (x, S.SCREEN_HEIGHT))
        for y in range(0, S.SCREEN_HEIGHT, step):
            pygame.draw.line(surf, (14, 20, 27), (0, y), (S.SCREEN_WIDTH, y))
        # corner brackets
        for cx, cy in ((0, 0), (S.SCREEN_WIDTH, 0), (0, S.SCREEN_HEIGHT),
                       (S.SCREEN_WIDTH, S.SCREEN_HEIGHT)):
            a = 46
            for dx, dy, sx, sy in ((1, 0, -1, 1), (0, 1, 1, -1)):
                pygame.draw.line(surf, (*accent, 90), (cx + dx * 0, cy + dy * 0),
                                 (cx + dx * a, cy + dy * 0), 2)
                pygame.draw.line(surf, (*accent, 90), (cx + dx * 0, cy + dy * 0),
                                 (cx + dx * 0, cy + dy * a), 2)
        # signal sweep
        if self.sweep < 1.0:
            sx = int(self.sweep * S.SCREEN_WIDTH * 1.4) - S.SCREEN_WIDTH * 0.2
            sweep = pygame.Surface((260, S.SCREEN_HEIGHT), pygame.SRCALPHA)
            for i in range(260):
                a = int(28 * (1.0 - abs(i - 130) / 130))
                pygame.draw.line(sweep, (*accent, a), (i, 0), (i, S.SCREEN_HEIGHT))
            surf.blit(sweep, (sx, 0))
        # particles
        for p in self.particles:
            a = int(255 * min(1.0, p["life"]))
            pygame.draw.circle(surf, (*accent, a),
                               (int(p["x"]), int(p["y"])), int(p["size"]))
        # scanlines
        theme.scanlines(surf, alpha=22, step=3)
        # top/bottom bars
        pygame.draw.line(surf, theme.EDGE, (0, 0), (S.SCREEN_WIDTH, 0))
        pygame.draw.line(surf, theme.EDGE, (0, S.SCREEN_HEIGHT - 1),
                         (S.SCREEN_WIDTH, S.SCREEN_HEIGHT - 1))


def rank_for(score, wave):
    if wave >= S.TOTAL_WAVES:
        return "S+", theme.PURPLE, "MISSION COMPLETE"
    if score >= 60000:
        return "S", theme.AMBER, "OUTSTANDING"
    if score >= 30000:
        return "A", theme.GREEN, "EXCELLENT"
    if score >= 12000:
        return "B", theme.CYAN, "SOLID"
    if score >= 4000:
        return "C", theme.TEXT, "COMPETENT"
    return "D", theme.TEXT_DIM, "MORE TRAINING REQUIRED"


class StatsScreen:
    """Shared game-over / victory layout."""

    def __init__(self, level, app, victory=False):
        self.app = app
        self.level = level
        self.victory = victory
        self.t = 0.0
        self.buttons = []
        bx = S.SCREEN_WIDTH // 2 - 120
        self.buttons.append(theme.Button(
            (bx, 560, 120, 44), "RE-DEPLOY", size=20,
            key=pygame.K_r, accent=theme.CYAN))
        self.buttons.append(theme.Button(
            (bx + 130, 560, 120, 44), "MAIN MENU", size=20,
            key=pygame.K_m, accent=theme.AMBER))
        self.rows = None

    def handle_event(self, ev):
        for b in self.buttons:
            if b.handle_event(ev, self.app.sfx):
                if b.label == "RE-DEPLOY":
                    self.app.start_mission(self.level.mapdef["key"],
                                           keep_loadout=True)
                else:
                    self.app.set_state("menu")
                return True
        return False

    def update(self, dt):
        self.t += dt
        for b in self.buttons:
            b.update(dt)

    def draw(self, screen):
        bg = MenuBackground()
        bg.draw(screen, theme.ACCENT if self.victory else theme.RED)
        lvl = self.level
        cx = S.SCREEN_WIDTH // 2
        label = "MISSION COMPLETE" if self.victory else "K.I.A."
        col = theme.GREEN if self.victory else theme.RED
        theme.draw_text(screen, label, 72, (cx, 90), col, anchor="center",
                        spacing=8, glow=True)
        theme.draw_text(screen, lvl.mapdef["codename"], 22, (cx, 170),
                        theme.TEXT_DIM, anchor="center", spacing=4)
        rank, rcol, rnote = rank_for(lvl.score, lvl.waves.wave)
        theme.draw_text(screen, f"RANK {rank}", 44, (cx, 226), rcol,
                        anchor="center", spacing=6)
        theme.draw_text(screen, rnote, 16, (cx, 280), theme.TEXT_DIM,
                        anchor="center", spacing=2)
        # stats panel
        pw, ph = 560, 190
        panel = theme.panel(pw, ph, base=theme.BG_PANEL)
        screen.blit(panel, (cx - pw // 2, 320))
        stats = [
            ("FINAL SCORE", f"{lvl.score:,}"),
            ("WAVES SURVIVED", f"{min(lvl.waves.wave, S.TOTAL_WAVES)} / {S.TOTAL_WAVES}"),
            ("KILLS", f"{lvl.kills}"),
            ("ACCURACY", f"{100 * lvl.hits // max(1, lvl.shots)}%"),
            ("DAMAGE DEALT", f"{int(lvl.damage_dealt)}"),
            ("BEST SCORE", f"{max(lvl.score, self.app.save.best_score):,}"),
        ]
        for i, (k, v) in enumerate(stats):
            x = cx - pw // 2 + 40 + (i % 2) * 240
            y = 340 + (i // 2) * 52
            theme.draw_text(screen, k, 14, (x, y), theme.TEXT_DIM, mono=True,
                            spacing=1)
            theme.draw_text(screen, v, 24, (x, y + 18), theme.TEXT, mono=True)
        # new best
        if lvl.score >= self.app.save.best_score and lvl.score > 0:
            theme.draw_text(screen, "NEW PERSONAL BEST", 18, (cx, 532),
                            theme.AMBER, anchor="center", spacing=3)
        for b in self.buttons:
            b.draw(screen)
        self._draw_footer(screen)

    def _draw_footer(self, screen):
        theme.draw_text(screen, "[R] REDEPLOY    [M] MENU", 15,
                        (S.SCREEN_WIDTH // 2, S.SCREEN_HEIGHT - 30),
                        theme.TEXT_FAINT, anchor="center", mono=True)


# ---------------------------------------------------------------------------
# Individual screens
# ---------------------------------------------------------------------------
class SplashScreen:
    def __init__(self, app):
        self.app = app
        self.t = 0.0
        self.done = False

    def handle_event(self, ev):
        if ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            self.app.set_state("menu")

    def update(self, dt):
        self.t += dt
        if self.t > 2.6 and not self.done:
            self.done = True
            self.app.set_state("menu")

    def draw(self, screen):
        bg = MenuBackground()
        bg.draw(screen)
        cx = S.SCREEN_WIDTH // 2
        cy = S.SCREEN_HEIGHT // 2
        if self.t > 0.3:
            theme.draw_text(screen, "OPERATION", 44, (cx, cy - 80),
                            theme.TEXT_DIM, anchor="center", spacing=10)
        if self.t > 0.7:
            theme.draw_text(screen, "CROSSFIRE", 90, (cx, cy - 30),
                            theme.CYAN, anchor="center", spacing=12, glow=True)
        if self.t > 1.1:
            theme.draw_text(screen, "v" + S.GAME_VERSION + "  —  NEXT LEVEL",
                            20, (cx, cy + 40), theme.AMBER, anchor="center",
                            spacing=4)
        # loading bars
        n = 12
        for i in range(n):
            prog = min(1.0, max(0.0, (self.t - 1.3) * 1.4 - i * 0.06))
            x = cx - n * 12 + i * 24
            y = cy + 90
            pygame.draw.rect(screen, theme.BG_PANEL_3, (x, y, 16, 10))
            if prog > 0:
                h = int(10 * prog)
                pygame.draw.rect(screen, theme.CYAN if i % 3 else theme.AMBER,
                                 (x, y + 10 - h, 16, h))
        if self.t > 2.2:
            a = int(180 + 75 * math.sin(self.t * 6))
            theme.draw_text(screen, "PRESS ANY KEY", 16, (cx, cy + 150),
                            (*theme.TEXT, a), anchor="center", mono=True,
                            spacing=2)


class MainMenu:
    def __init__(self, app):
        self.app = app
        self.bg = MenuBackground()
        self.t = 0.0
        cx = S.SCREEN_WIDTH // 2
        self.buttons = [
            theme.Button((cx - 150, 320, 300, 52), "DEPLOY", size=28,
                         sub="SELECT THEATRE + LOADOUT", key=pygame.K_RETURN,
                         accent=theme.CYAN),
            theme.Button((cx - 150, 392, 300, 46), "SETTINGS", size=22,
                         key=pygame.K_s, accent=theme.AMBER),
            theme.Button((cx - 150, 450, 300, 46), "QUIT", size=22,
                         key=pygame.K_q, accent=theme.RED),
        ]
        self.sel = 0

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_DOWN:
                self.sel = (self.sel + 1) % len(self.buttons)
                self.app.sfx.play("ui_hover")
            elif ev.key == pygame.K_UP:
                self.sel = (self.sel - 1) % len(self.buttons)
                self.app.sfx.play("ui_hover")
            elif ev.key == pygame.K_RETURN:
                self._activate(self.sel)
        for i, b in enumerate(self.buttons):
            if b.handle_event(ev, self.app.sfx):
                self._activate(i)
        return False

    def _activate(self, i):
        if i == 0:
            self.app.set_state("mapselect")
        elif i == 1:
            self.app.set_state("settings", back="menu")
        elif i == 2:
            self.app.quit()

    def update(self, dt):
        self.t += dt
        self.bg.update(dt)
        for i, b in enumerate(self.buttons):
            b.hover = max(b.hover, 0.9 if i == self.sel else 0.0)
            b.update(dt)

    def draw(self, screen):
        self.bg.draw(screen)
        cx = S.SCREEN_WIDTH // 2
        # title
        theme.draw_text(screen, "OPERATION", 34, (cx, 96), theme.TEXT_DIM,
                        anchor="center", spacing=14)
        theme.draw_text(screen, "CROSSFIRE", 84, (cx, 132), theme.CYAN,
                        anchor="center", spacing=10, glow=True)
        theme.draw_text(screen, "v" + S.GAME_VERSION + " — NEXT LEVEL", 17,
                        (cx, 240), theme.AMBER, anchor="center", spacing=4)
        # best score plaque
        pw = 260
        panel = theme.panel(pw, 56, base=theme.BG_PANEL)
        screen.blit(panel, (cx - pw // 2, 262))
        theme.draw_text(screen, "BEST SCORE", 13, (cx, 274), theme.TEXT_DIM,
                        anchor="center", spacing=2, mono=True)
        theme.draw_text(screen, f"{self.app.save.best_score:,}", 24,
                        (cx, 290), theme.TEXT, anchor="center", mono=True)
        if self.app.save.best_wave > 0:
            theme.draw_text(screen, f"FURTHEST: WAVE {self.app.save.best_wave}",
                            13, (cx, 312), theme.TEXT_FAINT, anchor="center",
                            mono=True)
        for i, b in enumerate(self.buttons):
            b.draw(screen, mouse_pos=None)
        # footer
        theme.draw_text(screen, "[W/S] NAVIGATE   [ENTER] CONFIRM", 14,
                        (cx, S.SCREEN_HEIGHT - 34), theme.TEXT_FAINT,
                        anchor="center", mono=True)
        theme.draw_text(screen, "ALL AUDIO SYNTHESIZED IN-ENGINE — NO ASSETS",
                        12, (cx, S.SCREEN_HEIGHT - 16), theme.TEXT_FAINT,
                        anchor="center", mono=True)


class MapSelect:
    def __init__(self, app):
        self.app = app
        self.bg = MenuBackground()
        self.maps = app.maps
        self.sel = 0
        self.t = 0.0
        self.armory_sel = 0
        card_w, card_h = 224, 300
        gap = 14
        total = card_w * 5 + gap * 4
        x0 = (S.SCREEN_WIDTH - total) // 2
        self.cards = [pygame.Rect(x0 + i * (card_w + gap), 120, card_w, card_h)
                      for i in range(5)]
        self.deploy_btn = theme.Button(
            (S.SCREEN_WIDTH // 2 - 110, 600, 220, 48), "DEPLOY",
            size=24, key=pygame.K_RETURN, accent=theme.GREEN)
        self.back_btn = theme.Button(
            (20, S.SCREEN_HEIGHT - 60, 140, 40), "BACK", size=18,
            key=pygame.K_ESCAPE, accent=theme.AMBER)
        self.armory_rects = []

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_LEFT:
                self.sel = (self.sel - 1) % len(self.maps)
                self.app.sfx.play("ui_hover")
            elif ev.key == pygame.K_RIGHT:
                self.sel = (self.sel + 1) % len(self.maps)
                self.app.sfx.play("ui_hover")
        for i, r in enumerate(self.cards):
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if r.collidepoint(ev.pos):
                    self.sel = i
                    self.app.sfx.play("ui_hover")
        for i, r in enumerate(self.armory_rects):
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if r.collidepoint(ev.pos):
                    self.armory_sel = i
                    self.app.sfx.play("ui_confirm")
        if self.deploy_btn.handle_event(ev, self.app.sfx):
            self.app.start_mission(self.maps[self.sel]["key"])
            return True
        if self.back_btn.handle_event(ev, self.app.sfx):
            self.app.set_state("menu")
            return True
        return False

    def update(self, dt):
        self.t += dt
        self.bg.update(dt)
        self.deploy_btn.update(dt)
        self.back_btn.update(dt)
        # armory: list unlocked weapons; selection clamps
        unlocked = self.app.save.unlocked_weapons()
        self.armory_sel = max(0, min(self.armory_sel, len(unlocked) - 1))

    def draw(self, screen):
        self.bg.draw(screen)
        theme.draw_text(screen, "SELECT THEATRE", 40, (S.SCREEN_WIDTH // 2, 44),
                        theme.TEXT, anchor="center", spacing=8)
        theme.draw_text(screen, "[A/D] SWITCH THEATRE  —  [ENTER] DEPLOY",
                        14, (S.SCREEN_WIDTH // 2, 84), theme.TEXT_FAINT,
                        anchor="center", mono=True)
        # map cards
        for i, m in enumerate(self.maps):
            r = self.cards[i]
            selected = i == self.sel
            panel = theme.panel(r.w, r.h, base=theme.BG_PANEL,
                                edge=theme.CYAN if selected else theme.EDGE)
            screen.blit(panel, r.topleft)
            # thumbnail (minimap scaled)
            mm = m.get("_thumb")
            if mm is None:
                from .world import World
                mm = World(m).minimap
                m["_thumb"] = mm
            thumb = pygame.transform.smoothscale(
                mm, (r.w - 20, int((r.w - 20) * mm.get_height() / mm.get_width())))
            screen.blit(thumb, (r.x + 10, r.y + 10))
            pygame.draw.rect(screen, theme.EDGE, (r.x + 10, r.y + 10,
                                                  thumb.get_width(),
                                                  thumb.get_height()), 1)
            theme.draw_text(screen, m["name"], 20, (r.centerx, r.y + 14 +
                                                    thumb.get_height() + 10),
                            theme.CYAN if selected else theme.TEXT,
                            anchor="center", spacing=3)
            # difficulty pips
            for d in range(5):
                col = theme.RED if d < m["difficulty"] else theme.BG_PANEL_3
                pygame.draw.rect(screen, col,
                                 (r.x + 40 + d * 30, r.y + 42 +
                                  thumb.get_height(), 24, 6))
            # locked indicator
            if m["difficulty"] > self.app.save.best_wave // 2 + 1:
                theme.draw_text(screen, "RECOMMENDED: WAVE " +
                                str(max(2, (m["difficulty"] - 1) * 2)),
                                11, (r.centerx, r.bottom - 46),
                                theme.TEXT_FAINT, anchor="center", mono=True)
        # details panel
        m = self.maps[self.sel]
        dp = theme.panel(760, 108, base=theme.BG_PANEL)
        screen.blit(dp, (S.SCREEN_WIDTH // 2 - 380, 452))
        theme.draw_text(screen, m["codename"], 18, (S.SCREEN_WIDTH // 2 - 360,
                                                    464), theme.AMBER,
                        spacing=3)
        theme.draw_text(screen, m["desc"].replace("\n", "  "), 15,
                        (S.SCREEN_WIDTH // 2 - 360, 492), theme.TEXT_DIM,
                        mono=True)
        theme.draw_text(screen, "FIELD TIP: " + m["tip"].replace("\n", " "),
                        14, (S.SCREEN_WIDTH // 2 - 360, 524), theme.CYAN,
                        mono=True)
        # armory strip
        self._draw_armory(screen)
        self.deploy_btn.draw(screen)
        self.back_btn.draw(screen)
        self._draw_footer(screen)

    def _draw_armory(self, screen):
        unlocked = self.app.save.unlocked_weapons()
        x0 = 20
        y0 = 570
        theme.draw_text(screen, "ARMORY", 15, (x0, y0 - 20), theme.AMBER,
                        spacing=3)
        self.armory_rects = []
        for i, key in enumerate(unlocked):
            d = weapons.WEAPONS[key]
            r = pygame.Rect(x0 + i * 128, y0, 120, 52)
            self.armory_rects.append(r)
            sel = i == self.armory_sel
            col = theme.CYAN if sel else theme.EDGE
            pygame.draw.rect(screen, theme.BG_PANEL_2 if sel else theme.BG_PANEL,
                             r, border_radius=4)
            pygame.draw.rect(screen, col, r, 1 if not sel else 2, border_radius=4)
            theme.draw_text(screen, d["name"].split()[0], 15, (r.centerx,
                                                               r.y + 10),
                            theme.TEXT if sel else theme.TEXT_DIM,
                            anchor="center", spacing=1)
            theme.draw_text(screen, d["slot"].upper(), 11, (r.centerx, r.y + 30),
                            theme.TEXT_FAINT, anchor="center", mono=True)
            if sel:
                pygame.draw.line(screen, theme.CYAN, (r.x + 6, r.bottom - 3),
                                 (r.right - 6, r.bottom - 3), 2)
        # lock display for locked weapons
        locked = [k for k in weapons.WEAPONS if k not in unlocked]
        for i, key in enumerate(locked):
            d = weapons.WEAPONS[key]
            r = pygame.Rect(x0 + (len(unlocked) + i) * 128, y0, 120, 52)
            pygame.draw.rect(screen, (14, 17, 22), r, border_radius=4)
            pygame.draw.rect(screen, theme.TEXT_FAINT, r, 1, border_radius=4)
            theme.draw_text(screen, "LOCKED", 13, (r.centerx, r.y + 10),
                            theme.TEXT_FAINT, anchor="center", spacing=1)
            theme.draw_text(screen, f"{d['unlock']:,} PTS", 11,
                            (r.centerx, r.y + 30), theme.TEXT_FAINT,
                            anchor="center", mono=True)

    def _draw_footer(self, screen):
        theme.draw_text(screen, "WAVE PROGRESSION:  CLEAR 10 WAVES — BOSS AT 5 AND 10",
                        13, (S.SCREEN_WIDTH // 2, S.SCREEN_HEIGHT - 24),
                        theme.TEXT_FAINT, anchor="center", mono=True)


class Briefing:
    def __init__(self, app, mapdef, loadout):
        self.app = app
        self.mapdef = mapdef
        self.loadout = loadout
        self.t = 0.0
        self.lines = [
            ("OPERATION", theme.TEXT_DIM, 22),
            (mapdef["codename"], theme.AMBER, 34),
            ("", theme.TEXT, 0),
            ("SITUATION", theme.CYAN, 18),
            (mapdef["desc"].replace("\n", " "), theme.TEXT_DIM, 16),
            ("", theme.TEXT, 0),
            ("FIELD TIP", theme.CYAN, 18),
            (mapdef["tip"].replace("\n", " "), theme.TEXT, 16),
            ("", theme.TEXT, 0),
            ("OBJECTIVE", theme.CYAN, 18),
            ("SURVIVE 10 WAVES. ELIMINATE THE COMMAND UNIT AT WAVE 10.",
             theme.TEXT, 16),
        ]
        self.skip = False

    def handle_event(self, ev):
        if ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            if self.t > 0.4:
                self.app.set_state("game", mapdef=self.mapdef,
                                   loadout=self.loadout)
        return False

    def update(self, dt):
        self.t += dt

    def draw(self, screen):
        bg = MenuBackground()
        bg.draw(screen)
        cx = S.SCREEN_WIDTH // 2
        theme.draw_text(screen, "MISSION BRIEFING", 30, (cx, 60), theme.TEXT,
                        anchor="center", spacing=8)
        pw, ph = 640, 400
        panel = theme.panel(pw, ph, base=theme.BG_PANEL)
        screen.blit(panel, (cx - pw // 2, 120))
        # typewriter
        chars = int(self.t * 46)
        y = 150
        total = 0
        for text, col, size in self.lines:
            if not text:
                y += 14
                continue
            if chars - total <= 0:
                break
            shown = text[:chars - total]
            theme.draw_text(screen, shown, size, (cx - pw // 2 + 36, y), col,
                            spacing=2 if size >= 22 else 0)
            total += len(text)
            y += size + 16
        # loadout
        theme.draw_text(screen, "LOADOUT", 18, (cx - pw // 2 + 36, 430),
                        theme.CYAN, spacing=3)
        for i, key in enumerate(self.loadout):
            d = weapons.WEAPONS[key]
            theme.draw_text(screen, "  " + d["name"] + "  —  " + d["desc"], 15,
                            (cx - pw // 2 + 36, 462 + i * 28), theme.TEXT_DIM,
                            mono=True)
        if self.t > 0.4:
            a = 160 + int(90 * math.sin(self.t * 5))
            theme.draw_text(screen, "CLICK OR PRESS ANY KEY TO DEPLOY",
                            17, (cx, 590), (*theme.CYAN, a), anchor="center",
                            mono=True, spacing=3)


class SettingsScreen:
    def __init__(self, app, back="menu"):
        self.app = app
        self.back = back
        self.sliders = []
        self.toggles = []
        self.rects = {}
        x0, y0 = S.SCREEN_WIDTH // 2 - 260, 190
        self.sliders.append(theme.Slider(
            (x0, y0, 520, 18), app.save.master_volume, label="MASTER VOLUME"))
        self.sliders.append(theme.Slider(
            (x0, y0 + 64, 520, 18), app.save.sfx_volume, label="SFX VOLUME"))
        self.sliders.append(theme.Slider(
            (x0, y0 + 128, 520, 18), app.save.music_volume, label="MUSIC VOLUME"))
        self.toggles = [
            ("screen_shake", "SCREEN SHAKE", app.save.screen_shake),
            ("particles_quality", "PARTICLE EFFECTS", app.save.particles_quality),
            ("lighting", "DYNAMIC LIGHTING", app.save.lighting),
            ("show_fps", "SHOW FPS", app.save.show_fps),
        ]
        self.back_btn = theme.Button((x0 + 120, 560, 280, 46), "BACK",
                                     size=22, key=pygame.K_ESCAPE,
                                     accent=theme.CYAN)

    def handle_event(self, ev):
        changed = False
        for sl in self.sliders:
            if sl.handle_event(ev, self.app.sfx):
                changed = True
        if changed:
            self._apply()
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for attr, label, _ in self.toggles:
                r = self.rects.get(attr)
                if r and r.collidepoint(ev.pos):
                    setattr(self.app.save, attr,
                            not getattr(self.app.save, attr))
                    self._apply()
                    self.app.sfx.play("ui_confirm")
        if self.back_btn.handle_event(ev, self.app.sfx):
            self.app.save.save()
            self.app.set_state(self.back)
            return True
        return False

    def _apply(self):
        s = self.app.save
        s.master_volume = self.sliders[0].value
        s.sfx_volume = self.sliders[1].value
        s.music_volume = self.sliders[2].value
        self.app.apply_settings()

    def update(self, dt):
        self.back_btn.update(dt)

    def draw(self, screen):
        bg = MenuBackground()
        bg.draw(screen)
        theme.draw_text(screen, "SETTINGS", 40, (S.SCREEN_WIDTH // 2, 80),
                        theme.TEXT, anchor="center", spacing=10)
        for sl in self.sliders:
            sl.draw(screen)
        self.rects = {}
        y0 = 396
        for i, (attr, label, val) in enumerate(self.toggles):
            y = y0 + i * 52
            r = theme.draw_checkbox(screen, (S.SCREEN_WIDTH // 2 - 260, y, 500,
                                             26), val, label)
            self.rects[attr] = r
        self.back_btn.draw(screen)
        theme.draw_text(screen, "SETTINGS SAVE AUTOMATICALLY", 13,
                        (S.SCREEN_WIDTH // 2, 630), theme.TEXT_FAINT,
                        anchor="center", mono=True)


class PauseScreen:
    def __init__(self, app):
        self.app = app
        self.buttons = [
            theme.Button((S.SCREEN_WIDTH // 2 - 130, 250, 260, 46), "RESUME",
                         size=22, key=pygame.K_ESCAPE, accent=theme.CYAN),
            theme.Button((S.SCREEN_WIDTH // 2 - 130, 312, 260, 46),
                         "RESTART MISSION", size=22, key=pygame.K_r,
                         accent=theme.AMBER),
            theme.Button((S.SCREEN_WIDTH // 2 - 130, 374, 260, 46), "SETTINGS",
                         size=22, key=pygame.K_s, accent=theme.AMBER),
            theme.Button((S.SCREEN_WIDTH // 2 - 130, 436, 260, 46),
                         "ABANDON MISSION", size=22, key=pygame.K_m,
                         accent=theme.RED),
        ]

    def handle_event(self, ev):
        for i, b in enumerate(self.buttons):
            if b.handle_event(ev, self.app.sfx):
                if i == 0:
                    self.app.set_state("game", resume=True)
                elif i == 1:
                    self.app.start_mission(self.app.level.mapdef["key"],
                                           keep_loadout=True)
                elif i == 2:
                    self.app.set_state("settings", back="pause")
                elif i == 3:
                    self.app.set_state("menu")
                return True
        return False

    def update(self, dt):
        for b in self.buttons:
            b.update(dt)

    def draw(self, screen):
        if self.app.level is not None:
            self.app._draw_game_frame()
        dim = pygame.Surface((S.SCREEN_WIDTH, S.SCREEN_HEIGHT))
        dim.fill((4, 6, 9))
        dim.set_alpha(215)
        screen.blit(dim, (0, 0))
        theme.draw_text(screen, "PAUSED", 56, (S.SCREEN_WIDTH // 2, 130),
                        theme.CYAN, anchor="center", spacing=12, glow=True)
        for b in self.buttons:
            b.draw(screen)
        # controls reference
        y0 = 520
        theme.draw_text(screen, "CONTROLS", 15, (S.SCREEN_WIDTH // 2, y0),
                        theme.TEXT_DIM, anchor="center", spacing=4)
        controls = [
            ("WASD", "MOVE"), ("MOUSE", "AIM"), ("LMB", "FIRE"),
            ("SHIFT", "SPRINT"), ("SPACE", "DODGE"), ("R", "RELOAD"),
            ("Q", "MEDKIT"), ("1/2/3", "WEAPONS"), ("E", "INTERACT"),
        ]
        for i, (k, v) in enumerate(controls):
            x = S.SCREEN_WIDTH // 2 - 330 + (i % 5) * 132
            y = y0 + 24 + (i // 5) * 24
            theme.key_hint(screen, k, v, (x, y))


# ---------------------------------------------------------------------------
# Screen registry
# ---------------------------------------------------------------------------
class ScreenManager:
    """Holds screens; app routes events/updates/draws to the active one."""

    def __init__(self, app):
        self.app = app
        self.screens = {}
        self.active = "splash"
        self.fade = 0.0
        self.fade_dir = 0        # 0 none, 1 fading out, -1 fading in
        self.pending = None
        self.pending_kw = {}

    def set_state(self, name, **kw):
        self.pending = name
        self.pending_kw = kw
        self.fade_dir = 1
        self.fade = 0.0

    def update(self, dt):
        if self.fade_dir == 1:
            self.fade += dt * 4.0
            if self.fade >= 1.0:
                self.fade = 1.0
                self._commit()
                self.fade_dir = -1
        elif self.fade_dir == -1:
            self.fade -= dt * 4.0
            if self.fade <= 0.0:
                self.fade = 0.0
                self.fade_dir = 0
        scr = self._current()
        if scr:
            scr.update(dt)

    def _commit(self):
        name = self.pending
        kw = self.pending_kw
        self.pending = None
        self.pending_kw = {}
        self.active = name
        self.app.on_state_changed(name, **kw)

    def _current(self):
        return self.app.screen_instances.get(self.active)

    def handle_event(self, ev):
        scr = self._current()
        if scr and self.fade_dir == 0:
            scr.handle_event(ev)

    def draw(self, screen):
        scr = self._current()
        if scr:
            scr.draw(screen)
        if self.fade > 0:
            ov = pygame.Surface((S.SCREEN_WIDTH, S.SCREEN_HEIGHT))
            ov.fill((3, 5, 8))
            ov.set_alpha(int(255 * self.fade))
            screen.blit(ov, (0, 0))
