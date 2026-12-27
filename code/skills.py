from dataclasses import dataclass
from action_states import State, Attack
from goal_utils import Goal, GoalMode, set_goal


@dataclass(frozen=True)
class Skill:
    """Per skill metadata."""
    state: type[State]
    completion_range: int       # Minimum tile range from actor tile to target tile, inclusive.


class Skills:
    """Storage for all skills and their metadata."""
    ATTACK = Skill(state=Attack, completion_range=3)
    SHOOT = Skill(state=Attack, completion_range=15)


def try_start_skill(world, actor, skill, target=None):
    """Tries to initiate a skill goal. It must first pass checks in can_start_skill."""
    if can_start_skill(world, actor, skill, target):
        goal = Goal(mode=GoalMode.USE_SKILL, target=target, skill=skill)
        set_goal(world, actor, goal)
    else:
        print(f"Actor {actor}'s start request of {skill} failed against target {target}.")


def can_start_skill(world, actor, skill, target=None):
    """
    Determines if the skill request can become an actor goal (target is an enemy, sufficient user resources, etc.)
    There will probably be a lot of overlap between this and can_use_skill.
    """
    if not target:
        return False

    return True


def try_use_skill(world, actor, skill, target=None):
    """Called during goal resolution to attempt skill execution. If passes can_use_skill checks, executes the skill."""
    if can_use_skill(world, actor, skill, target):
        use_skill(world, actor, skill, target)
    else:
        print(f"Actor {actor}'s use of {skill} failed against target {target}.")


def can_use_skill(world, actor, skill, target=None):
    """
    Determines if the skill can be executed now (target is still alive, sufficient user resources, etc.)
    There will probably be a lot of overlap between this and can_start_skill.
    """
    return True


def use_skill(world, actor, skill, target=None):
    """Executes the goal skill."""
    world.action_state[actor].request_transition(world, actor, Attack())