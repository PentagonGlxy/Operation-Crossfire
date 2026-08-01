"""
maps.py — the five OPERATION CROSSFIRE theatres, generated procedurally.

Each map is a dict: tile grid (solidity + hazard), deco grid (visual detail),
spawn points, theme colors, ambient flavor and music key. Generators are
seeded so a mission always deploys the same layout.
"""
from __future__ import annotations

import random

from . import settings as S

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _new_grid(cols, rows, fill=0):
    return [[fill for _ in range(cols)] for _ in range(rows)]


def _border(grid, fill=S.TILE_WALL):
    rows = len(grid)
    cols = len(grid[0])
    for x in range(cols):
        grid[0][x] = fill
        grid[rows - 1][x] = fill
    for y in range(rows):
        grid[y][0] = fill
        grid[y][cols - 1] = fill


def _rect(grid, x0, y0, x1, y1, tile):
    for y in range(max(0, y0), min(len(grid), y1)):
        for x in range(max(0, x0), min(len(grid[0]), x1)):
            grid[y][x] = tile


def _box_walls(grid, x0, y0, x1, y1, tile=S.TILE_WALL):
    """Hollow rectangle of walls."""
    for x in range(x0, x1 + 1):
        grid[y0][x] = tile
        grid[y1][x] = tile
    for y in range(y0, y1 + 1):
        grid[y][x0] = tile
        grid[y][x1] = tile


def _door(grid, x, y):
    grid[y][x] = S.TILE_EMPTY


def _connectivity(grid, sx, sy):
    """BFS over walkable tiles; returns set of reachable (x, y)."""
    rows, cols = len(grid), len(grid[0])
    seen = {(sx, sy)}
    stack = [(sx, sy)]
    walk = {S.TILE_EMPTY, S.TILE_WATER, S.TILE_LAVA}
    while stack:
        x, y = stack.pop()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < cols and 0 <= ny < rows and (nx, ny) not in seen:
                if grid[ny][nx] in walk:
                    seen.add((nx, ny))
                    stack.append((nx, ny))
    return seen


def _ensure_connectivity(grid, sx, sy, rng, min_fraction=0.85):
    """Punch doors between disconnected regions until mostly reachable."""
    for _ in range(200):
        reach = _connectivity(grid, sx, sy)
        total = len(reach)
        open_cells = sum(1 for row in grid for t in row
                         if t in (S.TILE_EMPTY, S.TILE_WATER, S.TILE_LAVA))
        if total >= open_cells * min_fraction or open_cells == 0:
            break
        # find a wall adjacent to reached area adjacent to unreached area
        best = None
        for (x, y) in reach:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if not (0 <= nx < len(grid[0]) and 0 <= ny < len(grid)):
                    continue
                if grid[ny][nx] == S.TILE_WALL:
                    for dx2, dy2 in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        mx, my = nx + dx2, ny + dy2
                        if (0 <= mx < len(grid[0]) and 0 <= my < len(grid)
                                and grid[my][mx] in (S.TILE_EMPTY, S.TILE_WATER)
                                and (mx, my) not in reach):
                            best = (nx, ny)
                            break
                if best:
                    break
            if best:
                break
        if best is None:
            break
        grid[best[1]][best[0]] = S.TILE_EMPTY


