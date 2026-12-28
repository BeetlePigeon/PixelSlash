class WalkController:
    """
    WalkController stores the speed in world units at which its actor locomotes towards goals.
    Actors are given an ephemeral WalkController upon entering Walk state, and are taken away upon exiting Walk state.
    """
    def __init__(self, speed):
        self.speed = speed    # Movement budget per tick, in world units.


class PushController:
    """PushController is an ephemeral controller given to actors being affected by the push ability."""
    def __init__(self, push_speed, pull_speed, tick_duration, switch_tick, tick_started, direction):
        self.push_speed = push_speed        # Movement speed in world units per tick while pushing actors.
        self.pull_speed = pull_speed        # Movement speed in world units per tick while pulling actors.
        self.tick_duration = tick_duration  # The number of ticks the controller lasts for.
        self.switch_tick = switch_tick      # The tick where pulling stops and pushing starts.
        self.tick_started = tick_started    # The tick the controller was assigned to the actor.
        self.direction = direction          # The direction from the caster to the actor assigned the controller.


class DashController:
    def __init__(self, speed, direction):
        self.speed = speed
        self.direction = direction
