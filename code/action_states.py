from support import tile_from_cpos, chebyshev_distance
from controllers import WalkController, PushController, DashController
from skill_events import StateTransition, DamageRelease, StartDash, StartPull


class ActionState:
    """
    The action state FSM for an actor. Stores the current state and tick the current state started.
    Each state allows and documents its own transitions.
    States can customize their enter, exit, and update logic.
    """
    def __init__(self, tick):
        self.state = Idle()
        self.start_tick = tick


    def elapsed(self, tick: int) -> int:
        return tick - self.start_tick


    def can_transition(self, state) -> bool:
        return self.state.can_transition(state)


    def request_transition(self, world, actor, state):
        if not self.can_transition(type(state)):
            return False

        self.state.exit(world, actor)
        self.state = state
        self.start_tick = world.tick
        self.state.enter(world, actor)
        return True


class State:
    def can_accept_goal(self, goal, elapsed):
        return True

    def can_transition(self, state):
        pass

    def enter(self, world, actor):
        pass

    def update(self, world, actor):
        pass

    def exit(self, world, actor):
        pass


class Idle(State):
    """
    Can be requested by the following systems and logic:
        Attack action state upon exiting
        goal_resolution_system upon navigator failure
        attempt_goal after clearing GoalMode.WALK and GoalMode.INTERACT goals

    """
    animation_str = "idle"
    def can_transition(self, state: type[State]):
        return state in {Walk} or issubclass(state, SkillState)


class Walk(State):
    """
    Can be requested by the following systems and logic:
        plan_initial_route upon successful initial waypoint generation
    """
    animation_str = "walk"
    def can_transition(self, state):
        return state in {Idle}


    def enter(self, world, actor):
        world.walk_controller[actor] = WalkController(world.walk_speed[actor])


    def exit(self, world, actor):
        del world.walk_controller[actor]


class SkillState(State):
    def __init__(self, position, target, skill):
        self.position = position
        self.target = target
        self.skill = skill


    def can_accept_goal(self, goal, elapsed):
        return False


    def can_transition(self, state):
        return state in {Idle}


    def update(self, world, actor):
        elapsed = world.action_state[actor].elapsed(world.tick)
        events = self.skill.events.get(elapsed, ())
        for event in events:
            match event:
                case StateTransition():
                    world.action_state[actor].request_transition(world, actor, event.state())

                case DamageRelease():
                    print(f"Dealt {event.damage_amount} to {self.target} on tick {world.tick}.")

                case StartDash():
                    speed = world.walk_speed[actor] * 4
                    caster_pos = world.transform[actor].cpos
                    target_pos = world.transform[self.target].cpos
                    direction = target_pos - caster_pos
                    world.dash_controller[actor] = DashController(speed, direction)

                case StartPull():
                    caster_pos = world.transform[actor].cpos
                    for target in world.actor:
                        if target == actor:
                            continue
                        target_pos = world.transform[target].cpos
                        if chebyshev_distance(tile_from_cpos(caster_pos), tile_from_cpos(target_pos)) <= 15:
                            direction = caster_pos - target_pos
                            world.push_controller[target] = PushController(
                                event.push_speed,
                                event.pull_speed,
                                event.tick_duration,
                                event.switch_tick,
                                world.tick,
                                direction
                            )


class Attack(SkillState):
    """
    Can be requested by the following systems and logic:
        try_use_skill during goal_resolution_system's call to attempt_goal
    """
    animation_str = "attack"


class Dash(SkillState):
    """
    Can be requested by the following systems and logic:
        try_use_skill during goal_resolution_system's call to attempt_goal
    """
    animation_str = "walk"
    def exit(self, world, actor):
        del world.dash_controller[actor]


class Push(SkillState):
    """
    Can be requested by the following systems and logic:
        try_use_skill during goal_resolution_system's call to attempt_goal
    """
    animation_str = "idle"