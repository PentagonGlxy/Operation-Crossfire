"""
settings.py
===========
Compatibility shim — the real configuration lives in game/settings.py.
Importing `settings` from the project root still works and yields the exact
same constants (the package module is the single source of truth).
"""
from game.settings import *  # noqa: F401,F403
