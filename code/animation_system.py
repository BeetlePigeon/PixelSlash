from facing_utils import angle_to_facing_direction


def animation_system(world):
    """
    Assigns/updates the appropriate animation_state for the entity based on its gameplay components.
    Actors use world.action_state and world.facing_angle to select the appropriate sprite image.

    example:
    key -> player_idle_s_3  # Frame #3 of idle animation for South facing player
    sprite_data["image_metadata"] -> {
        'image': <Surface(65x75x32, global_alpha=255)>,
        'anchor': <SpriteAnchor.PLAYER_IDLE: Vec2i(x=-30, y=-62)>,
        'size': (65, 75),
        'atlas_id': 0,
        'uv_region': (0.746268656716418, 0.319318786588611, 0.03731343283582089, 0.03991484832357637)
     }

    """
    assets = world.game.asset_manager

    for actor, action_state in world.action_state.items():
        sprite_data = world.sprite[actor]

        animation_set = sprite_data["animation_set"]
        current_action = action_state.state
        facing_direction = angle_to_facing_direction(world.facing_angle[actor])

        clip = assets.animation_clips[animation_set, current_action.animation_str]
        index = clip.frame_index(action_state.elapsed(world.tick))

        key = f"{animation_set}_{action_state.state.animation_str}_{facing_direction.direction_str}_{index}"
        sprite_data["image_metadata"] = assets.image_metadata[key]