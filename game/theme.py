"""
theme.py — OPERATION CROSSFIRE v2.0 design language.

All UI drawing helpers: palette, fonts (DejaVu with a pixelated "tactical
terminal" stylization), panels with cut corners, buttons, sliders, and
scanline overlays. Everything is drawn procedurally — zero image assets.
"""
from __future__ import annotations

import os
import pygame

# ---------------------------------------------------------------------------
# Palette — tactical HUD
# ---------------------------------------------------------------------------
BG_DEEP      = (8, 12, 17)
BG_PANEL     = (15, 22, 30)
BG_PANEL_2   = (22, 32, 43)
BG_PANEL_3   = (30, 44, 58)
EDGE         = (46, 64, 82)
EDGE_BRIGHT  = (84, 112, 138)
TEXT         = (232, 241, 244)
TEXT_DIM     = (122, 139, 152)
TEXT_FAINT   = (72, 88, 100)

CYAN         = (53, 224, 255)
CYAN_DIM     = (22, 120, 150)
AMBER        = (255, 181, 69)
AMBER_DIM    = (150, 100, 40)
RED          = (255, 70, 85)
RED_DIM      = (130, 36, 46)
GREEN        = (125, 255, 154)
GREEN_DIM    = (48, 120, 70)
PURPLE       = (178, 120, 255)
PURPLE_DIM   = (90, 60, 140)

ACCENT = CYAN
WARN   = AMBER
DANGER = RED

# ---------------------------------------------------------------------------
# Fonts
# ---------------------------------------------------------------------------
_FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "assets", "fonts")
_FALLBACK_CANDIDATES = [
    os.path.join("/usr/share/fonts/truetype/dejavu", "DejaVuSans-Bold.ttf"),
    os.path.join("/usr/share/fonts/truetype/dejavu", "DejaVuSans.ttf"),
    os.path.join(_FONT_DIR, "Orbitron.ttf"),
    os.path.join(_FONT_DIR, "Rajdhani-Bold.ttf"),
    os.path.join(_FONT_DIR, "VT323-Regular.ttf"),
]
_BOLD_PATH = None
for n in ("Orbitron.ttf", "Rajdhani-Bold.ttf", "VT323-Regular.ttf"):
    p = os.path.join(_FONT_DIR, n)
    if os.path.exists(p):
        _BOLD_PATH = p
        break
if _BOLD_PATH is None:
    for p in _FALLBACK_CANDIDATES:
        if os.path.exists(p):
            _BOLD_PATH = p
            break
_MONO_PATH = next((p for p in (
    os.path.join("/usr/share/fonts/truetype/dejavu", "DejaVuSansMono-Bold.ttf"),
    os.path.join("/usr/share/fonts/truetype/dejavu", "DejaVuSansMono.ttf"),
) if os.path.exists(p)), None) or _BOLD_PATH

_cache: dict = {}


def _font(key: str, size: int) -> pygame.font.Font:
    ck = (key, size)
    if ck not in _cache:
        path = _BOLD_PATH if key in ("bold", "title", "pixel") else _MONO_PATH
        _cache[ck] = pygame.font.Font(path, size)
    return _cache[ck]


def _tracked(text: str, size: int, color, spacing: int) -> pygame.Surface:
    """Render uppercase text with manual letter-spacing (title style)."""
    if not text:
        return pygame.Surface((0, 0), pygame.SRCALPHA)
    font = _font("bold", size)
    total_w = 0
    glyphs = []
    for ch in text.upper():
        surf = font.render(ch, True, color)
        glyphs.append(surf)
        total_w += surf.get_width() + spacing
    total_w -= spacing
    h = max(g.get_height() for g in glyphs)
    out = pygame.Surface((total_w, h), pygame.SRCALPHA)
    x = 0
    for g in glyphs:
        out.blit(g, (x, 0))
        x += g.get_width() + spacing
    return out


def text(text: str, size: int, color=TEXT, *, mono=False, spacing=0,
         bold=False) -> pygame.Surface:
    key = "mono" if mono else ("bold" if bold else "pixel")
    if spacing:
        return _tracked(text, size, color, spacing)
    return _font(key, size).render(text, True, color)


