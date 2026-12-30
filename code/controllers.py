class WalkController:
    """
    WalkController is an ephemeral movement controller given to actors upon entering Walk action state and removed upon
    leaving it.

    args:
        self.speed: the speed in world units per tick at which its actor locomotes towards goals.
    """
    def __init__(self, speed):
        self.speed = speed    # Movement budget per tick, in world units.


class PushController:
    """
    PushController is an ephemeral controller given to actors upon entering GettingPushed action state and removed upon
     leaving it.

    A pushed actor starts by getting pulled towards 'direction' at speed 'pull_speed' and then on 'switch_tick' starts
     getting pushed in the opposite direction of 'direction' at speed 'push_speed'.
    args:
        push_speed: the speed in world units per tick the actor moves while getting pushed.
        pull_speed: the speed in world units per tick the actor moves while getting pulled.
        speed: starts at pull_speed then on switch_tick becomes push_speed.
        switch_tick: the tick where controller direction is flipped and speed switches to push_speed.
        direction: the direction the actor gets pulled/pushed in. Starts pointing from actor towards the caster, then
         on switch_tick flips direction.
    """
    def __init__(self, push_speed, pull_speed, switch_tick, direction):
        self.push_speed = push_speed
        self.pull_speed = pull_speed
        self.speed = pull_speed
        self.switch_tick = switch_tick
        self.direction = direction


class DashController:
    """
    DashController is an ephemeral controller given to actors upon entering Dash action state and removed upon
     leaving it.

    A dashing actor moves in 'direction' at 'speed' world units per tick for the duration of the Dash action state.
    args:
        speed: starts at pull_speed then on switch_tick becomes push_speed.
        direction: the direction the actor gets pulled/pushed in. Starts pointing from actor towards the caster, then
         on switch_tick flips direction.
    """
    def __init__(self, speed, direction):
        self.speed = speed
        self.direction = direction


    def get_speed(self):
        return self.speed