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
    def can_transition(self, state):
        return state in {Idle, Walk, Attack}

    def enter(self, world, actor):
        world.walk_controller[actor].enabled = False


class Walk(State):
    def can_transition(self, state):
        return state in {Idle, Walk, Attack}

    def enter(self, world, actor):
        world.walk_controller[actor].enabled = True

    def exit(self, world, actor):
        world.walk_controller[actor].enabled = False


class Attack(State):
    def can_transition(self, state):
        return state in {Idle, Walk, Attack}

    def enter(self, world, actor):
        world.walk_controller[actor].enabled = False

    def exit(self, world, actor):
        print(f"{actor} attack: tick {world.tick}")



class ActionState:
    def __init__(self, tick):
        self.state = Idle()
        self.start_tick = tick


    def elapsed(self, tick: int) -> int:
        return tick - self.start_tick


    def can_transition(self, state) -> bool:
        return self.state.can_transition(state)


    def request_transition(self, world, actor, state):
        if not self.can_transition(state):
            return False

        self.state.exit(world, actor)
        self.state = state
        self.start_tick = world.tick
        self.state.enter(world, actor)
        return True