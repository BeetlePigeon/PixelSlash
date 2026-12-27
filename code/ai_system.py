from goal_utils import Goal, GoalMode, set_goal
from skills import try_start_skill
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
    ThinkChoices.USE_SKILL: 0,
}


def get_think_choice():
    return random.choices(
        population=list(THINK_CHOICE_WEIGHTS.keys()),
        weights=list(THINK_CHOICE_WEIGHTS.values()),
        k=1,
    )


def set_ai_goal(world, actor, choice):
    goal = None

    if choice == ThinkChoices.DO_NOTHING:
        pass

    elif choice == ThinkChoices.WALK_RANDOM:
        curr_tile = tile_from_cpos(world.transform[actor].cpos)
        tile_move = Vec2i(random.randint(1, 10), random.randint(1, 10))
        walk_position = tile_center(tile_move + curr_tile)
        goal = Goal(mode=GoalMode.WALK, target=walk_position)

    elif choice == ThinkChoices.RUN_AWAY:
        curr_position = world.transform[actor].cpos
        player_position = world.transform[world.player].cpos
        flee_distance = WORLD_UNITS * random.randint(8, 20)
        flee_direction = curr_position - player_position
        displacement = scale_vec_to_mag(flee_direction, flee_distance)
        flee_position = tile_center(tile_from_cpos(curr_position + displacement))
        goal = Goal(mode=GoalMode.WALK, target=flee_position)

    elif choice == ThinkChoices.USE_SKILL:
        skill = random.choice(world.skills[actor])
        success = try_start_skill(world, actor, skill, target=world.player)
        if not success:
            print(f"Actor {actor} can't use {skill} now.")
        goal = Goal(mode=GoalMode.USE_SKILL, target=world.player, skill=skill)

    if goal:
        set_goal(world, actor, goal)


def ai_system(world):
    for actor, ai in world.ai.items():
        if world.tick - ai["last_think"] < ai["think_cooldown"]:
            continue

        goal = world.goal.get(actor, None)
        if not goal:
            ai["last_think"] = world.tick
            choice = get_think_choice()[0]
            set_ai_goal(world, actor, choice)