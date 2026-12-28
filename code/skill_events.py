from dataclasses import dataclass
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from action_states import State


@dataclass(frozen=True)
class SkillEvent:
    pass


@dataclass(frozen=True)
class StateTransition(SkillEvent):
    state: type[State]


@dataclass(frozen=True)
class DamageRelease(SkillEvent):
    damage_amount: int


@dataclass(frozen=True)
class StartPull(SkillEvent):
    push_speed: int = 900
    pull_speed: int = 10
    tick_duration: int = 174
    switch_tick: int = 160