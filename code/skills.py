from dataclasses import dataclass
from action_states import Attack


@dataclass(frozen=True)
class Skill:
    completion_range: int       # Minimum tile range from actor tile to target tile, inclusive.


class Skills:
    ATTACK = Skill(completion_range=3)
    SHOOT = Skill(completion_range=15)


def use_skill(world, actor, skill, target=None):
    world.action_state[actor].request_transition(world, actor, Attack())