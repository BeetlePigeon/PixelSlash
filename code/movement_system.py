from support import norm, scale_vec_to_mag, tile_from_cpos, tile_center, get_tiles_traversed
from occupancy_utils import get_footprint_tiles, legal_tile, add_dynamic_occupancy, remove_dynamic_occupancy
from objects import Vec2i
from constants import WORLD_UNITS
from action_state_system import Action
from facing_utils import vector_to_facing_angle, interpolate_facing_angle


def movement_system(world):
    """
    Sequentially processes and applies movements by controller type for entities with enabled controllers.
    If an entity has its motion controller(s) disabled, it gets centered on its current tile.
    """
    process_push_controllers(world)
    process_walk_controllers(world)
    center_non_moving_entities(world)


def process_push_controllers(world):
    for actor, controller in world.push_controller.items():
        if not controller.enabled:
            continue

        elapsed = world.tick - controller.tick_started
        if elapsed >= controller.tick_duration:
            controller.reset()
            continue

        if elapsed >= controller.switch_tick:
            direction = Vec2i(-controller.direction.x, -controller.direction.y)
            budget = controller.push_speed
        else:
            direction = controller.direction
            budget = controller.pull_speed
        old_pos = world.transform[actor].cpos
        displacement = scale_vec_to_mag(direction, budget)
        new_pos = old_pos + displacement
        new_pos = nudge_past_boundary(new_pos, direction)
        new_tile = tile_from_cpos(new_pos)
        footprint = world.footprint[actor]
        center, wings = get_footprint_tiles(world.transform[actor].cpos, footprint)
        actor_tiles = {center, *wings}
        if legal_tile(world, new_tile, actor_tiles, footprint):
            if tile_from_cpos(new_pos) != tile_from_cpos(old_pos):
                remove_dynamic_occupancy(world, tile_from_cpos(old_pos), footprint)  # Remove footprint from old tile
                add_dynamic_occupancy(world, tile_from_cpos(new_pos), footprint)  # Add footprint at new tile
            world.transform[actor].cpos = new_pos
#                curr_angle = world.facing_angle[actor]
#                target_angle = vector_to_facing_angle(displacement)
#                world.facing_angle[actor] = interpolate_facing_angle(curr_angle, target_angle)


def process_walk_controllers(world):
    """
    Gets the immediate destination ('waypoints[0]' or 'nav.goal_tile_center') for each actor with an
    enabled walk_controller and moves towards it while legal to do so and budget remains.
    Records a block when the tick movement would enter an illegal position.
    Updates occupancy maps when applied movement transitions the actor into a new tile.
    """
    for actor in world.walk_controller:

        # Do not process walking for actors that are getting pushed.
        push_controller = world.push_controller.get(actor, None)
        if push_controller and push_controller.enabled:
            continue

        process_walk_controller(world, actor)


def process_walk_controller(world, actor):
    controller = world.walk_controller[actor]
    budget = controller.speed
    nav = world.navigation[actor]
    waypoints = nav.waypoints

    while controller.enabled and budget > 0 and waypoints and not nav.blocked:
        old_pos = world.transform[actor].cpos
        next_waypoint = waypoints[0]
        direction = next_waypoint - old_pos
        distance = norm(direction)
        if budget >= distance:
            displacement = direction
        else:
            displacement = scale_vec_to_mag(direction, budget)
        new_pos = old_pos + displacement
        # If position lands on - what DDA considers - a boundary between 2 or more tiles, nudge it forward
        # slightly so it belongs unambiguously to a single tile.
        new_pos = nudge_past_boundary(new_pos, direction)
        tiles_traversed = get_tiles_traversed(old_pos, new_pos)
        footprint = world.footprint[actor]
        center, wings = get_footprint_tiles(world.transform[actor].cpos, footprint)
        actor_tiles = {center, *wings}
        traversed_legal = all(legal_tile(world, tile, actor_tiles, footprint) for tile in tiles_traversed)
        if traversed_legal:
            # Direct line path is unobstructed
            if tile_from_cpos(new_pos) != tile_from_cpos(old_pos):
                remove_dynamic_occupancy(world, tile_from_cpos(old_pos), footprint)  # Remove footprint from old tile
                add_dynamic_occupancy(world, tile_from_cpos(new_pos), footprint)  # Add footprint at new tile
            world.transform[actor].cpos = new_pos
            curr_angle = world.facing_angle[actor]
            target_angle = vector_to_facing_angle(displacement)
            world.facing_angle[actor] = interpolate_facing_angle(curr_angle, target_angle)
            budget -= norm(displacement)
            if norm(next_waypoint - new_pos) == 0:
                waypoints.pop(0)
                if not waypoints:
                    nav.goal_center_reached = True
                    controller.enabled = False
        else:
            # Direct line path is obstructed, mark actor blocked. Navigation system handles block response.
            mark_walk_controller_blocked(world, actor)
            return


def nudge_past_boundary(pos: Vec2i, direction: Vec2i) -> Vec2i:
    """
    Takes the intended displacement and lengthens it slightly if it lies on a tile edge, so that the resulting
    movement gets DDA checked unambiguously.

    The ambiguity of tile edges is an artifact of how tiles are traversed by the DDA implementation. It could be fixed,
    but the fix is likely no cleaner than adding this nudge logic and this already has been tested and works so DON'T
    CHANGE IT.

    Example:
        nudge_past_boundary(
            pos = Vec2i(1024, 0)
            direction = Vec2i(130, 152)
        )
        -> Vec2i(1025, 0) which is no longer on the tile edge.
    """
    x = pos.x
    y = pos.y
    if x % WORLD_UNITS == 0:
        if direction.x > 0:
            x += 1
        elif direction.x < 0:
            x -= 1
    if y % WORLD_UNITS == 0:
        if direction.y > 0:
            y += 1
        elif direction.y < 0:
            y -= 1
    return Vec2i(x, y)


def mark_walk_controller_blocked(world, actor):
    """Updates the Navigator block state. navigation_system uses this state to build reroute waypoints next tick."""
    world.navigation[actor].blocked = True


def center_non_moving_entities(world):
    """
    Centers entities whose motion controllers are ALL disabled.
    Does NOT center entities who do not have any motion controller component.

    There is currently only one motion controller to check: walk_controller.
    When more controllers are added they need to be checked here.
    """
    for actor in world.actor:
        all_controllers_disabled = True

        walk_controller = world.walk_controller.get(actor, None)
        push_controller = world.push_controller.get(actor, None)

        if walk_controller and walk_controller.enabled:
            all_controllers_disabled = False

        if push_controller and push_controller.enabled:
            all_controllers_disabled = False

        if all_controllers_disabled:
            center_entity(world, actor)


def center_entity(world, actor):
    """Centers the actor at the tile its world units lie in."""
    world.transform[actor].cpos = tile_center(tile_from_cpos(world.transform[actor].cpos))