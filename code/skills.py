from objects import Vec2i
from dataclasses import dataclass
from action_states import SkillState, Idle, Attack, DashWindup, Dash, Push
from skill_events import SkillEvent, StateTransition, DamageRelease, StartPull


@dataclass
class SkillRuntime:
    """
    Contains metadata about the current active skill that needs to persist between action states such as the
    elapsed number of ticks since the skill was activated.
    """
    start_tick: int
    skill: Skill
    position: Vec2i | None
    target: int | None


    def elapsed(self, tick):
        """
        Returns the number of ticks that have passed since the skill was activated.
        Used by SkillState.update() to process all timed skill events in Skill.events.
        """
        return tick - self.start_tick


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

    "A basic melee attack."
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

    "A basic projectile attack."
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

    "Causes the caster to dash forward briefly."
    DASH = Skill(
        starting_state=DashWindup,
        completion_range=0,
        approach=False,
        data={
            "walk_speed_multiplier": 4,
        },
        events={
            2: (
                StateTransition(Dash),
            ),
            19: (
                StateTransition(Idle),
            ),
        }
    )

    "Interrupts and slowly draws in close-by enemies then pushes them away at a high speed."
    PUSH = Skill(
        starting_state=Push,
        completion_range=0,
        approach=False,
        data={},
        events={
            2: (
                StartPull(
                    radius=15,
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