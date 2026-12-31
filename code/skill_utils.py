from goal_utils import Goal, set_goal
from facing_utils import vector_to_facing_angle
from skills import SkillRuntime


def try_start_skill(world, actor, skill, position=None, target=None, approach=True):
    """
    Tries to create and set a skill goal.
    If can_start_skill checks succeed, and the actor's action state allows creation of the goal, then return True,
     otherwise False.
    """
    if not can_start_skill(world, actor, position, target, skill, approach):
        return False

    goal = Goal.use_skill(skill=skill, position=position, target=target, approach=approach)
    return set_goal(world, actor, goal)


def can_start_skill(world, actor, position, target, skill, approach):
    """
    Determines if the skill request can become an actor goal (target is an enemy, sufficient user resources, etc.)
    There will probably be a lot of overlap between this and can_use_skill.
    """
    return True


def try_use_skill(world, actor, skill, position=None, target=None):
    """
    Called during goal resolution to attempt skill execution. If passes can_use_skill checks, executes the skill.
    Returns True if skill use is successful and False otherwise.
    """
    if can_use_skill(world, actor, skill, position, target):
        use_skill(world, actor, skill, position, target)
        return True
    else:
        print(f"Actor {actor}'s use of {skill} failed against target {target}.")
        return False


def can_use_skill(world, actor, skill, position, target):
    """
    Determines if the skill can be executed now (target is still alive, sufficient user resources, etc.)
    There will probably be a lot of overlap between this and can_start_skill.
    """
    return True


def use_skill(world, actor, skill, position, target):
    """Executes the goal skill. Updates actor facing_angle to face the target (if target) else position."""
    runtime = SkillRuntime(skill=skill, start_tick=world.tick, position=position, target=target)
    world.action_state[actor].request_transition(world, actor, skill.starting_state(runtime))
    if target:
        facing_direction = world.transform[target].cpos - world.transform[actor].cpos
    else:
        facing_direction = position - world.transform[actor].cpos

    world.facing_angle[actor] = vector_to_facing_angle(facing_direction)