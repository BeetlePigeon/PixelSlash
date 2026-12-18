from action_states import Action
from facing_directions import Facing


animations = {
    ("player", Action.WALK, Facing.N): [
        "player_walk_n_0",
        "player_walk_n_1",
        "player_walk_n_2",
        "player_walk_n_3",
        "player_walk_n_4",
        "player_walk_n_5",
    ],
    ("player", Action.WALK, Facing.NE): [
        "player_walk_ne_0",
        "player_walk_ne_1",
        "player_walk_ne_2",
        "player_walk_ne_3",
        "player_walk_ne_4",
        "player_walk_ne_5",
    ],
    ("player", Action.WALK, Facing.E): [
        "player_walk_e_0",
        "player_walk_e_1",
        "player_walk_e_2",
        "player_walk_e_3",
        "player_walk_e_4",
        "player_walk_e_5",
    ],
    ("player", Action.WALK, Facing.SE): [
        "player_walk_se_0",
        "player_walk_se_1",
        "player_walk_se_2",
        "player_walk_se_3",
        "player_walk_se_4",
        "player_walk_se_5",
    ],
    ("player", Action.WALK, Facing.S): [
        "player_walk_s_0",
        "player_walk_s_1",
        "player_walk_s_2",
        "player_walk_s_3",
        "player_walk_s_4",
        "player_walk_s_5",
    ],
    ("player", Action.WALK, Facing.SW): [
        "player_walk_sw_0",
        "player_walk_sw_1",
        "player_walk_sw_2",
        "player_walk_sw_3",
        "player_walk_sw_4",
        "player_walk_sw_5",
    ],
    ("player", Action.WALK, Facing.W): [
        "player_walk_w_0",
        "player_walk_w_1",
        "player_walk_w_2",
        "player_walk_w_3",
        "player_walk_w_4",
        "player_walk_w_5",
    ],
    ("player", Action.WALK, Facing.NW): [
        "player_walk_nw_0",
        "player_walk_nw_1",
        "player_walk_nw_2",
        "player_walk_nw_3",
        "player_walk_nw_4",
        "player_walk_nw_5",
    ],

}


def animation_system(world):
    """
    Assigns/updates the appropriate animation_state for the entity based on its gameplay components.

    Actors use world.action_state and world.facing to select the sprite image from their animation set.
    """
    for actor, action_state in world.action_state.items():
        sprite_data = world.sprite[actor]

        animation_set = sprite_data["animation_set"]
        current_action = action_state.action
        facing = world.facing[actor]

        clip = animations[animation_set, current_action, facing]
        elapsed = action_state.elapsed(world.tick)

        sprite_data["image_metadata"] = world.game.asset_manager.image_metadata[clip[elapsed % len(clip)]]