class WalkController:
    """"
    WalkController stores the speed in world units at which its actor locomotes towards goals.
    Actors are given an ephemeral WalkController upon entering Walk state, and are taken away upon exiting Walk state.
    """
    def __init__(self, speed):
        self.speed = speed    # Movement budget per tick, in world units.


class PushController:
    """PushController is an ephemeral controller given to actors being affected by the push ability."""
    def __init__(self, tick, direction):
        self.push_speed = 900
        self.pull_speed = 10
        self.tick_duration = 174
        self.switch_tick = 160
        self.tick_started = tick
        self.direction = direction