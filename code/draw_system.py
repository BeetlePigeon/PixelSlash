from debug import Debug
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


def draw_system(world, renderer, render_alpha):
    """
    Renders static terrain first. Terrain sprite instances are built just once during map creation since they are
    static so they don't need to be prepared each frame.
    Then prepares and renders depth-sorted non-terrain sprites.
    Then renders UI widgets.
    Then renders text overlays such as UI message console and the debug profiler lines.
    """
    debug = world.game.state.debug
    ui = world.game.state.ui

    # Render the pre-built and uploaded terrain instances.
    renderer.draw_terrain()

    # Build floor overlay instances such as debug waypoint markers, then dynamic sprites, then debug cpos visuals,
    # and render them.
    instances = debug.build_floor_overlay_sprite_instances()
    instances.extend(build_sprite_instances(world, world.sprite, render_alpha))
    instances.extend(debug.build_cpos_sprite_instances())
    dynamic_instances = np.array(
        instances,
        dtype="float32"
    ).reshape(-1, 8)
    renderer.draw(
        dynamic_instances,
        renderer.instance_buffer,
        renderer.sprite_atlas,
        renderer.sprite_vao
    )

    # Build widget instances and render them.
    widget_instances = np.array(
        debug.build_widget_sprite_instances(),
        dtype="float32"
    ).reshape(-1, 8)
    renderer.draw(
        widget_instances,
        renderer.widget_instance_buffer,
        renderer.sprite_atlas,
        renderer.widget_vao
    )

    # Build text instances and render them.
    instances = ui.build_text_sprite_instances() + debug.build_text_sprite_instances()
    text_instances = np.array(
        instances,
        dtype="float32"
    ).reshape(-1, 12)
    renderer.draw(
        text_instances,
        renderer.text_instance_buffer,
        renderer.glyph_atlas,
        renderer.text_vao
    )


def build_sprite_instances(world, sprites, render_alpha=None):
    """
    Constructs depth-ordered sprite instances in projected map space.
    Sprites are rendered in back-to-front order. Each entity with a Sprite component must also have a Transform.

    sprites: Dictionary of sprite components keyed by eid.
    render_alpha: Interpolation factor for dynamic sprites. None indicates no interpolation necessary (e.g. tiles.)

    Returns: a list of instance data where each instance data is 8 components:
        x, y, w, h, atlas_u, atlas_v, atlas_w, atlas_h.
    """
    draw_list = []

    for eid, sprite in sprites.items():
        if world.game.state.debug.debug_menu_items["actors_visible"]["value"] is False:
            if eid in world.actor:
                continue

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

    return [entry[3:] for entry in draw_list]