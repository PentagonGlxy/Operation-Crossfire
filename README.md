# OPERATION CROSSFIRE — v2.0 "NEXT LEVEL"

A top-down tactical arena shooter rebuilt from the config up: **zero image or
audio assets** — every texture, particle, UI panel and sound effect is
generated procedurally at runtime.

![gameplay](preview_v2_gameplay.gif)

---

## Quick start

```bash
pip install pygame          # Python 3.10+ recommended
python3 main.py
```

| Control | Action |
|---|---|
| `WASD` | Move |
| `Mouse` | Aim |
| `LMB` | Fire |
| `Shift` | Sprint (stamina) |
| `Space` | Dodge roll (i-frames) |
| `R` | Reload |
| `Q` | Use medkit (channeled) |
| `1 / 2 / 3` | Primary / sidearm / heavy |
| `Mouse wheel` | Cycle weapons |
| `Esc` | Pause |
| `F11` | Fullscreen |

## What's new in v2.0 (the redesign)

### Gameplay
- **Six-weapon arsenal** — MK-9 sidearm, Viper-9 SMG, Breacher-12 shotgun,
  Talon-7 AR, Longbow DMR (piercing), Thunder rocket launcher (AoE) — with
  per-weapon recoil kick, spread bloom, reload, tracer color and shell casings.
- **Smarter enemy AI** — six archetypes (grunt, runner, gunner, brute, witch
  sniper, drone) on a full state machine: patrol → investigate → chase →
  attack → search, driven by vision cones with line-of-sight, hearing
  (gunfire noise events!), and grid A\* pathfinding with waypoint
  string-pulling. Elites spawn from wave 1; **BRUTE-X** bosses wave 5,
  **TITAN** (with slam, charge and reinforcement calls) wave 10.
- **Deep player kit** — sprint/stamina, dodge rolls with invulnerability,
  armor that absorbs 60% of damage, channeled medkits, ammo pools
  (light/heavy), weapon pickups and an intermission supply drop.
- **Wave director** — budget-based enemy composition that escalates every
  wave, with combo multiplier scoring (up to x10), boss waves, and a
  victory condition at wave 10.
- **Explosive barrels** with chain reactions, lava hazards that burn everyone,
  water that slows, and a hunt instinct so idle hostiles keep pressure on.

### Game feel (juice)
- Hit-stop on kills, slow-mo on boss deaths and player death
- Camera shake, recoil kick and aim lookahead
- Blood decals, scorch marks, shell casings, muzzle flash, tracers
- Floating damage numbers, hit markers, combo meter, wave banners
- Dynamic lighting: player light, muzzle light, explosion bloom, lava glow
- Fully procedural audio: 37 synthesized SFX + a 4-layer generative music
  engine whose intensity follows the wave
- Low-HP pulse, damage vignette, dodge trails, elite/boss telegraph rings

### UI (complete redesign)
- Boot splash → main menu → theatre select + armory → mission briefing →
  gameplay → pause → debriefing (rank S+/S/A/B/C/D with full stats)
- Tactical design language: cut-corner panels, letter-spaced titles,
  scanlines, signal sweeps, animated menu backdrop
- Map select with live minimap thumbnails, difficulty pips, mission tips
- **Armory meta-progression**: best score unlocks starting weapons
  (SMG 3k / Shotgun 10k / AR 25k / DMR 50k / Launcher 100k)
- Persistent profile (best score, furthest wave, settings) in `data/save.json`
- Full settings screen (master/SFX/music volume, screen shake, particles,
  lighting, FPS counter, fullscreen)

## Theatres (5 procedurally generated maps)

| Theatre | Codename | Difficulty | Flavor |
|---|---|---|---|
| Facility | OP: STEEL GRID | 1 | Corridors, crates, tight angles |
| Harbor | OP: BLACK TIDE | 2 | Open sightlines, water slows |
| Mansion | OP: GILDED CAGE | 3 | Room-to-room furniture combat |
| Urban | OP: GLASS CROSSING | 4 | Street grid, cars as cover |
| Volcanic | OP: MOLTEN CROWN | 5 | Lava rivers, ember storms |

Each map bakes into per-chunk surfaces at load (culled at render), has a
connectivity-guaranteed layout, and ships with its own colour theme, ambient
particles and field tip.

## Project layout

```
main.py                 entry point
settings.py             compatibility shim -> game/settings.py
game/
  settings.py           ALL tunables (single source of truth)
  app.py                application shell + state routing
  screens.py            every menu screen + screen manager
  hud.py                in-mission HUD
  level.py              mission state, damage routing, bullets, barrels
  player.py             operator: movement, kit, weapons
  enemies.py            bestiary + FSM AI + bosses
  weapons.py            arsenal + bullet/explosion simulation
  waves.py              wave director
  pickups.py            loot system
  world.py              tile grid, collision, LOS, chunk baking, minimap
  maps.py               five theatre generators
  pathfinding.py        grid A* with string-pulling
  particles.py          pooled particles, floaters, decals
  camera.py             follow/lookahead/shake camera
  audio.py              procedural SFX bank + generative music engine
  input.py              named-action input mapping
  save.py               persistent profile
  theme.py              UI design language (palette, fonts, widgets)
tools/
  screenshots.py        capture preview PNGs (headless)
  gif.py                capture gameplay GIF (headless)
preview_v2_*.png|gif    generated showcase media
```

## Notes

- All audio and visuals are generated at startup (music layers take ~4s) —
  the boot splash covers this.
- The repo's original `settings.py` v1.0 values are preserved and extended;
  balance the game by editing `game/settings.py` only.
- Screenshots/GIF tools use SDL dummy drivers — they run anywhere.
