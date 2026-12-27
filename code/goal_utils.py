from objects import Vec2i
from support import tile_from_cpos, chebyshev_distance
from enum import Enum, auto


class Goal:
    """
    self.mode: The mode of the actor's goal.
        GoalMode.WALK -> walking to a world position.
        GoalMode.INTERACT -> interact with an object in world.object
        GoalMode.USE_SKILL -> use the chosen skill, target maybe an entity or None depending on the skill
    self.target: The target of the actor's goal.
        self.mode == GoalMode.WALK -> target is a world position.
        self.mode == GoalMode.INTERACT -> target is an object entity.
        self.mode == GoalMode.USE_SKILL -> target may be an object, an actor, or None.
    self.skill: The skill to use for the goal when self.mode == GoalMode.USE_SKILL.
    """
    def __init__(self, mode: GoalMode, target, skill=None):
        self.mode = mode
        self.target = target
        self.skill = skill


class GoalMode(Enum):
    WALK = auto()
    INTERACT = auto()
    USE_SKILL = auto()


def set_goal(world, actor, goal):
    """
    Sets the goal of the actor and gives them fresh navigator state.

    Goals span a period of time and describe what the actor is trying to accomplish in the future.
    An actor can only have one goal at a time.
    Goals do not directly produce waypoints - navigation produces waypoints based on the actor's goal.

    actor: The entity whose goal is being assigned.
    target: Is either a world coordinate corresponding to a tile center or an actor or object.
    mode: Is either GoalMode.WALK, GoalMode.INTERACT or GoalMode.USE_SKILL.
    skill: The skill to be used when mode is set to GoalMode.USE_SKILL.
    """
    world.goal[actor] = goal
    world.navigation[actor].reset()


def in_range_of_goal(world, actor):
    """
    Determines whether the actor is in range of its goal.
    For goal mode 'walk' this means being at the target position.
    For other modes this means being within tile range.
    """
    goal = world.goal[actor]

    if goal.mode == GoalMode.WALK:
        return world.transform[actor].cpos == goal.target
    elif goal.mode in {GoalMode.INTERACT, GoalMode.USE_SKILL}:
        current_tile = tile_from_cpos(world.transform[actor].cpos)
        target_tile = tile_from_cpos(world.transform[goal.target].cpos)
        completion_range = get_goal_completion_range(world, actor)
        if chebyshev_distance(current_tile, target_tile) <= completion_range:
            return True
        else:
            return False


def clear_goal(world, actor):
    """Removes the actor's goal."""
    del world.goal[actor]


def get_goal_completion_range(world, actor) -> int:
    """
    Returns the maximum tile distance the actor can be from the target to initiate the goal action.

    For 'walk' it's 0.
    For 'interact' it's determined by the interactable object.
    For 'use_skill' it's determined by the skill.
    """
    goal = world.goal[actor]

    if goal.mode == GoalMode.WALK:
        completion_range = 0
    if goal.mode == GoalMode.INTERACT:
        completion_range = world.object_interact_range[goal.target]
    if goal.mode == GoalMode.USE_SKILL:
        completion_range = goal.skill.completion_range

    return completion_range


def all_tiles_in_completion_range(world, actor) -> list[Vec2i]:
    """Returns the set of tiles within completion range of the goal."""
    goal = world.goal[actor]
    completion_range = get_goal_completion_range(world, actor)
    tiles = []
    if goal.mode == GoalMode.WALK:
        tiles.append(tile_from_cpos(goal.target))
    else:
        target_tile = tile_from_cpos(world.transform[goal.target].cpos)
        for x in range(target_tile.x - completion_range, target_tile.x + completion_range + 1):
            for y in range(target_tile.y - completion_range, target_tile.y + completion_range + 1):
                if Vec2i(x, y) == target_tile:
                    continue
                tiles.append(Vec2i(x, y))
    return tiles