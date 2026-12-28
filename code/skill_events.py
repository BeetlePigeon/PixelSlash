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
class StartDash(SkillEvent):
    pass


@dataclass(frozen=True)
class StartPull(SkillEvent):
    push_speed: int
    pull_speed: int
    tick_duration: int
    switch_tick: int