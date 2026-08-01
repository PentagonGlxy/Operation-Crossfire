"""
settings.py
===========
Global configuration constants for OPERATION CROSSFIRE v2.0 — "NEXT LEVEL".

Centralising every tunable value here keeps the rest of the codebase clean and
makes balancing trivial. Nothing in this module imports from the rest of the
project, so it can be loaded extremely early without risk of circular imports.

v1.0 section names/values are preserved; v2.0 sections are appended.
"""

# ---------------------------------------------------------------------------
# Window / display
# ---------------------------------------------------------------------------
GAME_TITLE = "OPERATION CROSSFIRE"
GAME_VERSION = "2.0.0"
GAME_TAGLINE = "NEXT LEVEL"

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
HALF_WIDTH = SCREEN_WIDTH // 2
HALF_HEIGHT = SCREEN_HEIGHT // 2

FPS = 60
VSYNC = True
FULLSCREEN = False

# ---------------------------------------------------------------------------
# World / tiles
# ---------------------------------------------------------------------------
TILE_SIZE = 48           # pixel size of a single square tile
CHUNK_SIZE = 8           # tiles per chunk side (used for culling helpers)
MAP_COLS = 96            # default map width in tiles
MAP_ROWS = 56            # default map height in tiles

# Tile ids
TILE_EMPTY = 0
TILE_WALL = 1
TILE_COVER = 2
TILE_BLOCK = 3           # solid prop (crate / car / rock) baked into map
TILE_WATER = 4
TILE_LAVA = 5

# ---------------------------------------------------------------------------
# Player tuning
# ---------------------------------------------------------------------------
PLAYER_RADIUS = 16
PLAYER_MAX_HEALTH = 100
PLAYER_MAX_ARMOR = 100
PLAYER_BASE_SPEED = 240.0          # pixels / second
PLAYER_SPRINT_MULTIPLIER = 1.55
PLAYER_ACCEL = 2400.0
PLAYER_FRICTION = 1800.0
PLAYER_STAMINA_MAX = 100.0
PLAYER_STAMINA_DRAIN = 28.0        # per second while sprinting
PLAYER_STAMINA_REGEN = 18.0        # per second while not sprinting
PLAYER_DODGE_SPEED = 620.0
PLAYER_DODGE_TIME = 0.22
PLAYER_DODGE_COST = 25.0
PLAYER_INVULN_TIME = 0.9

# v2.0 additions
PLAYER_MEDKIT_MAX = 3              # medkits carried into a mission
PLAYER_MEDKIT_HEAL = 40.0
PLAYER_MEDKIT_TIME = 1.0           # seconds to channel a medkit
PLAYER_ARMOR_ABSORB = 0.6          # fraction of damage absorbed by armor
PLAYER_STARTING_WEAPON = "pistol"  # always available
PLAYER_KNOCKBACK_RESIST = 1.0

# ---------------------------------------------------------------------------
# Enemy tuning
# ---------------------------------------------------------------------------
ENEMY_RADIUS = 15
ENEMY_BASE_SPEED = 130.0
ENEMY_VISION_RANGE = 540.0
ENEMY_VISION_FOV = 110.0           # degrees, full cone
ENEMY_HEARING_RANGE = 320.0
ENEMY_ATTACK_RANGE = 460.0
ENEMY_MELEE_RANGE = 46.0
ENEMY_PATH_RECALC_TIME = 0.6
ENEMY_SEARCH_TIME = 6.0            # seconds spent searching last-known position

# v2.0 additions
ENEMY_MAX_ALIVE = 60               # hard cap on simultaneous enemies
ENEMY_SEPARATION = 26.0            # px, soft push-apart radius
ENEMY_DAMAGE_FLASH = 0.08          # seconds of white flash on hit
ENEMY_KNOCKBACK = 240.0            # knockback impulse on hit
ELITE_CHANCE_BASE = 0.06
ELITE_CHANCE_GROWTH = 0.008        # per wave
ELITE_HP_MULT = 2.6
ELITE_DMG_MULT = 1.5
ELITE_SPEED_MULT = 1.12
ELITE_SCORE_MULT = 3

# ---------------------------------------------------------------------------
# Combat / physics
# ---------------------------------------------------------------------------
BULLET_LIFETIME = 1.6
GRAVITY = 0.0                       # top-down, no gravity
MAX_ENTITIES = 4000
BLOOD_DECALS_MAX = 220
CORPSE_LIFETIME = 18.0

