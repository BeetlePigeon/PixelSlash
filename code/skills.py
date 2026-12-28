from dataclasses import dataclass
from action_states import State, Attack
from goal_utils import Goal, set_goal
from facing_utils import vector_to_facing_angle


@dataclass(frozen=True)
class Skill:
    """Per skill metadata."""
    state: type[State]
    completion_range: int       # Maximum tile distance from actor tile to target tile, inclusive.


class Skills:
    """Storage for all skills and their metadata."""
    ATTACK = Skill(state=Attack, completion_range=3)
    SHOOT = Skill(state=Attack, completion_range=15)


def try_start_skill(world, actor, skill, position=None, target=None):
    """
    Tries to initiate a skill goal. It must first pass checks in can_start_skill.
    If can_start_skill checks succeed, return True, otherwise False.
    """
    if can_start_skill(world, actor, position, target, skill):
        goal = Goal.use_skill(skill=skill, position=position, target=target)
        set_goal(world, actor, goal)
        return True
    else:
        print(f"Actor {actor}'s start request of {skill} failed against target {target}.")
        return False


def can_start_skill(world, actor, position, target, skill):
    """
    Determines if the skill request can become an actor goal (target is an enemy, sufficient user resources, etc.)
    There will probably be a lot of overlap between this and can_use_skill.
    """
    return True


def try_use_skill(world, actor, skill, target=None):
    """
    Called during goal resolution to attempt skill execution. If passes can_use_skill checks, executes the skill.
    Returns True if skill use is successful and False otherwise.
    """
    if can_use_skill(world, actor, skill, target):
        use_skill(world, actor, skill, target)
        return True
    else:
        print(f"Actor {actor}'s use of {skill} failed against target {target}.")


def can_use_skill(world, actor, skill, target=None):
    """
    Determines if the skill can be executed now (target is still alive, sufficient user resources, etc.)
    There will probably be a lot of overlap between this and can_start_skill.
    """
    return True


def use_skill(world, actor, skill, target=None):
    """Executes the goal skill. Updates actor facing_angle to face the target if there is one."""
    world.action_state[actor].request_transition(world, actor, skill.state(target, skill))
    if target:
        target_direction = world.transform[target].cpos - world.transform[actor].cpos
        world.facing_angle[actor] = vector_to_facing_angle(target_direction)