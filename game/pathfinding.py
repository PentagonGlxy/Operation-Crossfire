"""pathfinding.py — grid A* with a node budget, 4-dir with diagonal smoothing."""
from __future__ import annotations

import heapq

from . import settings as S


def find_path(world, sx, sy, tx, ty, max_nodes=3500):
    """A* over walkable tiles. Returns list of (tile_x, tile_y) waypoints or
    [] if no path. Water/lava cost extra so enemies avoid hazards when cheap."""
    if world.solid_at(tx, ty):
        return []
    start = (int(sx), int(sy))
    goal = (int(tx), int(ty))
    if start == goal:
        return []
    open_h = [(0, start)]
    came_from = {}
    g = {start: 0}
    closed = set()
    count = 0
    while open_h:
        f, cur = heapq.heappop(open_h)
        if cur == goal:
            break
        if cur in closed:
            continue
        closed.add(cur)
        count += 1
        if count > max_nodes:
            break
        x, y = cur
        for dx, dy, cost in ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0),
                             (0, -1, 1.0), (1, 1, 1.41), (-1, 1, 1.41),
                             (1, -1, 1.41), (-1, -1, 1.41)):
            nx, ny = x + dx, y + dy
            if not world.walkable(nx, ny):
                continue
            # no corner cutting through walls
            if dx and dy:
                if world.solid_at(x + dx, y) or world.solid_at(x, y + dy):
                    continue
            tile = world.tiles[ny][nx]
            if tile == S.TILE_LAVA:
                cost += 6.0
            elif tile == S.TILE_WATER:
                cost += 1.5
            ng = g[cur] + cost
            if (nx, ny) in g and g[(nx, ny)] <= ng:
                continue
            g[(nx, ny)] = ng
            came_from[(nx, ny)] = cur
            h = abs(nx - goal[0]) + abs(ny - goal[1])
            heapq.heappush(open_h, (ng + h, (nx, ny)))
    if goal not in came_from and goal not in g:
        return []
    # reconstruct
    path = []
    cur = goal
    while cur in came_from:
        path.append(cur)
        cur = came_from[cur]
    path.reverse()
    # string-pull: drop waypoints with line of sight
    if len(path) > 2:
        pulled = [path[0]]
        i = 1
        while i < len(path):
            j = len(path) - 1
            while j > i:
                if world.los_to_tile(world.tile_center(pulled[-1][0], pulled[-1][1])[0],
                                     world.tile_center(pulled[-1][0], pulled[-1][1])[1],
                                     path[j][0], path[j][1]):
                    break
                j -= 1
            pulled.append(path[j])
            i = j + 1
        path = pulled
    return path
