from enum import Enum
from objects import Vec2i


class SpriteAnchor(Enum):
    """
    Offset in projected pixels from an entity's projected cpos to the top-left corner of its sprite, before elevation
    adjustments.
    """
    # Actors
    PLAYER_IDLE = Vec2i(-30, -62)           # Between feet
    PLAYER_WALK = Vec2i(-31, -59)           # Between feet
    SMALL_ENEMY_IDLE = Vec2i(-32, -65)      # Between feet
    SMALL_ENEMY_WALK = Vec2i(-32, -65)      # Between feet
    BIG_ENEMY_IDLE = Vec2i(-63, -69)        # Between feet
    BIG_ENEMY_WALK = Vec2i(-59, -79)        # Between feet

    # Objects
    CHEST = Vec2i(-16, -23)                 # Middle area of the bottom of the chest
    DEBUG_FLAG = Vec2i(-7, -51)             # Center of flagpole base

    # Tiles
    FLOOR_BLOCK = Vec2i(-16, -10)           # Center of the block's top face

    # UI
    DEBUG_MENU_PANEL = Vec2i(320, 240)      # Center of the image