#!/usr/bin/env python3
"""
tools/gif.py — capture a short gameplay GIF of the v2.0 build.

    python3 tools/gif.py [out.gif]
"""
from __future__ import annotations

import os
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402
from PIL import Image  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.app import App  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "preview_v2_gameplay.gif"
FRAMES = 90
STEP = 4  # capture every 4th frame


def main():
    app = App()
    app.pending_loadout = ["rifle", "pistol"]
    app._enter_game(next(m for m in app.maps if m["key"] == "volcanic"))
    app.screens.active = "game"
    lvl = app.level
    lvl.player.health = 100
    lvl.player.armor = 100
    lvl.player.add_weapon("shotgun")
    # a lively fight: mixed hostiles closing in
    for i in range(9):
        import math
        a = i * 0.7
        lvl.spawn_enemy("grunt", lvl.player.x + math.cos(a) * 340,
                        lvl.player.y + math.sin(a) * 340)
    lvl.spawn_enemy("shooter", lvl.player.x + 400, lvl.player.y)
    lvl.spawn_enemy("runner", lvl.player.x - 380, lvl.player.y + 60)

    held = False
    shots = []
    for i in range(FRAMES * STEP):
        # aim at nearest enemy, fire in bursts
        if lvl.enemies:
            tgt = min(lvl.enemies, key=lambda e: (e.x - lvl.player.x) ** 2 +
                      (e.y - lvl.player.y) ** 2)
            ox, oy = lvl.camera.offset
            aim = (int(tgt.x + ox), int(tgt.y + oy))
        else:
            aim = (640, 360)
        pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION, pos=aim))
        if not held and i % 20 == 0:
            pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN,
                                                 button=1, pos=aim))
            held = True
        elif held and i % 20 == 16:
            pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP,
                                                 button=1, pos=aim))
            held = False
        app._handle_events()
        app._update(1 / 60)
        app._draw()
        if i % STEP == 0:
            shots.append(pygame.image.tostring(app.screen, "RGB"))
    w, h = app.screen.get_size()
    frames = [Image.frombytes("RGB", (w, h), f) for f in shots]
    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=100,
                   loop=0, optimize=True)
    print("saved", OUT, f"({len(frames)} frames)")


if __name__ == "__main__":
    main()
