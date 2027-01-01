from objects import Vec2i
from coordinates import world_to_projected
import numpy as np


def interpolate_cpos(prev, curr, alpha):
    """
    Calculate an entity's interpolated world position for rendering.

    The simulation runs at a fixed tick rate, but rendering may occur
    between simulation ticks. Interpolation provides a position between
    the previous and current simulation states.

    alpha = 0.0 -> previous position
    alpha = 0.5 -> halfway between positions
    alpha = 1 -> current position

    Coordinates are rounded to integer world units.

    This function doesn't modify entity Transforms or simulation state
    whatsoever. It just calculates a temporary rendering position.

    Only used for dynamic sprites.
    """
    return Vec2i(
        round(prev.x + (curr.x - prev.x) * alpha),
        round(prev.y + (curr.y - prev.y) * alpha),
    )


def sprite_system(world, renderer, render_alpha):
    """
    Renders static terrain first.
    Then prepares and renders depth-sorted non-terrain sprites.
    Terrain sprite instances are built just once during map creation since they are static so they don't need to be
     prepared each frame.
    """
    renderer.draw_terrain()
    sprite_instances = build_sprite_instances(world, world.sprite, render_alpha)
    renderer.draw_sprites(sprite_instances)
    if world.game.state.ui.debug_menu_open:
        renderer.draw_ui_widgets(world.game.state.ui.widget_instances)
    renderer.draw_ui_text(world.game.state.ui.text_instances)


def build_sprite_instances(world, sprites, render_alpha=None):
    """
    Constructs depth-ordered sprite instances in projected map space.
    Sprites are rendered in back-to-front order. Each entity with a Sprite component must also have a Transform.

    sprites: Dictionary of sprite components keyed by eid.
    render_alpha: Interpolation factor for dynamic sprites. None indicates no interpolation necessary (e.g. tiles.)

    Returns: NumPy float32 array of shape (N, 8).
    """
    draw_list = []

    for eid, sprite in sprites.items():
        transform = world.transform[eid]
        if render_alpha is None:
            cpos = transform.cpos
        else:
            cpos = interpolate_cpos(transform.prev_cpos, transform.cpos, render_alpha)

        projected_x, projected_y = world_to_projected(cpos)
        sprite_data = sprite["image_metadata"]
        sprite_offset = sprite_data["anchor"].value

        depth = projected_y + sprite["depth_offset"]
        priority = sprite["priority"]

        x = projected_x + sprite_offset.x
        y = projected_y + sprite_offset.y - transform.elevation

        w, h = sprite_data["size"]

        draw_list.append((
            depth, priority, eid,
            x, y, w, h,
            *sprite_data["uv_region"]
        ))

    draw_list.sort(key=lambda item: (item[0], item[1], item[2]))

    return np.array(
        [entry[3:] for entry in draw_list],
        dtype="float32"
    ).reshape(-1, 8)