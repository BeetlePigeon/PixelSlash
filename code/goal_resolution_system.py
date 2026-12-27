from goal_utils import in_range_of_goal, clear_goal, GoalMode
from skills import try_use_skill
from action_states import Idle


def goal_resolution_system(world):
    """
    Attempts goal action for actors in who have reached their goal position and are in completion range of their goal
    and discards goals + requests Idle state when navigation fails.

    Being at the goal position is different from being in completion range.
    For example, on tick 30 an actor reaches their goal tile center to attack an enemy. movement_system marks
     Navigator.goal_center_reached=True. Later in the same movement_system loop on tick 30, the targeted enemy moves
     to a new tile. Later in tick 30 during goal_resolution_system, the attacker has goal_center_reached==True but
     the target is no longer within range.

    Because of this, both goal_center_reached == True and in_completion_range == True must hold before a goal completion
     can be attempted.
    """
    for actor, goal in list(world.goal.items()):
        nav = world.goal[actor].navigator
        navigation_failed = nav.failed
        if navigation_failed:
            clear_goal(world, actor)
            world.action_state[actor].request_transition(world, actor, Idle())
            continue

        at_goal_center = nav.goal_center_reached
        in_completion_range = in_range_of_goal(world, actor)
        can_attempt_goal = at_goal_center and in_completion_range
        if can_attempt_goal:
            attempt_goal(world, actor)
            continue


def attempt_goal(world, actor):
    """
    Attempts to perform the goal action and requests corresponding action state if conditions are met, then the goal
     is discarded.

    For example:
        A 'WALK' goal has no completion conditions. It is immediately discarded and Idle state is requested.
        An 'INTERACT' or 'USE_SKILL' goal may require satisfying completion conditions:
            - Actor has adequate skill resources for the given skill, etc.
            - The target interactable is enabled, the actor has permission to use it, etc.
        'INTERACT' successful also discards the goal and requests Idle state.
        'USE_SKILL' successful may request any of several action states such as Attack, etc.
    """
    goal = world.goal[actor]

    if goal.mode == GoalMode.WALK:
        clear_goal(world, actor)
        world.action_state[actor].request_transition(world, actor, Idle())

    elif goal.mode == GoalMode.INTERACT:
        print(f"Chest opened! {world.tick}")
        clear_goal(world, actor)
        world.action_state[actor].request_transition(world, actor, Idle())

    elif goal.mode == GoalMode.USE_SKILL:
        actor_is_ai = world.ai.get(actor, False)
        if actor_is_ai:
            world.ai[actor]["last_think"] = world.tick

        success = try_use_skill(world, actor, goal.skill, target=goal.target)
        clear_goal(world, actor)

        if not success:
            world.action_state[actor].request_transition(world, actor, Idle())