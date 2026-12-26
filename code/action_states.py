class ActionState:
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
    def can_transition(self, state):
        pass

    def enter(self, world, actor):
        pass

    def update(self, world, actor):
        pass

    def exit(self, world, actor):
        pass


class Idle(State):
    animation_str = "idle"
    def can_transition(self, state):
        return state in {Walk, Attack}


class Walk(State):
    animation_str = "walk"
    def can_transition(self, state):
        return state in {Idle, Attack}

    def enter(self, world, actor):
        world.walk_controller[actor].enabled = True

    def exit(self, world, actor):
        world.walk_controller[actor].enabled = False
        world.navigation[actor].reset()


class Attack(State):
    animation_str = "attack"
    def can_transition(self, state):
        return state in {Idle, Walk}

    def enter(self, world, actor):
        world.walk_controller[actor].enabled = False
        self.start_tick = world.tick

    def update(self, world, actor):
        if world.tick - self.start_tick == 20:
            world.action_state[actor].request_transition(world, actor, Idle())

    def exit(self, world, actor):
        print(f"{actor} attack: tick {world.tick}")