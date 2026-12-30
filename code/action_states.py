from support import tile_from_cpos, chebyshev_distance
from controllers import WalkController, PushController, DashController
from skill_events import StateTransition, DamageRelease, StartPull
from facing_utils import vector_to_facing_angle
from objects import Vec2i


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
    def can_transition(self, state):
        return state in {Walk, GettingPushed} or issubclass(state, SkillState)


class Walk(State):
    """
    Can be requested by the following systems and logic:
        plan_initial_route upon successful initial waypoint generation
    """
    animation_str = "walk"
    def can_transition(self, state):
        return state in {Idle, GettingPushed}


    def enter(self, world, actor):
        world.walk_controller[actor] = WalkController(world.walk_speed[actor])


    def exit(self, world, actor):
        del world.walk_controller[actor]
        if actor in world.goal:
            del world.goal[actor]


class GettingPushed(State):
    """
    Can be requested by the following systems and logic:
        ????????
    """
    animation_str = "idle"
    def __init__(self, push_controller, duration):
        self.push_controller = push_controller
        self.duration = duration


    def can_accept_goal(self, goal, elapsed):
        return False


    def can_transition(self, state):
        return state in {Idle}


    def enter(self, world, actor):
        world.push_controller[actor] = self.push_controller


    def update(self, world, actor):
        elapsed = world.action_state[actor].elapsed(world.tick)
        controller = world.push_controller[actor]
        if elapsed == self.duration:
            world.action_state[actor].request_transition(world, actor, Idle())
        if elapsed == controller.switch_tick:
            controller.direction = Vec2i(-controller.direction.x, -controller.direction.y)
            controller.speed = controller.push_speed


    def exit(self, world, actor):
        del world.push_controller[actor]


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
                    if event.state == Dash:
                        world.action_state[actor].request_transition(world, actor, event.state(self.position, self.target, self.skill))
                    else:
                        world.action_state[actor].request_transition(world, actor, event.state())

                case DamageRelease():
                    print(f"Dealt {event.damage_amount} to {self.target} on tick {world.tick}.")

                case StartPull():
                    caster_pos = world.transform[actor].cpos
                    for target in world.actor:
                        if target == actor:
                            continue
                        target_pos = world.transform[target].cpos
                        if chebyshev_distance(tile_from_cpos(caster_pos), tile_from_cpos(target_pos)) <= 15:
                            direction = caster_pos - target_pos
                            push_controller = PushController(
                                event.push_speed,
                                event.pull_speed,
                                event.switch_tick,
                                direction
                            )
                            world.action_state[target].request_transition(world, target, GettingPushed(push_controller, event.duration))


class Attack(SkillState):
    """
    Can be requested by the following systems and logic:
        try_use_skill during goal_resolution_system's call to attempt_goal
    """
    animation_str = "attack"


class DashWindup(SkillState):
    """
    Can be requested by the following systems and logic:
        try_use_skill during goal_resolution_system's call to attempt_goal
    """
    animation_str = "idle"
    def can_transition(self, state):
        return state in {Idle, Dash}


class Dash(SkillState):
    """
    Can be requested by the following systems and logic:
        try_use_skill during goal_resolution_system's call to attempt_goal
    """
    animation_str = "walk"
    def enter(self, world, actor):
        speed = world.walk_speed[actor] * self.skill.data["walk_speed_multiplier"]
        caster_pos = world.transform[actor].cpos
        if self.target and self.target in world.transform:
            target_pos = world.transform[self.target].cpos
        else:
            target_pos = self.position
        direction = target_pos - caster_pos
        world.dash_controller[actor] = DashController(speed, direction)
        target_angle = vector_to_facing_angle(direction)
        world.facing_angle[actor] = target_angle


    def exit(self, world, actor):
        del world.dash_controller[actor]


class Push(SkillState):
    """
    Can be requested by the following systems and logic:
        try_use_skill during goal_resolution_system's call to attempt_goal
    """
    animation_str = "idle"