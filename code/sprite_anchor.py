from enum import Enum
from objects import Vec2i


class SpriteAnchor(Enum):
    """
    Offset in projected pixels from an entity's projected cpos to the top-left corner of its sprite, before elevation
    adjustments.
    """
    PLAYER_IDLE = Vec2i(-31, -62)             # Between feet
    PLAYER_WALK = Vec2i(-33, -60)             # Between feet
    ENEMY_IDLE = Vec2i(-88, -160)
    ENEMY_WALK = Vec2i(-73, -151)
    FLOOR_BLOCK = Vec2i(-16, -10)       # Center of the block's top face
    CHEST = Vec2i(-16, -23)             # Middle area of the bottom of the chest
    DEBUG_FLAG = Vec2i(-7, -51)         # Center of flagpole base