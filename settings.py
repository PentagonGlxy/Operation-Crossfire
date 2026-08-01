"""
settings.py
===========
Global configuration constants for the entire game. Centralising every tunable
value here keeps the rest of the codebase clean and makes balancing trivial.

Nothing in this module imports from the rest of the project, so it can be loaded
extremely early without risk of circular imports.
"""

# ---------------------------------------------------------------------------
# Window / display
# ---------------------------------------------------------------------------
GAME_TITLE = "OPERATION CROSSFIRE"
GAME_VERSION = "1.0.0"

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

# ---------------------------------------------------------------------------
# Combat / physics
# ---------------------------------------------------------------------------
BULLET_LIFETIME = 1.6
GRAVITY = 0.0                       # top-down, no gravity
MAX_ENTITIES = 4000
BLOOD_DECALS_MAX = 220
CORPSE_LIFETIME = 18.0

# ---------------------------------------------------------------------------
# Camera
# ---------------------------------------------------------------------------
CAMERA_LERP = 0.12                 # smoothing factor (0..1)
CAMERA_LOOKAHEAD = 0.18            # fraction of aim distance to lead
CAMERA_SHAKE_DECAY = 6.0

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
