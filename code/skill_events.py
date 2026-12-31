from dataclasses import dataclass
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from action_states import State


@dataclass(frozen=True)
class SkillEvent:
    pass


@dataclass(frozen=True)
class StateTransition(SkillEvent):
    """Requests a state transition for the actor using the skill."""
    state: type[State]


@dataclass(frozen=True)
class DamageRelease(SkillEvent):
    """Triggers a damage effect."""
    damage_amount: int


@dataclass(frozen=True)
class StartPull(SkillEvent):
    """
    Custom routine: requests a GettingPushed state transition and assigns a push controller for other actors within the
    caster's radius.
    """
    radius: int
    push_speed: int
    pull_speed: int
    switch_tick: int
    duration: int