from constants import WORLD_UNITS
from occupancy_utils import get_footprint_tiles
from objects import Vec2i
from support import python_to_native_vec
from native_wrapper import native_bounded_a_star, native_multigoal_a_star


def tiles_to_positions(path):
    """Turns the list of tiles into a list of tile centers."""
    return [Vec2i(WORLD_UNITS // 2 + tile.x * WORLD_UNITS, WORLD_UNITS//2 + tile.y * WORLD_UNITS) for tile in path]


def bounded_a_star(world, actor, start_tile, target_tile, footprint, bounds):
    """
    Uses the native bounded A* to look for a path to the best tile towards the goal within the bounds.

    Returns a list of Vec2i tile coordinates, including the start tile. Empty list indicates search failure.
    """
    if footprint == "single":
        static_blockers = world.single_static_blockers
        dynamic_blockers = world.single_dynamic_blockers
    elif footprint == "plus":
        static_blockers = world.plus_static_blockers
        dynamic_blockers = world.plus_dynamic_blockers
    elif footprint == "big":
        static_blockers = world.big_static_blockers
        dynamic_blockers = world.big_dynamic_blockers
    native_start = python_to_native_vec(start_tile)
    native_target_tile = python_to_native_vec(target_tile)
    center, wings = get_footprint_tiles(world.transform[actor].cpos, footprint)
    actor_tiles = {center, *wings}
    native_actor_tiles = [python_to_native_vec(tile) for tile in actor_tiles]
    min_bound, max_bound = python_to_native_vec(bounds[0]), python_to_native_vec(bounds[1])
    native_path_result = native_bounded_a_star(static_blockers, dynamic_blockers, native_start, native_target_tile,
                                               native_actor_tiles, min_bound, max_bound)
    return tiles_to_positions(native_path_result)


def multigoal_a_star(world, actor, start_tile, goals, central_tile, footprint, expansions, weight):
    """
    Uses the native multigoal A* to look for a path to the best goal tile based on the weighted heuristic.

    Returns a list of Vec2i tile coordinates, including the start tile. Empty list indicates search failure.
    """
    if footprint == "single":
        static_blockers = world.single_static_blockers
        dynamic_blockers = world.single_dynamic_blockers
    elif footprint == "plus":
        static_blockers = world.plus_static_blockers
        dynamic_blockers = world.plus_dynamic_blockers
    elif footprint == "big":
        static_blockers = world.big_static_blockers
        dynamic_blockers = world.big_dynamic_blockers
    native_start = python_to_native_vec(start_tile)
    native_goals = [python_to_native_vec(goal) for goal in goals]
    native_central_tile = python_to_native_vec(central_tile)
    center, wings = get_footprint_tiles(world.transform[actor].cpos, footprint)
    actor_tiles = {center, *wings}
    native_actor_tiles = [python_to_native_vec(tile) for tile in actor_tiles]
    native_path_result = native_multigoal_a_star(static_blockers, dynamic_blockers, native_start, native_goals,
                                   native_central_tile, native_actor_tiles, expansions, weight)
    return tiles_to_positions(native_path_result)