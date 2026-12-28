from dataclasses import dataclass
from action_states import State, Idle, Attack, Push
from skill_events import SkillEvent, StateTransition, DamageRelease, StartPull


@dataclass(frozen=True)
class Skill:
    """
    Per skill metadata. Every skill has:
        - starting_state: The action_state that should occur when the skill is first executed.
        - completion_range: The maximum tile distance from the actor tile to the target tile where the skill can be
         initiated.
        - events: tick-tuple pairs where each tuple is a set of SkillEvents that should occur on that tick.
            IMPORTANT!!! Same-tick events are processed sequentially, so if a StateTransition event occurs
            before other events, those subsequent events would not interact with the new state. Events are not event
            specific right now, so this is not currently an issue.
    """
    starting_state: type[State]
    completion_range: int
    events: dict[int, tuple[SkillEvent, ...]]


class Skills:
    """Storage for all skills and their metadata."""
    ATTACK = Skill(
        starting_state=Attack,
        completion_range=3,
        events={
            15: (
                DamageRelease(1),
            ),
            21: (
                StateTransition(Idle),
            ),
        }
    )

    SHOOT = Skill(
        starting_state=Attack,
        completion_range=15,
        events={
            10: (
                DamageRelease(1),
            ),
            12: (
                DamageRelease(1),
            ),
            21: (
                StateTransition(Idle),
            ),
        }
    )

    PUSH = Skill(
        starting_state=Push,
        completion_range=40,
        events={
            10: (
                StartPull(),
            ),
            174: (
                StateTransition(Idle),
            ),
        }
    )