from objects import Vec2i
from enum import Enum


class Facing(Enum):
    N = Vec2i(-1, -1)
    NE = Vec2i(0, -1)
    E = Vec2i(1, -1)
    SE = Vec2i(1, 0)
    S = Vec2i(1, 1)
    SW = Vec2i(0, 1)
    W = Vec2i(-1, 1)
    NW = Vec2i(-1, 0)

    @property
    def direction_str(self) -> str:
        return self.name

    @property
    def direction_vec(self) -> Vec2i:
        return self.value