from goal_utils import in_range_of_goal, clear_goal, GoalMode


def set_goal(world, actor, goal):
    """
    Sets the goal of the actor.

    Goals span a period of time and describe what the actor is trying to accomplish in the future.
    An actor can only have one goal at a time.
    Goals do not directly produce waypoints - navigation produces waypoints based on the actor's goal.

    actor: The entity whose goal is being assigned.
    target: Is either a world coordinate corresponding to a tile center or an actor or object.
    mode: Is either GoalMode.WALK, GoalMode.INTERACT or GoalMode.USE_SKILL.
    skill: The skill to be used when mode is set to GoalMode.USE_SKILL.
    """
    world.goal[actor] = goal
    world.navigation[actor].reset(world)


def goal_resolution_system(world):
    """
    Attempts goal action for actors in who have reached their goal position and are in completion range of their goal
    and discards goals when navigation fails.

    Being at the goal position is different from being in completion range. For example, an actor can be at their goal
    position but their target may have moved out of completion range during the same tick.
    """
    for actor, goal in list(world.goal.items()):
        at_goal_center = world.navigation[actor].goal_center_reached
        in_completion_range = in_range_of_goal(world, actor)

        can_attempt_goal = at_goal_center and in_completion_range

        if can_attempt_goal:
            attempt_goal(world, actor)
            continue

        navigation_failed = world.navigation[actor].failed
        if navigation_failed:
            clear_goal(world, actor)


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
        clear_goal(world, actor)