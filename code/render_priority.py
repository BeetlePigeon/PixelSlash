from enum import IntEnum


class RenderPriority(IntEnum):
    """In the event of two entities having identical depth, the entity with higher RenderPriority is drawn on top."""
    FLOOR = 0
    CHEST = 20
    ACTOR = 40