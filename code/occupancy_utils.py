from support import Vec2i, tile_from_cpos
from native_wrapper import native_legal_tile


footprints = {
    "single": {
        "wings": (),
    },

    "plus": {
        "wings": (
            Vec2i(1, 0),
            Vec2i(-1, 0),
            Vec2i(0, 1),
            Vec2i(0, -1),
        ),
    },

    "big": {
        "wings": (
            Vec2i(1, 0),
            Vec2i(-1, 0),
            Vec2i(0, 1),
            Vec2i(0, -1),
            Vec2i(1, 1),
            Vec2i(-1, 1),
            Vec2i(1, 1),
            Vec2i(1, -1),
            Vec2i(2, 0),
            Vec2i(-2, 0),
            Vec2i(0, 2),
            Vec2i(0, -2),
        ),
    }
}


def get_footprint_tiles(pos: Vec2i, footprint: str) -> tuple[Vec2i, list[Vec2i]]:
    """
    Returns the center tile and list of wing tiles of the actor's footprint at position 'pos'.

    'pos': Actor's world position.
    'footprint': Actor's occupancy footprint. Is either 'single' or 'plus'.
    """
    center = tile_from_cpos(pos)
    wing_offsets = footprints[footprint]["wings"]

    wings = []

    for offset in wing_offsets:
        wings.append(center + offset)

    return center, wings


def legal_tile(world, tile, actor_tiles, footprint):
    """
    Determines whether the actor footprint can legally occupy 'tile' (position in tile coordinates.)
    Uses the native C++ implementation to check as blocker grids are contained there.

    'actor_tiles': Tiles to which the actor contributes a blocker count in its own footprint-specific
     dynamic blocker grid. Used to exclude the actor's own occupancy.
    'footprint': Either 'single' or 'plus'.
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
    own_blocker = tile in actor_tiles

    return native_legal_tile(static_blockers, dynamic_blockers, tile.x, tile.y, own_blocker)


def add_dynamic_occupancy(world, tile: Vec2i, footprint: str) -> None:
    update_dynamic_occupancy(world, tile, footprint, 1)


def remove_dynamic_occupancy(world, tile: Vec2i, footprint: str) -> None:
    update_dynamic_occupancy(world, tile, footprint, -1)


def update_dynamic_occupancy(world, tile: Vec2i, footprint: str, delta: int) -> None:
    """
    Updates the dynamic occupancy grids based on the given footprint being placed at 'tile'.

    A 'single' footprint at tile (x, y) blocks placement for both 'single' and 'plus' entities at (x, y) and also
     'plus' entities at each cardinally adjacent tile to (x, y).
    A 'plus' footprint at tile (x, y) blocks placement for both 'single' and 'plus' entities at (x, y) and also
     'single' and 'plus' entities at each cardinally adjacent tile to (x, y).

    The dynamic occupancy count for any tile cannot be less than 0.

    'tile': The tile where the actor's footprint to be added or removed is centered.
    'footprint': Either "single" or "plus".
    'delta': Either 1 for adding occupancy or -1 for removing occupancy.
    """
    if footprint == "single":
        world.single_dynamic_blockers.update_count(tile.x, tile.y, delta)

        world.plus_dynamic_blockers.update_count(tile.x, tile.y, delta)
        wing_offsets = footprints["plus"]["wings"]
        for wing_offset in wing_offsets:
            wing_tile = tile + wing_offset
            world.plus_dynamic_blockers.update_count(wing_tile.x, wing_tile.y, delta)

        world.big_dynamic_blockers.update_count(tile.x, tile.y, delta)
        wing_offsets = footprints["big"]["wings"]
        for wing_offset in wing_offsets:
            wing_tile = tile + wing_offset
            world.big_dynamic_blockers.update_count(wing_tile.x, wing_tile.y, delta)

    elif footprint == "plus":
        world.single_dynamic_blockers.update_count(tile.x, tile.y, delta)

        world.plus_dynamic_blockers.update_count(tile.x, tile.y, delta)
        wing_offsets = footprints["plus"]["wings"]
        for wing_offset in wing_offsets:
            wing_tile = tile + wing_offset
            # Single cannot stand orthogonally adjacent to plus either
            world.single_dynamic_blockers.update_count(wing_tile.x, wing_tile.y, delta)
            world.plus_dynamic_blockers.update_count(wing_tile.x, wing_tile.y, delta)

        world.big_dynamic_blockers.update_count(tile.x, tile.y, delta)
        wing_offsets = footprints["big"]["wings"]
        for wing_offset in wing_offsets:
            wing_tile = tile + wing_offset
            world.single_dynamic_blockers.update_count(wing_tile.x, wing_tile.y, delta)

    elif footprint == "big":
        world.single_dynamic_blockers.update_count(tile.x, tile.y, delta)
        world.plus_dynamic_blockers.update_count(tile.x, tile.y, delta)
        world.big_dynamic_blockers.update_count(tile.x, tile.y, delta)
        wing_offsets = footprints["big"]["wings"]
        for wing_offset in wing_offsets:
            wing_tile = tile + wing_offset
            world.single_dynamic_blockers.update_count(wing_tile.x, wing_tile.y, delta)
            world.plus_dynamic_blockers.update_count(wing_tile.x, wing_tile.y, delta)
            world.big_dynamic_blockers.update_count(wing_tile.x, wing_tile.y, delta)