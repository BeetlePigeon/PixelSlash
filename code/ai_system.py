from goal_resolution_system import set_goal
from goal_utils import Goal, GoalMode
from skills import Skills


def ai_system(world):
    for eid, ai in world.ai.items():
        if world.tick - ai["last_think"] < ai["think_cooldown"]:
            continue

        goal = world.goal.get(eid, None)
        if not goal:
            ai["last_think"] = world.tick
            goal = Goal(mode=GoalMode.USE_SKILL, target=world.player, skill=Skills.ATTACK)
            set_goal(world, eid, goal)