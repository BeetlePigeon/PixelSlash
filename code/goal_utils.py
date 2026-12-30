from objects import Vec2i
from support import tile_from_cpos, chebyshev_distance
from action_states import Idle
from enum import Enum, auto
from navigator import Navigator


class Goal:
    """
    self.mode: The mode of the actor's goal.
        GoalMode.WALK -> walking to a world position.
        GoalMode.INTERACT -> interact with an object in world.object
        GoalMode.USE_SKILL -> use the chosen skill, target maybe an entity or None depending on the skill
    self.position: A world position that corresponds to the walk destination for GoalMode.WALK or a position that the
     actor is targeting (for example, using an attack with no selected target). Used for facing actors towards their
     skill use direction, etc.
    self.target: The target of the actor's goal.
        self.mode == GoalMode.WALK -> None (WALK goals don't have target entities).
        self.mode == GoalMode.INTERACT -> target is an object entity.
        self.mode == GoalMode.USE_SKILL -> target may be an object, an actor, or None.
    self.skill: The skill to use for the goal when self.mode == GoalMode.USE_SKILL.
    self.completion_range: The maximum tile distance the actor can be from the target to initiate the goal action
     (inclusive).
        For 'walk' it's 0.
        For 'interact' it's determined by the interactable object via world.object_interact_range[object_eid].
        For 'use_skill' it's determined by the skill via skill.completion_range.
    self.navigator: The Navigator object for this goal that stores navigation state such as waypoints, block, failure,
     goal_center_reached. Every new goal gets a fresh Navigator instance.
    """
    def __init__(self, mode, completion_range, position=None, target=None, skill=None, approach=True):
        self.mode = mode
        self.completion_range = completion_range
        self.position = position
        self.target = target
        self.skill = skill
        self.approach = approach
        self.navigator = Navigator()


    @classmethod
    def walk(cls, position):
        return cls(mode=GoalMode.WALK, position=position, completion_range=0)


    @classmethod
    def interact(cls, world, target):
        return cls(mode=GoalMode.INTERACT, target=target, completion_range=world.object_interact_range[target])


    @classmethod
    def use_skill(cls, skill, position=None, target=None, approach=True):
        return cls(mode=GoalMode.USE_SKILL, position=position, target=target, skill=skill, completion_range=skill.completion_range, approach=approach)


class GoalMode(Enum):
    WALK = auto()
    INTERACT = auto()
    USE_SKILL = auto()


def set_goal(world, actor, goal):
    """
    If the actor's current action state allows them to set the requested goal, then sets that goal, gives them a new
     Navigator, and returns True. Otherwise, returns False.

    Goals span a period of time and describe what the actor is trying to accomplish in the future.
    An actor can only have one goal at a time.
    Goals do not directly produce waypoints - navigation produces waypoints based on the actor's goal.

    actor: The entity whose goal is being assigned.
    target: Is either a world coordinate corresponding to a tile center or an actor or object.
    mode: Is either GoalMode.WALK, GoalMode.INTERACT or GoalMode.USE_SKILL.
    skill: The skill to be used when mode is set to GoalMode.USE_SKILL.
    """
    action_state = world.action_state[actor]
    elapsed = action_state.elapsed(world.tick)
    if not action_state.state.can_accept_goal(goal, elapsed):
        return False

    world.goal[actor] = goal
    return True


def in_range_of_goal(world, actor):
    """
    Determines whether the actor is in range of its goal.
    For goal mode 'walk' this means being at the target position.
    For other modes this means being within tile range.

    Used by navigation system for determining if navigation is needed and goal resolution system for determining
    if goal attempt is allowed.
    """
    goal = world.goal[actor]

    if goal.approach is False:
        return True
    elif goal.mode == GoalMode.WALK:
        return world.transform[actor].cpos == goal.position
    elif goal.mode in {GoalMode.INTERACT, GoalMode.USE_SKILL}:
        current_tile = tile_from_cpos(world.transform[actor].cpos)
        target_tile = tile_from_cpos(world.transform[goal.target].cpos)
        if chebyshev_distance(current_tile, target_tile) <= goal.completion_range:
            return True
        else:
            return False


def clear_goal(world, actor):
    """Removes the actor's goal and requests Idle state."""
    del world.goal[actor]
    world.action_state[actor].request_transition(world, actor, Idle())


def all_tiles_in_completion_range(world, actor) -> list[Vec2i]:
    """Returns the set of tiles within completion range of the goal."""
    goal = world.goal[actor]
    tiles = []
    if goal.mode == GoalMode.WALK:
        tiles.append(tile_from_cpos(goal.position))
    else:
        target_tile = tile_from_cpos(world.transform[goal.target].cpos)
        for x in range(target_tile.x - goal.completion_range, target_tile.x + goal.completion_range + 1):
            for y in range(target_tile.y - goal.completion_range, target_tile.y + goal.completion_range + 1):
                if Vec2i(x, y) == target_tile:
                    continue
                tiles.append(Vec2i(x, y))
    return tiles