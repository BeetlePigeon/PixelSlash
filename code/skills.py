from dataclasses import dataclass


@dataclass(frozen=True)
class Skill:
    completion_range: int       # Minimum tile range from actor tile to target tile, inclusive.


class Skills:
    ATTACK = Skill(completion_range=3)
    SHOOT = Skill(completion_range=15)