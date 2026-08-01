"""input.py — named action mapping: keyboard + mouse, edge-triggered presses."""
from __future__ import annotations

import pygame

_KEYMAP = {
    "up": (pygame.K_w, pygame.K_UP), "down": (pygame.K_s, pygame.K_DOWN),
    "left": (pygame.K_a, pygame.K_LEFT), "right": (pygame.K_d, pygame.K_RIGHT),
    "sprint": (pygame.K_LSHIFT, pygame.K_RSHIFT),
    "dodge": (pygame.K_SPACE,),
    "fire": (pygame.K_LCTRL,),
    "reload": (pygame.K_r,),
    "medkit": (pygame.K_q,),
    "slot1": (pygame.K_1,), "slot2": (pygame.K_2,), "slot3": (pygame.K_3,),
    "pause": (pygame.K_ESCAPE, pygame.K_p),
    "interact": (pygame.K_e, pygame.K_RETURN),
    "wheel_up": (), "wheel_down": (),
}


class InputManager:
    def __init__(self):
        self._down = set()
        self._pressed = set()
        self._released = set()
        self.mouse = (0, 0)
        self.mouse_buttons = set()
        self.wheel = 0.0

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN:
            self._pressed.add(ev.key)
            self._down.add(ev.key)
        elif ev.type == pygame.KEYUP:
            self._released.add(ev.key)
            self._down.discard(ev.key)
        elif ev.type == pygame.MOUSEMOTION:
            self.mouse = ev.pos
        elif ev.type == pygame.MOUSEBUTTONDOWN:
            self.mouse_buttons.add(ev.button)
            if ev.button == 4:
                self.wheel = -1.0
            elif ev.button == 5:
                self.wheel = 1.0
        elif ev.type == pygame.MOUSEBUTTONUP:
            self.mouse_buttons.discard(ev.button)

    def end_frame(self):
        self._pressed.clear()
        self._released.clear()
        self.wheel = 0.0

    # -- queries ------------------------------------------------------------
    def _keys(self, action):
        return _KEYMAP.get(action, ())

    def down(self, action):
        if action == "fire" and 1 in self.mouse_buttons:
            return True
        return any(k in self._down for k in self._keys(action))

    def pressed(self, action):
        if action == "fire" and 1 in self.mouse_buttons:
            return True
        return any(k in self._pressed for k in self._keys(action))

    def released(self, action):
        return any(k in self._released for k in self._keys(action))

    def axis(self, action):
        if action == "move_x":
            return (1.0 if self.down("right") else 0.0) - \
                   (1.0 if self.down("left") else 0.0)
        if action == "move_y":
            return (1.0 if self.down("down") else 0.0) - \
                   (1.0 if self.down("up") else 0.0)
        return 0.0

    def mouse_pos(self):
        return self.mouse

    def mouse_down(self, button=1):
        return button in self.mouse_buttons
