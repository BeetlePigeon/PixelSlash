from dataclasses import dataclass
from action_states import SkillState, Idle, Attack, DashWindup, Dash, Push
from skill_events import SkillEvent, StateTransition, DamageRelease, StartPull


@dataclass(frozen=True)
class Skill:
    """
    Per skill metadata. Every skill has:
        - starting_state: The action_state that should occur when the skill is first executed.
        - completion_range: The maximum tile distance from the actor tile to the target tile where the skill can be
         initiated.
        - approach: If this skill requires approaching in order to execute (True for skills such as for hand-to-hand
         skills, False for cast-at-a-distance spells.)
        - events: tick-tuple pairs where each tuple is a set of SkillEvents that should occur on that tick.
            IMPORTANT!!! Same-tick events are processed sequentially, so if a StateTransition event occurs
            before other events, those subsequent events would not interact with the new state. Events are not event
            specific right now, so this is not currently an issue.
        - data: additional parameters used by skill states.
    """
    starting_state: type[SkillState]
    completion_range: int
    approach: bool
    data: dict
    events: dict[int, tuple[SkillEvent, ...]]


class Skills:
    """
    Storage for all skills and their metadata.
    If an animation lasts for n ticks, its exit transition should happen on tick n.
        e.g. Attack is 21 frames, so schedule Idle transition on tick 21.
    """
    ATTACK = Skill(
        starting_state=Attack,
        completion_range=3,
        approach=True,
        data={},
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
        completion_range=0,
        approach=False,
        data={},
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

    DASH = Skill(
        starting_state=DashWindup,
        completion_range=0,
        approach=False,
        data={
            "walk_speed_multiplier": 5,
        },
        events={
            2: (
                StateTransition(Dash),
            ),
            11: (
                StateTransition(Idle),
            ),
        }
    )

    PUSH = Skill(
        starting_state=Push,
        completion_range=0,
        approach=False,
        data={},
        events={
            2: (
                StartPull(
                    push_speed=1300,
                    pull_speed=10,
                    switch_tick=100,
                    duration=110
                ),
            ),
            112: (
                StateTransition(Idle),
            ),
        }
    )