"""
app.py — application shell: pygame init, state routing, the mission
lifecycle (map -> briefing -> level -> outcome), settings application,
and the main loop.
"""
from __future__ import annotations

import os

import pygame

from . import settings as S
from . import theme
from . import weapons
from .audio import SfxBank, MusicEngine
from .hud import HUD
from .input import InputManager
from .level import Level
from .maps import build_maps
from .save import Save
from .screens import (SplashScreen, MainMenu, MapSelect, Briefing,
                      SettingsScreen, PauseScreen, StatsScreen,
                      ScreenManager)


class App:
    def __init__(self):
        os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
        pygame.init()
        pygame.mixer.pre_init(S.AUDIO_FREQUENCY, S.AUDIO_SIZE,
                              S.AUDIO_CHANNELS, S.AUDIO_BUFFER)
        pygame.mixer.init()
        flags = 0
        if S.FULLSCREEN:
            flags |= pygame.FULLSCREEN
        self.screen = pygame.display.set_mode((S.SCREEN_WIDTH, S.SCREEN_HEIGHT),
                                              flags)
        pygame.display.set_caption(S.GAME_TITLE + "  v" + S.GAME_VERSION)
        self.clock = pygame.time.Clock()
        self.running = True

        self.save = Save()
        self.sfx = SfxBank()
        self.music = MusicEngine(self.sfx, root_midi=45)
        self.maps = build_maps()
        self.input = InputManager()
        self.hud = HUD()
        self.level = None
        self.fps = 0.0
        self.fps_t = 0.0
        self.frame_count = 0
        self.pending_loadout = ["pistol"]
        self._end_sent = False

        self.screen_instances = {}
        self.screens = ScreenManager(self)
        self.screen_instances["splash"] = SplashScreen(self)
        self.screen_instances["menu"] = MainMenu(self)
        self.screen_instances["mapselect"] = MapSelect(self)
        self.screen_instances["settings"] = SettingsScreen(self)
        self.screen_instances["pause"] = PauseScreen(self)
        self.apply_settings()

    # ------------------------------------------------------------- states
    def set_state(self, name, **kw):
        self.screens.set_state(name, **kw)

    def on_state_changed(self, name, **kw):
        if name == "mapselect":
            self.screen_instances["mapselect"] = MapSelect(self)
        elif name == "settings":
            back = kw.get("back", "menu")
            self.screen_instances["settings"] = SettingsScreen(self, back=back)
        elif name == "briefing":
            mapdef = kw.get("mapdef")
            self.screen_instances["briefing"] = Briefing(self, mapdef,
                                                         self.pending_loadout)
        elif name == "game":
            if kw.get("resume"):
                pass  # keep existing level
            else:
                self._enter_game(kw.get("mapdef"))
        elif name in ("gameover", "victory"):
            self.screen_instances[name] = StatsScreen(self.level, self,
                                                      victory=name == "victory")
        if name != "game":
            pygame.mouse.set_visible(True)
            self.music.set_intensity(0.3 if name == "menu" else 0.2,
                                     immediate=True)

    def start_mission(self, map_key, keep_loadout=False):
        mapdef = next(m for m in self.maps if m["key"] == map_key)
        if not keep_loadout:
            unlocked = self.save.unlocked_weapons()
            sel = self.screen_instances["mapselect"].armory_sel if \
                hasattr(self.screen_instances.get("mapselect"), "armory_sel") \
                else 0
            sel = max(0, min(sel, len(unlocked) - 1))
            start = unlocked[sel] if unlocked else "pistol"
            self.pending_loadout = [start, "pistol"]
        self.set_state("briefing", mapdef=mapdef)

    def _enter_game(self, mapdef):
        self._end_sent = False
        self.level = Level(mapdef, self.sfx, self.save)
        self.level.hud = self.hud
        # loadout: primary/secondary/heavy
        for key in self.pending_loadout:
            self.level.player.add_weapon(key, sfx=None)
        self.level.player.switch_slot(weapons.WEAPONS[
            self.pending_loadout[0]]["slot"])
        self.music.set_intensity(0.1, immediate=True)
        pygame.mouse.set_visible(False)

    # --------------------------------------------------------- settings
    def apply_settings(self):
        s = self.save
        S.SCREEN_SHAKE_ENABLED = s.screen_shake
        S.LIGHTING_ENABLED = s.lighting
        vol = s.master_volume
        pygame.mixer.music.set_volume(vol * s.music_volume)
        # per-sound volumes are set at play time via save values
        self._vol_cache = (vol, s.sfx_volume, s.music_volume)

    def sfx_volume(self):
        return self.save.master_volume * self.save.sfx_volume

    # -------------------------------------------------------------- loop
    def run(self):
        while self.running:
            dt = min(1 / 30, self.clock.tick(S.FPS) / 1000.0)
            self._handle_events()
            self._update(dt)
            self._draw()
            self.input.end_frame()
            self.frame_count += 1

    def _handle_events(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                self.running = False
                continue
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()
                continue
            if self.screens.active == "game" and self.level is not None \
                    and not self.level.over:
                if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                    self.set_state("pause")
                    self.sfx.play("ui_back")
                    continue
                self.input.handle_event(ev)
            else:
                self.screens.handle_event(ev)

    def _update(self, dt):
        self.fps_t += dt
        if self.fps_t >= 0.4:
            self.fps = self.frame_count / max(0.001, self.fps_t)
            self.frame_count = 0
            self.fps_t = 0.0
        # always run the screen manager so fades progress (game has no
        # screen instance, so it is a no-op for pure gameplay)
        self.screens.update(dt)
        if self.screens.active == "game" and self.level is not None:
            lvl = self.level
            lvl.update(dt, self.input)   # also advances the death timer
            if not lvl.over:
                self.music.set_intensity(
                    min(1.0, 0.15 + lvl.waves.wave * 0.085 +
                        (0.25 if lvl.waves.remaining else 0.0)))
                if self.input.pressed("pause"):
                    self.set_state("pause")
            elif lvl.death_t > 2.2 and not self._end_sent:
                self._end_sent = True
                if lvl.victory:
                    self.set_state("victory")
                else:
                    self.set_state("gameover")

    def _draw(self):
        if self.screens.active == "game" and self.level is not None:
            self._draw_game_frame()
            if self.save.show_fps:
                theme.draw_text(self.screen, f"{self.fps:5.1f} FPS", 14,
                                (S.SCREEN_WIDTH - 90, S.SCREEN_HEIGHT - 20),
                                theme.TEXT_FAINT, mono=True)
        else:
            self.screens.draw(self.screen)
        pygame.display.flip()

    def _draw_game_frame(self):
        lvl = self.level
        lvl.draw(self.screen)
        self.hud.draw(self.screen, lvl)
        if lvl.over:
            dim = pygame.Surface((S.SCREEN_WIDTH, S.SCREEN_HEIGHT))
            dim.fill((0, 0, 0))
            dim.set_alpha(int(255 * min(1.0, lvl.death_t * 1.2)))
            self.screen.blit(dim, (0, 0))
            if lvl.victory:
                theme.draw_text(self.screen, "MISSION COMPLETE", 56,
                                (S.SCREEN_WIDTH // 2, S.SCREEN_HEIGHT // 2 - 30),
                                theme.GREEN, anchor="center", spacing=8,
                                glow=True)
            else:
                theme.draw_text(self.screen, "OPERATOR DOWN", 56,
                                (S.SCREEN_WIDTH // 2, S.SCREEN_HEIGHT // 2 - 30),
                                theme.RED, anchor="center", spacing=8,
                                glow=True)
            if lvl.death_t > 1.0:
                theme.draw_text(self.screen, "WAVE " +
                                str(min(lvl.waves.wave, S.TOTAL_WAVES)) +
                                "  —  SCORE " + f"{lvl.score:,}", 22,
                                (S.SCREEN_WIDTH // 2, S.SCREEN_HEIGHT // 2 + 30),
                                theme.TEXT, anchor="center", spacing=2)

    def quit(self):
        self.save.save()
        self.running = False
