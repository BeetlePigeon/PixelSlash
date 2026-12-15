from action_states import Action
from facing_directions import Facing


animations = {
    ("enemy", Action.IDLE, Facing.S): [
        "enemy_idle_s_0",
        "enemy_idle_s_1",
        "enemy_idle_s_1",
        "enemy_idle_s_1",
        "enemy_idle_s_2",
        "enemy_idle_s_2",
        "enemy_idle_s_2",
        "enemy_idle_s_3",
    ]
}


def animation_system(world):
    """
    Assigns/updates the appropriate animation_state for the entity based on its gameplay components.

    Actors use world.action_state and world.facing to select the sprite image from their animation set.
    """
    for actor, action_state in world.action_state.items():
        sprite = world.sprite[actor]
        facing = world.facing[actor]

        clip = animations[sprite.animation_set, action_state.action, facing]
        elapsed = action_state.elapsed(world.tick)
        sprite.image = clip[elapsed % len(clip)]