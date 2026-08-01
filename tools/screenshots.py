#!/usr/bin/env python3
"""
tools/screenshots.py — capture UI/gameplay preview images of the v2.0 build.

Runs the real game headless (SDL dummy drivers), drives it through menus and
combat, and saves preview frames to the project root. Used to document the
redesign; also handy for regression checks.

    python3 tools/screenshots.py [out_dir]
"""
from __future__ import annotations

import os
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import settings as S  # noqa: E402
from game.app import App  # noqa: E402
from game.pickups import Pickup  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "."


def key(k):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k))
    pygame.event.post(pygame.event.Event(pygame.KEYUP, key=k))


def click(pos):
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=pos))


def run(app, n, fire=False, aim=None, hold=14):
    held = False
    for i in range(n):
        if aim is None:
            a = (640, 360)
        else:
            a = aim
        pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION, pos=a))
        if fire:
            if not held and i % hold == 0:
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=a))
                held = True
            elif held and i % hold == hold - 4:
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=a))
                held = False
        app._handle_events()
        app._update(1 / 60)
        app._draw()


def snap(app, name):
    path = os.path.join(OUT, name)
    pygame.image.save(app.screen, path)
    print("saved", path)


def main():
    app = App()
    run(app, 30)
    # splash
    run(app, 30)
    snap(app, "preview_v2_splash.png")
    # main menu
    key(pygame.K_RETURN)
    run(app, 60)
    snap(app, "preview_v2_menu.png")
    # map select
    key(pygame.K_RETURN)
    run(app, 90)
    snap(app, "preview_v2_mapselect.png")
    # right arrow -> different map, then deploy
    key(pygame.K_RIGHT)
    run(app, 30)
    key(pygame.K_RIGHT)
    run(app, 30)
    key(pygame.K_RETURN)
    run(app, 60)
    snap(app, "preview_v2_briefing.png")
    click((640, 360))
    run(app, 90)
    lvl = app.level
    # equip a spread of weapons, spawn a hot fight for the gameplay shot
    lvl.player.add_weapon("rifle")
    lvl.player.add_weapon("shotgun")
    lvl.player.weapon.switch_t = 0.0
    for _ in range(10):
        a = lvl.rng.uniform(0, 6.283)
        d = lvl.rng.uniform(260, 420)
        lvl.spawn_enemy("grunt", lvl.player.x + math_cos(a) * d,
                        lvl.player.y + math_sin(a) * d)
    lvl.spawn_enemy("shooter", lvl.player.x + 320, lvl.player.y + 140)
    lvl.spawn_enemy("brute", lvl.player.x - 300, lvl.player.y - 120)
    lvl.pickups.append(Pickup("medkit", lvl.player.x + 90, lvl.player.y + 80))
    lvl.pickups.append(Pickup("weapon", lvl.player.x - 100, lvl.player.y + 60,
                              weapon_key="launcher"))
    lvl.player.health = 100
    lvl.player.armor = 100
    # let enemies close in, then fire at the nearest one
    run(app, 60, fire=False)
    snap(app, "preview_v2_facility.png")
    run(app, 240, fire=True)
    snap(app, "preview_v2_combat.png")
    # pause overlay
    key(pygame.K_ESCAPE)
    run(app, 40)
    snap(app, "preview_v2_pause.png")
    key(pygame.K_ESCAPE)
    run(app, 40)
    # volcanic theatre showcase: lava, embers, drone swarm
    app._enter_game(next(m for m in app.maps if m["key"] == "volcanic"))
    lvl = app.level
    lvl.player.health = 100
    lvl.player.armor = 100
    lvl.player.add_weapon("sniper")
    for i in range(8):
        a = i * 0.78
        lvl.spawn_enemy("drone", lvl.player.x + math_cos(a) * 340,
                        lvl.player.y + math_sin(a) * 340)
    run(app, 120, fire=True, aim=(900, 250))
    snap(app, "preview_v2_volcanic.png")
    # die for the game-over screen
    lvl.player.take_damage(9999, 0.0)
    run(app, 160)
    run(app, 160)
    snap(app, "preview_v2_gameover.png")
    # victory screen
    app._enter_game(next(m for m in app.maps if m["key"] == "harbor"))
    lvl = app.level
    lvl.kills = 87
    lvl.score = 128450
    lvl.damage_dealt = 41200
    lvl.hits = 640
    lvl.shots = 1100
    lvl.waves.wave = S.TOTAL_WAVES
    lvl.on_mission_complete()
    run(app, 60)
    app.set_state("victory")
    run(app, 90)
    snap(app, "preview_v2_victory.png")
    app.quit()
    print("done")


def math_cos(a):
    import math
    return math.cos(a)


def math_sin(a):
    import math
    return math.sin(a)


if __name__ == "__main__":
    main()
