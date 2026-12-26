from goal_utils import in_range_of_goal, clear_goal, GoalMode
from skills import try_use_skill


def goal_resolution_system(world):
    """
    Attempts goal action for actors in who have reached their goal position and are in completion range of their goal
    and discards goals when navigation fails.

    Being at the goal position is different from being in completion range. For example, an actor can be at their goal
    position but their target may have moved out of completion range during the same tick.
    """
    for actor, goal in list(world.goal.items()):
        navigation_failed = world.navigation[actor].failed
        if navigation_failed:
            clear_goal(world, actor)
            continue

        at_goal_center = world.navigation[actor].goal_center_reached
        in_completion_range = in_range_of_goal(world, actor)
        can_attempt_goal = at_goal_center and in_completion_range
        if can_attempt_goal:
            attempt_goal(world, actor)
            continue


def attempt_goal(world, actor):
    """
    Attempts to perform the goal action.
    If conditions are met the goal action is performed and the goal is discarded.

    A 'walk' goal has no action and is immediately discarded.
    An 'interact' or 'use_skill' goal must satisfy additional gameplay conditions
        - Actor has adequate skill resources for the given skill, the target is a
         valid recipient of the skill (this check is also performed during goal
         creation), etc.
        - The target interactable is enabled, the actor has permission to use it, etc.
    """
    goal = world.goal[actor]

    if goal.mode == GoalMode.WALK:
        clear_goal(world, actor)

    elif goal.mode == GoalMode.INTERACT:
        print(f"Chest opened! {world.tick}")
        clear_goal(world, actor)

    elif goal.mode == GoalMode.USE_SKILL:
        actor_is_ai = world.ai.get(actor, False)
        if actor_is_ai:
            world.ai[actor]["last_think"] = world.tick

        try_use_skill(world, actor, goal.skill, target=goal.target)
        clear_goal(world, actor)