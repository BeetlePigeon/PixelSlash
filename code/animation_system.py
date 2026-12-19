from action_states import Action
from facing_utils import angle_to_facing_direction

animations = {
    ("player", Action.IDLE): (6,) * 16,
    ("player", Action.WALK): (5,) * 8,

    ("enemy", Action.IDLE): (5,) * 16,
    ("enemy", Action.WALK): (4,) * 12,
}


def animation_system(world):
    """
    Assigns/updates the appropriate animation_state for the entity based on its gameplay components.
    Actors use world.action_state and world.facing_angle to select the appropriate sprite image.
    """
    for actor, action_state in world.action_state.items():
        sprite_data = world.sprite[actor]

        animation_set = sprite_data["animation_set"]
        current_action = action_state.action
        facing_direction = angle_to_facing_direction(world.facing_angle[actor])
        frame_timings = animations[animation_set, current_action]
        elapsed = action_state.elapsed(world.tick) % sum(frame_timings)
        index = 0
        while elapsed >= frame_timings[index]:
            elapsed -= frame_timings[index]
            index += 1

        key = f"{animation_set}_{current_action.action_str}_{facing_direction.direction_str}_{index}"
        sprite_data["image_metadata"] = world.game.asset_manager.image_metadata[key]