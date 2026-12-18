from objects import Vec2i
from enum import Enum
import math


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

    @staticmethod
    def face(direction: Vec2i) -> Facing:
        if direction.x == 0 and direction.y == 0:
            return Facing.S
        else:
            deg = math.degrees(math.atan2(direction.y, direction.x))

            if -22.5 <= deg < 22.5:
                return Facing.SE
            elif 22.5 <= deg < 67.5:
                return Facing.S
            elif 67.5 <= deg < 112.5:
                return Facing.SW
            elif 112.5 <= deg < 157.5:
                return Facing.W
            elif deg >= 157.5 or deg < -157.5:
                return Facing.NW
            elif -67.5 <= deg < -22.5:
                return Facing.E
            elif -112.5 <= deg < -67.5:
                return Facing.NE
            elif -157.5 <= deg < -112.5:
                return Facing.N