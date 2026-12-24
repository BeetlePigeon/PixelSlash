from dataclasses import dataclass
from enum import Enum, auto


class Action(Enum):
    IDLE = auto()
    WALK = auto()
    ATTACK = auto()

    @property
    def action_str(self) -> str:
        return self.name.lower()


@dataclass
class ActionState:
    action: Action = Action.IDLE
    start_tick: int = 0

    def elapsed(self, world_tick):
        return world_tick - self.start_tick

    def transition(self, action: Action, world_tick: int):
        if action != self.action:
            self.action = action
            self.start_tick = world_tick


def action_state_system(world):
    for actor in world.actor:
        if world.walk_controller[actor].enabled:
            set_walk(world, actor)
        else:
            set_idle(world, actor)


def set_walk(world, actor):
    world.action_state[actor].transition(Action.WALK, world.tick)


def set_idle(world, actor):
    world.action_state[actor].transition(Action.IDLE, world.tick)