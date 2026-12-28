from controllers import WalkController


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
        return state in {Walk, Attack}


class Walk(State):
    """
    Can be requested by the following systems and logic:
        plan_initial_route upon successful initial waypoint generation
    """
    animation_str = "walk"
    def can_transition(self, state):
        return state in {Idle, Attack}


    def enter(self, world, actor):
        world.walk_controller[actor] = WalkController(world.walk_speed[actor])


    def exit(self, world, actor):
        del world.walk_controller[actor]


class Attack(State):
    """
    Can be requested by the following systems and logic:
        try_use_skill during goal_resolution_system's call to attempt_goal
    """
    animation_str = "attack"
    duration_ticks = 21
    def __init__(self, target, skill):
        self.target = target
        self.skill = skill


    def can_accept_goal(self, goal, elapsed):
        return False


    def can_transition(self, state):
        return state in {Idle}


    def update(self, world, actor):
        action = world.action_state[actor]
        elapsed = action.elapsed(world.tick)
        if elapsed == self.duration_ticks:
            world.action_state[actor].request_transition(world, actor, Idle())


    def exit(self, world, actor):
        print(f"{actor} attack: tick {world.tick}")