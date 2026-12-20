from facing_utils import angle_to_facing_direction


def animation_system(world):
    """
    Assigns/updates the appropriate animation_state for the entity based on its gameplay components.
    Actors use world.action_state and world.facing_angle to select the appropriate sprite image.
    """
    assets = world.game.asset_manager

    for actor, action_state in world.action_state.items():
        sprite_data = world.sprite[actor]

        animation_set = sprite_data["animation_set"]
        current_action = action_state.action
        facing_direction = angle_to_facing_direction(world.facing_angle[actor])

        clip = assets.animation_clips[animation_set, current_action]
        index = clip.frame_index(action_state.elapsed(world.tick))

        key = f"{animation_set}_{current_action.action_str}_{facing_direction.direction_str}_{index}"

        sprite_data["image_metadata"] = world.game.asset_manager.image_metadata[key]