# v2.0 additions
BULLET_SPEED_MULT = 1.0
HITSTOP_KILL_TIME = 0.045          # seconds of freeze on kill
HITSTOP_BIG_HIT_TIME = 0.03
DAMAGE_NUMBER_LIFETIME = 0.9
COMBO_WINDOW = 3.0                 # seconds to keep a combo alive
COMBO_MAX = 10
BARREL_EXPLOSION_RADIUS = 130.0
BARREL_EXPLOSION_DAMAGE = 80.0

# ---------------------------------------------------------------------------
# Camera
# ---------------------------------------------------------------------------
CAMERA_LERP = 0.12                 # smoothing factor (0..1)
CAMERA_LOOKAHEAD = 0.18            # fraction of aim distance to lead
CAMERA_SHAKE_DECAY = 6.0
CAMERA_SHAKE_MAX = 22.0            # v2.0 max pixel shake
CAMERA_ZOOM = 1.0                  # v2.0 render zoom (1.0 = native)

# ---------------------------------------------------------------------------
# Audio
# ---------------------------------------------------------------------------
MASTER_VOLUME = 0.7
SFX_VOLUME = 0.8
MUSIC_VOLUME = 0.4
AUDIO_FREQUENCY = 44100
AUDIO_SIZE = -16
AUDIO_CHANNELS = 2
AUDIO_BUFFER = 512

# v2.0 additions — all audio is synthesized at runtime (no asset files)
MUSIC_BPM_BASE = 118
MUSIC_KEYS = ["A", "C", "D", "E", "G"]   # song keys, one per map mood

# ---------------------------------------------------------------------------
# Gameplay
# ---------------------------------------------------------------------------
STARTING_LIVES = 3
SCORE_PER_KILL = 100
SCORE_PER_WAVE = 500
WAVE_ENEMY_BASE = 5
WAVE_ENEMY_GROWTH = 2
WAVE_INTERMISSION = 6.0
PICKUP_RESPAWN_TIME = 22.0

# v2.0 additions
TOTAL_WAVES = 10                 # mission length; wave 10 is the TITAN boss
WAVE_BUDGET_BASE = 24            # enemy-point budget curve
WAVE_BUDGET_GROWTH = 11          # per wave
BOSS_WAVES = (5, 10)
SCORE_PER_ELITE = 500
SCORE_PER_BOSS = 5000
SCORE_PER_WAVE_BONUS_BASE = 500
SCORE_PER_WAVE_BONUS_GROWTH = 250
ARMOR_PICKUP_VALUE = 50
HEALTH_PICKUP_VALUE = 35
AMMO_LIGHT_PICKUP = 90           # rounds added to light-ammo pool
AMMO_HEAVY_PICKUP = 6            # rockets/grenades added
GEM_SCORE = 25

# Unlock thresholds (best score required) for armory weapons
UNLOCK_PISTOL = 0
UNLOCK_SMG = 3000
UNLOCK_SHOTGUN = 10000
UNLOCK_RIFLE = 25000
UNLOCK_SNIPER = 50000
UNLOCK_LAUNCHER = 100000

# ---------------------------------------------------------------------------
# Performance / quality
# ---------------------------------------------------------------------------
MAX_PARTICLES = 1400
MAX_BULLETS = 400
LIGHTING_ENABLED = True          # dynamic additive light overlay
SCREEN_SHAKE_ENABLED = True
SHOW_HITMARKERS = True
SHOW_DAMAGE_NUMBERS = True

# ---------------------------------------------------------------------------
# Debug switches
# ---------------------------------------------------------------------------
DEBUG = False
SHOW_FPS = True
SHOW_HITBOXES = False
SHOW_PATHS = False
SHOW_VISION = False
GOD_MODE = False

# ---------------------------------------------------------------------------
# Layer / draw ordering helpers
# ---------------------------------------------------------------------------
LAYER_FLOOR = 0
LAYER_DECAL = 1
LAYER_PICKUP = 2
LAYER_CORPSE = 3
LAYER_ENTITY = 4
LAYER_BULLET = 5
LAYER_PARTICLE = 6
LAYER_OVERLAY = 7

# ---------------------------------------------------------------------------
# Save data
# ---------------------------------------------------------------------------
SAVE_PATH = "data/save.json"
