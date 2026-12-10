from objects import Vec2i
from coordinates import world_to_screen
import numpy as np
from profiling.profiler import timed
import time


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
    whatsoever. It just calculates a temporary rendering position."""
    return Vec2i(
        round(prev.x + (curr.x - prev.x) * alpha),
        round(prev.y + (curr.y - prev.y) * alpha),
    )

@timed
def sprite_system(world, renderer, render_alpha):
    """
    Submits a batch of depth-ordered sprite data to the renderer.
    Sprites are rendered in back-to-front order. Each entity with a Sprite component must also have a Transform.

    Rendering occurs in these stages:
        1. Calculate interpolated sprite positions and sorting keys.
        2. Sort sprites by depth, using priority for tie-breaks, and eid for secondary tie-breaks.
        3. Construct sprite instance data.
        4. Submit the batch to the renderer (does one call for the entire batch - juicy.)

    Sorting key:
        (depth, priority, eid)

        depth:
            Projected world-position Y plus the sprite's depth_offset.
            Lower values render first.

        priority:
            RenderPriority enum. Resolves ties between equal depth sprites.

        eid:
            Deterministic final tie-breaker.

    Sprite placement is independent of sorting:
        - The image anchor offsets the image from the projected cpos.
        - Elevation offsets the drawn image vertically.
        - Neither directly changes the sorting depth.

    Args:
        world: World containing components, entities, and camera.
        renderer: game.renderer object.
        render_alpha: Interpolation fraction between simulation ticks.
    """
    viewport_size = world.game.display.internal_size
    draw_list = []

    timings = {}
    start = time.perf_counter_ns()
    for eid, sprite in world.sprite.items():
        transform = world.transform[eid]

        if eid not in world.tile:
            # Interpolate between simulation positions for smooth rendering.
            interp_cpos = interpolate_cpos(transform.prev_cpos, transform.cpos, render_alpha)
        else:
            # Tiles are static so interpolating position does no work.
#            interp_cpos = interpolate_cpos(transform.prev_cpos, transform.cpos, render_alpha)
            interp_cpos = transform.cpos

        # Project the entity's longitudinal plane world position into screen space.
        # Elevation and sprite anchor offsetting have not been applied yet.
        screen_pos = world_to_screen(
            interp_cpos,
            world.world_camera.position,
            viewport_size
        )

        # Asset metadata provides its anchor (pixel offset) for proper depth sorting.
        sprite_data = sprite["image_metadata"]
        sprite_offset = sprite_data["anchor"].value

        # Depth determines back-to-front ordering.
        # Priority only matters for tiebreaking between sprites of identical depth.
        depth = screen_pos.y + sprite["depth_offset"]
        priority = sprite["priority"]

        # Image placement is calculated separately from sorting.
        # The anchor aligns the artwork with the entity's world position.
        # Positive elevation moves the artwork upward on the screen.
        x= screen_pos.x + sprite_offset.x
        y= screen_pos.y + sprite_offset.y - transform.elevation
        w, h = sprite_data["size"]

        # Store the sorting key and the data needed to draw the image.
        draw_list.append((
            depth, priority, eid,
            x, y, w, h,
            *sprite_data["uv_region"]
        ))
    timings[0] = time.perf_counter_ns() - start

    start = time.perf_counter_ns()
    # Sort by depth, tie-break by priority, secondary and final deterministic tie-break by eid.
    draw_list.sort(key=lambda r: (r[0], r[1], r[2]))
    timings[1] = time.perf_counter_ns() - start

    if not draw_list:
        return

    start = time.perf_counter_ns()
    instances = np.array(
        [entry[3:] for entry in draw_list],
        dtype="float32"
    )
    timings[2] = time.perf_counter_ns() - start
#    print(f"{[timing / 1_000_000 for timing in timings.values()]}")
    renderer.draw_sprites(instances)