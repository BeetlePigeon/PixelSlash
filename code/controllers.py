class WalkController:
    """"
    WalkController stores state of whether the actor's actual motion is enabled or not and the speed in world units
    at which it locomotes towards goals.
    """
    def __init__(self, speed):
        self.enabled = False
        self.speed = speed    # Movement budget per tick, in world units.


class PushController:
    def __init__(self):
        self.enabled = False
        self.pushing = False
        self.push_speed = 900
        self.pull_speed = 10
        self.tick_duration = 174
        self.switch_tick = 160
        self.tick_started = 0
        self.direction = None


    def reset(self):
        self.enabled = False
        self.pushing = False
        self.tick_started = 0
        self.direction = None