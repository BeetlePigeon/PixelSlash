from goal_utils import Goal, GoalMode, set_goal
from skills import Skills
from enum import Enum, auto
from constants import WORLD_UNITS
from objects import Vec2i
from support import tile_center, scale_vec_to_mag, tile_from_cpos
import random


class ThinkChoices(Enum):
    DO_NOTHING = auto()
    WALK_RANDOM = auto()
    RUN_AWAY = auto()
    USE_SKILL = auto()


THINK_CHOICE_WEIGHTS = {
    ThinkChoices.DO_NOTHING: 1,
    ThinkChoices.WALK_RANDOM: 2,
    ThinkChoices.RUN_AWAY: 5,
    ThinkChoices.USE_SKILL: 30,
}


def get_think_choice():
    return random.choices(
        population=list(THINK_CHOICE_WEIGHTS.keys()),
        weights=list(THINK_CHOICE_WEIGHTS.values()),
        k=1,
    )


def create_goal(world, actor, choice):
    if choice == ThinkChoices.DO_NOTHING:
        goal = None

    elif choice == ThinkChoices.WALK_RANDOM:
        curr_tile = tile_from_cpos(world.transform[actor].cpos)
        tile_move = Vec2i(random.randint(1, 10), random.randint(1, 10))
        walk_position = tile_center(tile_move + curr_tile)
        goal = Goal(mode=GoalMode.WALK, target=walk_position)

    elif choice == ThinkChoices.RUN_AWAY:
        curr_position = world.transform[actor].cpos
        player_position = world.transform[world.player].cpos
        flee_distance = WORLD_UNITS * random.randint(8, 20)
        flee_direction = player_position - curr_position
        flee_position = tile_center(tile_from_cpos(scale_vec_to_mag(flee_direction, flee_distance)))
        goal = Goal(mode=GoalMode.WALK, target=flee_position)

    elif choice == ThinkChoices.USE_SKILL:
        skill = random.choice(world.skills[actor])
        goal = Goal(mode=GoalMode.USE_SKILL, target=world.player, skill=skill)

    return goal


def ai_system(world):
    for actor, ai in world.ai.items():
        if world.tick - ai["last_think"] < ai["think_cooldown"]:
            continue

        goal = world.goal.get(actor, None)
        if not goal:
            ai["last_think"] = world.tick
            choice = get_think_choice()[0]
            goal = create_goal(world, actor, choice)
            if goal:
                set_goal(world, actor, goal)