def _spawn_points(grid, rng, count=8):
    """Pick open tiles far from the center-ish, with open neighbours."""
    rows, cols = len(grid), len(grid[0])
    cx, cy = cols // 2, rows // 2
    cands = []
    for y in range(2, rows - 2):
        for x in range(2, cols - 2):
            if grid[y][x] != S.TILE_EMPTY:
                continue
            open_n = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                         if grid[y + dy][x + dx] == S.TILE_EMPTY)
            if open_n >= 3:
                cands.append((x, y))
    rng.shuffle(cands)
    # distance from map center, ascending = closer to middle
    cands.sort(key=lambda p: ((p[0] - cx) ** 2 + (p[1] - cy) ** 2))
    if count >= 16:
        # enemy spawns: the farthest open tiles
        far = cands[-count:]
        return [(x * S.TILE_SIZE + S.TILE_SIZE // 2, y * S.TILE_SIZE + S.TILE_SIZE // 2)
                for x, y in far]
    # player spawn: central-but-not-dead-center open tile
    near = cands[:max(1, len(cands) // 3)]
    pick = near[len(near) // 2]
    return [(pick[0] * S.TILE_SIZE + S.TILE_SIZE // 2,
             pick[1] * S.TILE_SIZE + S.TILE_SIZE // 2)]


def _deco_grid(cols, rows, fill=0):
    return [[fill for _ in range(cols)] for _ in range(rows)]


def _scatter_deco(grid, deco, rng, tile_types, deco_ids, chance=0.12):
    for y in range(len(grid)):
        for x in range(len(grid[0])):
            if grid[y][x] in tile_types and rng.random() < chance:
                deco[y][x] = rng.choice(deco_ids)


# ---------------------------------------------------------------------------
# Map builders
# ---------------------------------------------------------------------------
def _build_facility(rng):
    cols, rows = S.MAP_COLS, S.MAP_ROWS
    grid = _new_grid(cols, rows)
    deco = _deco_grid(cols, rows)
    _border(grid)
    # industrial corridors: snake of wide halls + side rooms
    # spine halls
    hall_y = rows // 2
    for y in range(hall_y - 2, hall_y + 3):
        for x in range(2, cols - 2):
            if grid[y][x] != S.TILE_WALL or y == 0 or y == rows - 1:
                grid[y][x] = S.TILE_EMPTY
    # cross-corridors connecting the spine to the side rooms
    for hx in (24, 56):
        for y in range(2, rows - 2):
            grid[y][hx] = S.TILE_EMPTY
    # side rooms along the spine
    for rx in range(4, cols - 12, 16):
        for ry, h in ((6, 10), (rows - 16, 10)):
            for y in range(ry, ry + h):
                for x in range(rx, rx + 12):
                    grid[y][x] = S.TILE_EMPTY
            _box_walls(grid, rx, ry, rx + 11, ry + h - 1)
            _door(grid, rx + rng.randint(2, 9), hall_y - 3)
            _door(grid, rx + rng.randint(2, 9), hall_y + 3)
    # crates as cover in halls and rooms
    for _ in range(90):
        x = rng.randint(4, cols - 5)
        y = rng.randint(4, rows - 5)
        if grid[y][x] == S.TILE_EMPTY:
            grid[y][x] = S.TILE_BLOCK
    _scatter_deco(grid, deco, rng, (S.TILE_EMPTY,), (1, 2, 3, 4), 0.07)
    _scatter_deco(grid, deco, rng, (S.TILE_WALL,), (5, 6, 7), 0.1)
    return grid, deco


def _build_harbor(rng):
    cols, rows = S.MAP_COLS, S.MAP_ROWS
    grid = _new_grid(cols, rows, S.TILE_WATER)
    deco = _deco_grid(cols, rows)
    _border(grid)
    # central dock platform
    _rect(grid, 8, 6, cols - 9, rows - 7, S.TILE_EMPTY)
    # pier walkways crossing the water
    for px in (8, cols - 9):
        for y in range(2, rows - 2):
            grid[y][px] = S.TILE_EMPTY
    for py in (6, rows - 7):
        for x in range(2, cols - 2):
            grid[py][x] = S.TILE_EMPTY
    # warehouses on two corners
    for wx, wy in ((4, 4), (cols - 22, rows - 18)):
        for y in range(wy, wy + 12):
            for x in range(wx, wx + 16):
                grid[y][x] = S.TILE_EMPTY
        _box_walls(grid, wx, wy, wx + 15, wy + 11)
        _door(grid, wx + 3, wy + 12)
        _door(grid, wx + 11, wy + 12)
    # container stacks
    for _ in range(26):
        x = rng.randint(10, cols - 11)
        y = rng.randint(8, rows - 9)
        if grid[y][x] == S.TILE_EMPTY and grid[y + 1][x] == S.TILE_EMPTY:
            grid[y][x] = S.TILE_BLOCK
            grid[y + 1][x] = S.TILE_BLOCK
            deco[y][x] = 8
    # crane base blocks
    for _ in range(4):
        x = rng.randint(10, cols - 11)
        y = rng.randint(8, rows - 9)
        if grid[y][x] == S.TILE_EMPTY:
            grid[y][x] = S.TILE_BLOCK
            deco[y][x] = 9
    _scatter_deco(grid, deco, rng, (S.TILE_EMPTY,), (10, 11), 0.05)
    _scatter_deco(grid, deco, rng, (S.TILE_WATER,), (12, 13), 0.3)
    return grid, deco


def _build_mansion(rng):
    cols, rows = S.MAP_COLS, S.MAP_ROWS
    grid = _new_grid(cols, rows)
    deco = _deco_grid(cols, rows)
    _border(grid)
    # big room grid: 3x2 hallways, rooms around
    mid_x, mid_y = cols // 2, rows // 2
    for y in range(mid_y - 2, mid_y + 3):
        for x in range(2, cols - 2):
            grid[y][x] = S.TILE_EMPTY
    for x in range(mid_x - 2, mid_x + 3):
        for y in range(2, rows - 2):
            grid[y][x] = S.TILE_EMPTY
    rooms = []
    for rx in (3, mid_x - 14, mid_x + 11, cols - 16):
        for ry in (3, mid_y - 16, mid_y + 8, rows - 16):
            if 0 < rx < cols - 14 and 0 < ry < rows - 12:
                rooms.append((rx, ry, rx + 13, ry + 11))
    for x0, y0, x1, y1 in rooms:
        _rect(grid, x0, y0, x1, y1, S.TILE_EMPTY)
        _box_walls(grid, x0, y0, x1, y1)
        _door(grid, x0 + rng.randint(2, 11), mid_y)
        _door(grid, mid_x, y0 + rng.randint(2, 9))
    # furniture: sofas / tables as blocks
    for x0, y0, x1, y1 in rooms:
        for _ in range(4):
            x = rng.randint(x0 + 1, x1 - 1)
            y = rng.randint(y0 + 1, y1 - 1)
            if grid[y][x] == S.TILE_EMPTY:
                grid[y][x] = S.TILE_BLOCK
                deco[y][x] = rng.choice((14, 15, 16))
    # garden: potted plants + hedges around border
    for x in range(4, cols - 4, 3):
        if grid[2][x] == S.TILE_EMPTY:
            grid[2][x] = S.TILE_BLOCK
            deco[2][x] = 17
        if grid[rows - 3][x] == S.TILE_EMPTY:
            grid[rows - 3][x] = S.TILE_BLOCK
            deco[rows - 3][x] = 17
    _scatter_deco(grid, deco, rng, (S.TILE_EMPTY,), (18, 19), 0.08)
    return grid, deco


def _build_urban(rng):
    cols, rows = S.MAP_COLS, S.MAP_ROWS
    grid = _new_grid(cols, rows, S.TILE_WALL)
    deco = _deco_grid(cols, rows)
    _border(grid)
    # street grid: horizontal + vertical avenues carved out of the wall mass
    street_x = {6, cols - 7, cols // 3, 2 * cols // 3}
    street_y = {6, rows - 7, rows // 3, 2 * rows // 3}
    for x in street_x:
        for y in range(1, rows - 1):
            grid[y][x] = S.TILE_EMPTY
    for y in street_y:
        for x in range(1, cols - 1):
            grid[y][x] = S.TILE_EMPTY
    # punch doorways where buildings meet streets
    for y in range(2, rows - 2):
        for x in range(2, cols - 2):
            if grid[y][x] != S.TILE_WALL:
                continue
            near_street = (x - 1 in street_x or x + 1 in street_x or
                           y - 1 in street_y or y + 1 in street_y)
            if near_street and rng.random() < 0.28:
                grid[y][x] = S.TILE_EMPTY
    # cars along avenues
    for _ in range(44):
        x = rng.randint(8, cols - 9)
        y = rng.randint(8, rows - 9)
        if grid[y][x] == S.TILE_EMPTY and grid[y][x + 1] == S.TILE_EMPTY:
            grid[y][x] = S.TILE_BLOCK
            grid[y][x + 1] = S.TILE_BLOCK
            deco[y][x] = 20
            deco[y][x + 1] = 20
    _scatter_deco(grid, deco, rng, (S.TILE_EMPTY,), (21, 22), 0.06)
    return grid, deco


def _build_volcanic(rng):
    cols, rows = S.MAP_COLS, S.MAP_ROWS
    grid = _new_grid(cols, rows)
    deco = _deco_grid(cols, rows)
    _border(grid)
    # rocky plateau with lava channels
    _rect(grid, 2, 2, cols - 3, rows - 3, S.TILE_EMPTY)
    for _ in range(14):
        x = rng.randint(4, cols - 8)
        y = rng.randint(4, rows - 8)
        w = rng.randint(5, 12)
        h = rng.randint(5, 12)
        if rng.random() < 0.5:
            # lava pool
            for yy in range(y, y + h):
                for xx in range(x, x + w):
                    if 0 < yy < rows - 1 and 0 < xx < cols - 1:
                        grid[yy][xx] = S.TILE_LAVA
        else:
            # rock mass
            for yy in range(y, y + h):
                for xx in range(x, x + w):
                    if 0 < yy < rows - 1 and 0 < xx < cols - 1:
                        grid[yy][xx] = S.TILE_WALL
    # bridges across lava: thin walkways
    for _ in range(10):
        x = rng.randint(2, cols - 3)
        y = rng.randint(2, rows - 3)
        if grid[y][x] == S.TILE_LAVA:
            for yy in range(max(1, y - 2), min(rows - 1, y + 3)):
                if grid[yy][x] == S.TILE_LAVA:
                    grid[yy][x] = S.TILE_EMPTY
    # obsidian cover
    for _ in range(34):
        x = rng.randint(3, cols - 4)
        y = rng.randint(3, rows - 4)
        if grid[y][x] == S.TILE_EMPTY:
            grid[y][x] = S.TILE_BLOCK
            deco[y][x] = 23
    _scatter_deco(grid, deco, rng, (S.TILE_EMPTY,), (24, 25), 0.07)
    _scatter_deco(grid, deco, rng, (S.TILE_WALL,), (26, 27), 0.1)
    return grid, deco


# ---------------------------------------------------------------------------
# Map catalogue
# ---------------------------------------------------------------------------
def build_maps(seed=1337):
    rng = random.Random(seed)
    maps = []

    g, d = _build_facility(rng)
    maps.append({
        "key": "facility", "name": "FACILITY", "codename": "OP: STEEL GRID",
        "desc": "Abandoned research complex. Tight corridors, heavy cover,\n"
                "zero margin for error. The facility remembers.",
        "difficulty": 1, "tip": "Use corners. The walls here are your best weapon.",
        "tiles": g, "deco": d, "root_midi": 45,
        "ambient": "dust",
        "floor": (56, 66, 74), "floor_alt": (49, 59, 66), "wall": (96, 110, 120),
        "wall_edge": (140, 156, 166), "accent": (53, 224, 255),
    })

    g, d = _build_harbor(rng)
    maps.append({
        "key": "harbor", "name": "HARBOR", "codename": "OP: BLACK TIDE",
        "desc": "Containers, cranes and open water. Long sightlines —\n"
                "keep moving or become shark bait.",
        "difficulty": 2, "tip": "Water slows you down. Fight on dry ground.",
        "tiles": g, "deco": d, "root_midi": 48,
        "ambient": "mist",
        "floor": (70, 76, 82), "floor_alt": (63, 69, 75), "wall": (110, 118, 126),
        "wall_edge": (158, 166, 174), "accent": (125, 255, 154),
    })

    g, d = _build_mansion(rng)
    maps.append({
        "key": "mansion", "name": "MANSION", "codename": "OP: GILDED CAGE",
        "desc": "Somebody rich built a fortress and called it a home.\n"
                "Room to room, furniture to furniture.",
        "difficulty": 3, "tip": "Break sightlines through doorways to reset\ntheir search.",
        "tiles": g, "deco": d, "root_midi": 50,
        "ambient": "dust",
        "floor": (84, 62, 52), "floor_alt": (76, 55, 46), "wall": (128, 100, 86),
        "wall_edge": (176, 146, 128), "accent": (255, 181, 69),
    })

    g, d = _build_urban(rng)
    maps.append({
        "key": "urban", "name": "URBAN", "codename": "OP: GLASS CROSSING",
        "desc": "The city fell overnight. Streets are killing grounds,\n"
                "alleys are graves. Watch the windows.",
        "difficulty": 4, "tip": "Sprint between cars. Their armor is better\nthan yours.",
        "tiles": g, "deco": d, "root_midi": 43,
        "ambient": "embers",
        "floor": (58, 62, 70), "floor_alt": (51, 55, 62), "wall": (98, 104, 114),
        "wall_edge": (146, 152, 162), "accent": (255, 70, 85),
    })

    g, d = _build_volcanic(rng)
    maps.append({
        "key": "volcanic", "name": "VOLCANIC", "codename": "OP: MOLTEN CROWN",
        "desc": "The mountain woke up angry. Lava rivers carve the field —\n"
                "the floor itself is a weapon.",
        "difficulty": 5, "tip": "Lava burns everyone. Lure brutes into it.",
        "tiles": g, "deco": d, "root_midi": 40,
        "ambient": "embers",
        "floor": (62, 48, 44), "floor_alt": (55, 42, 39), "wall": (104, 84, 78),
        "wall_edge": (150, 128, 118), "accent": (255, 120, 40),
    })

    for m in maps:
        m["cols"] = len(m["tiles"][0])
        m["rows"] = len(m["tiles"])
        r = random.Random(m["key"])
        m["spawn"] = _spawn_points(m["tiles"], r)[0]
        m["enemy_spawns"] = _spawn_points(m["tiles"], r, count=16)
        _ensure_connectivity(m["tiles"], m["spawn"][0] // S.TILE_SIZE,
                             m["spawn"][1] // S.TILE_SIZE, r)
    return maps