def pixel_text(text: str, size: int, color=TEXT, *, downscale=3) -> pygame.Surface:
    """Render text and pixelate it (nearest-neighbour down/up scale) for a
    chunky arcade look. Small sizes should skip downscale."""
    if size <= 18:
        return _font("bold", size).render(text, True, color)
    s = size // downscale * downscale
    font = _font("bold", s // downscale)
    surf = font.render(text, True, color)
    return pygame.transform.scale(surf, (surf.get_width() * downscale,
                                         surf.get_height() * downscale))


def text_size(txt: str, size: int, *, mono=False, spacing=0) -> tuple:
    if spacing:
        return _tracked(txt, size, TEXT, spacing).get_size()
    return _font("mono" if mono else "bold", size).size(txt)


def draw_text(surf: pygame.Surface, txt: str, size: int, pos, color=TEXT, *,
              mono=False, spacing=0, anchor="topleft", alpha=255,
              shadow=False, glow=False, bold=False):
    img = text(txt, size, color, mono=mono, spacing=spacing, bold=bold)
    if alpha < 255:
        img = img.copy()
        img.set_alpha(alpha)
    r = img.get_rect(**{anchor: pos})
    if shadow:
        sh = text(txt, size, (0, 0, 0), mono=mono, spacing=spacing, bold=bold)
        sh.set_alpha(160)
        surf.blit(sh, (r.x + 2, r.y + 3))
    if glow:
        g = text(txt, size, color, mono=mono, spacing=spacing, bold=bold)
        g.set_alpha(70)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            surf.blit(g, (r.x + dx, r.y + dy))
    surf.blit(img, r)
    return r


def draw_text_pixel(surf, txt: str, size: int, pos, color=TEXT, *,
                    anchor="topleft", shadow=True, glow=False):
    img = pixel_text(txt, size, color)
    r = img.get_rect(**{anchor: pos})
    if shadow:
        sh = pixel_text(txt, size, (0, 0, 0))
        surf.blit(sh, (r.x + 3, r.y + 4))
    if glow:
        g = pixel_text(txt, size, color)
        g.set_alpha(60)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            surf.blit(g, (r.x + dx, r.y + dy))
    surf.blit(img, r)
    return r


def cut_corners(surf: pygame.Surface, amount: int, color) -> None:
    """Clip the four corners of a surface with straight diagonal cuts."""
    w, h = surf.get_size()
    a = min(amount, w // 2, h // 2)
    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    pts = [(a, 0), (w - a, 0), (w, a), (w, h - a),
           (w - a, h), (a, h), (0, h - a), (0, a)]
    pygame.draw.polygon(mask, color, pts)
    surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)


def panel(w: int, h: int, *, base=BG_PANEL, edge=EDGE, corner=10,
          edge_hi=EDGE_BRIGHT) -> pygame.Surface:
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(surf, base, (0, 0, w, h), border_radius=corner)
    cut_corners(surf, corner, (0, 0, 0, 0))
    pygame.draw.rect(surf, edge, (0, 0, w, h), 1, border_radius=corner)
    if edge_hi:
        pygame.draw.line(surf, edge_hi, (corner, 1), (w - corner, 1))
    return surf


def hline(surf, y, x0, x1, color, width=1):
    pygame.draw.line(surf, color, (x0, y), (x1, y), width)


def scanlines(surf: pygame.Surface, alpha=26, step=3) -> None:
    ov = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    for y in range(0, surf.get_height(), step):
        pygame.draw.line(ov, (0, 0, 0, alpha), (0, y), (surf.get_width(), y))
    surf.blit(ov, (0, 0))


# ---------------------------------------------------------------------------
# Buttons
# ---------------------------------------------------------------------------
class Button:
    def __init__(self, rect, label, *, size=26, accent=ACCENT, sub=None,
                 key=None, enabled=True):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.size = size
        self.accent = accent
        self.sub = sub
        self.key = key
        self.enabled = enabled
        self.hover = 0.0
        self.pressed = False

    def handle_event(self, ev, sfx=None) -> bool:
        if not self.enabled:
            return False
        if ev.type == pygame.MOUSEMOTION:
            self.hover = 1.0 if self.rect.collidepoint(ev.pos) else max(0.0, self.hover - 0.3)
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if self.rect.collidepoint(ev.pos):
                self.pressed = True
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            was = self.pressed
            self.pressed = False
            if was and self.rect.collidepoint(ev.pos):
                if sfx:
                    sfx.play("ui_confirm")
                return True
        elif ev.type == pygame.KEYDOWN and self.key is not None:
            if ev.key == self.key:
                if sfx:
                    sfx.play("ui_confirm")
                return True
        return False

    def update(self, dt):
        if not self.enabled:
            self.hover = 0.0

    def draw(self, surf, alpha=255, mouse_pos=None):
        if mouse_pos is not None:
            self.hover = max(self.hover, 0.85 if self.rect.collidepoint(mouse_pos) else 0.0)
        r = self.rect
        col = self.accent if self.enabled else TEXT_FAINT
        base = BG_PANEL_2 if self.enabled else (18, 24, 30)
        fill = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        if self.hover > 0 and self.enabled:
            base = tuple(int(a + (b - a) * self.hover * 0.55)
                         for a, b in zip(base, BG_PANEL_3))
        pygame.draw.rect(fill, base, (0, 0, r.w, r.h), border_radius=8)
        cut_corners(fill, 8, (0, 0, 0, 0))
        if self.pressed and self.enabled:
            fill = fill.copy()
            fill.set_alpha(150)
        surf.blit(fill, r.topleft)
        glow_w = 2 + int(self.hover * 3) if self.enabled else 1
        pygame.draw.rect(surf, tuple(int(c * (0.55 + 0.45 * self.hover))
                                     for c in col), r, glow_w, border_radius=8)
        if self.hover > 0.05 and self.enabled:
            pygame.draw.line(surf, col, (r.x + 8, r.y + 1), (r.right - 8, r.y + 1), 1)
            pygame.draw.line(surf, col, (r.x + 8, r.bottom - 1), (r.right - 8, r.bottom - 1), 1)
        lx = r.centerx
        ly = r.centery - (6 if self.sub else 0)
        draw_text(surf, self.label, self.size, (lx, ly), col if self.enabled else TEXT_FAINT,
                  anchor="center", spacing=2)
        if self.sub:
            draw_text(surf, self.sub, 15, (lx, r.centery + 16), TEXT_DIM,
                      anchor="center", mono=True)


class Slider:
    def __init__(self, rect, value, *, label="", minv=0.0, maxv=1.0,
                 step=0.01, fmt=lambda v: f"{int(v * 100)}%"):
        self.rect = pygame.Rect(rect)
        self.value = value
        self.label = label
        self.minv, self.maxv = minv, maxv
        self.step = step
        self.fmt = fmt
        self.dragging = False

    def handle_event(self, ev, sfx=None) -> bool:
        changed = False
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if self.rect.collidepoint(ev.pos):
                self.dragging = True
                self._set_from_pos(ev.pos[0])
                changed = True
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            self.dragging = False
        elif ev.type == pygame.MOUSEMOTION and self.dragging:
            self._set_from_pos(ev.pos[0])
            changed = True
        return changed

    def _set_from_pos(self, x):
        t = (x - self.rect.x) / max(1, self.rect.w)
        t = max(0.0, min(1.0, t))
        v = self.minv + (self.maxv - self.minv) * t
        v = round(v / self.step) * self.step
        self.value = max(self.minv, min(self.maxv, v))

    def draw(self, surf):
        r = self.rect
        draw_text(surf, self.label, 20, (r.x, r.y - 30), TEXT, spacing=1)
        draw_text(surf, self.fmt(self.value), 18, (r.right, r.y - 30), ACCENT,
                  anchor="topright", mono=True)
        pygame.draw.rect(surf, BG_PANEL_3, r, border_radius=4)
        pygame.draw.rect(surf, EDGE, r, 1, border_radius=4)
        t = (self.value - self.minv) / max(0.001, self.maxv - self.minv)
        fill = pygame.Rect(r.x, r.y, int(r.w * t), r.h)
        if fill.w > 2:
            pygame.draw.rect(surf, CYAN_DIM, fill, border_radius=4)
        kx = r.x + int(r.w * t)
        pygame.draw.circle(surf, CYAN, (kx, r.centery), 8)
        pygame.draw.circle(surf, TEXT, (kx, r.centery), 3)


def draw_checkbox(surf, rect, on, label, accent=ACCENT):
    rect = pygame.Rect(rect)
    draw_text(surf, label, 20, (rect.x, rect.y), TEXT, spacing=1)
    bx = pygame.Rect(rect.right - 34, rect.y, 26, 26)
    pygame.draw.rect(surf, BG_PANEL_3, bx, border_radius=4)
    pygame.draw.rect(surf, EDGE, bx, 1, border_radius=4)
    if on:
        pygame.draw.rect(surf, accent, bx.inflate(-6, -6), border_radius=2)
        pygame.draw.line(surf, BG_DEEP, (bx.x + 6, bx.centery), (bx.x + 11, bx.centery + 5), 2)
        pygame.draw.line(surf, BG_DEEP, (bx.x + 11, bx.centery + 5), (bx.x + 20, bx.centery - 6), 2)
    return bx


def key_hint(surf, key_name, action, pos, size=15):
    draw_text(surf, f"[{key_name}]", size, pos, CYAN, mono=True)
    w = text_size(f"[{key_name}]", size, mono=True)[0]
    draw_text(surf, action, size, (pos[0] + w + 8, pos[1]), TEXT_DIM, mono=True)
