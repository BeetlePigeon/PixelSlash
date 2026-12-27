import math
from enum import Enum
from objects import Vec2i


class Facing(Enum):
    S = Vec2i(1, 1)
    SW = Vec2i(0, 1)
    W = Vec2i(-1, 1)
    NW = Vec2i(-1, 0)
    N = Vec2i(-1, -1)
    NE = Vec2i(0, -1)
    E = Vec2i(1, -1)
    SE = Vec2i(1, 0)

    @property
    def direction_str(self) -> str:
        return self.name.lower()

    @property
    def direction_vec(self) -> Vec2i:
        return self.value


def interpolate_facing_angle(curr: int, new: int) -> int:
    """Steps up to 'step' degrees from the current angle towards the new angle."""
    step = 10

    delta = (new - curr + 180) % 360 - 180
    delta = max(-step, min(step, delta))

    return (curr + delta + 180) % 360 - 180


def vector_to_facing_angle(direction):
    """Converts a direction vector to an angle in degrees."""
    if direction.x == 0 and direction.y == 0:
        return 45   # Visually down/South facing
    else:
        return int(math.degrees(math.atan2(direction.y, direction.x)))


def angle_to_facing_direction(deg):
    """Turns the actor facing_angle into a Facing direction."""
    if -22.5 <= deg < 22.5:
        return Facing.SE
    elif 22.5 <= deg < 67.5:
        return Facing.S
    elif 67.5 <= deg < 112.5:
        return Facing.SW
    elif 112.5 <= deg < 157.5:
        return Facing.W
    elif -67.5 <= deg < -22.5:
        return Facing.E
    elif -112.5 <= deg < -67.5:
        return Facing.NE
    elif -157.5 <= deg < -112.5:
        return Facing.N
    else:  # deg >= 157.5 or deg < -157.5:
        return Facing.NW