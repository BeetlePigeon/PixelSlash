from objects import Vec2i
from occupancy_utils import legal_tile, get_footprint_tiles
from support import tile_from_cpos, tile_center, chebyshev_distance, get_tiles_traversed
from goal_utils import in_range_of_goal, all_tiles_in_completion_range, GoalMode
from a_star import bounded_a_star, multigoal_a_star
from action_states import Walk
from constants import WORLD_UNITS


# Navigation parameters
player_engagement_buffer = 20 # Added to goal completion range to produce minimum tile distance threshold before
# an A* search will run for the player.
npc_engagement_buffer = 8 # Added to goal completion range to produce minimum tile distance threshold before
# an A* search will run for an NPC.
initial_waypoints_player_engagement_threshold = 22 # If player is this many tiles or fewer to goal, then engagement
# waypoints are generated instead of avoidance.
initial_waypoints_npc_engagement_threshold = 10 # If NPC is this many tiles or fewer to goal, then engagement
# waypoints are generated instead of avoidance.
stale_threshold = 240 # The number of ticks since an actor has requested a pathfind before the request is
# considered stale and discarded.
stale_tile_range = 9 # The max tile distance a target can be from the nav's stored goal tile before the goal
# tile is considered stale and needs to be refreshed.


# A* parameters
player_engagement_max_expansions = 1100 # Maximum number of nodes to expand while searching for a path to an
# engagement tile.
player_engagement_weight = 0 # Balancing knob used for multi-goal A* heuristic: higher weight prefers tiles
# closer to the target while lower weight prefers tiles closer to the actor.
player_strategic_avoidance_radius = 5 # Radius = 5 -> pathfind returns path to the tile closest to the target checking
# only the 11 x 11 box centered on the actor.

npc_engagement_max_expansions = 700 # Maximum number of nodes to expand while searching for a path to an
# engagement tile.
npc_engagement_weight = 2.1 # Balancing knob used for multi-goal A* heuristic: higher weight prefers tiles
# closer to the target while lower weight prefers tiles closer to the actor.

npc_strategic_avoidance_radius = 3 # Radius = 3 -> pathfind returns path to the closest tile to target checking only
# the 7 x 7 box centered on the actor.


def navigation_system(world):
    """
    'navigation_system' creates waypoints for new goals and either regenerates waypoints or records Navigator failure
    in the case of a stale target or blocked navigation.

    Waypoints generated are based on the actor, target's current position, and completion range of the goal action.

    Navigator object contains the state of the route such as waypoints and blockage information,
     while navigation_system owns the navigation logic.

    The navigator object is tied to the active goal. When a new goal is created, the navigator state is refreshed.
    Due to this injective relationship it would make sense to make the navigator an attribute of the goal object, but
     things work fine as is so... whatever.¯|_(ツ)_/¯
    """
    for actor, goal in list(world.goal.items()):
        nav = world.goal[actor].navigator
        in_range = in_range_of_goal(world, actor)

        if goal.approach is False:
            continue

        if nav.goal_center_reached and in_range:
            continue

        if nav.blocked:
            waypoints = reroute_waypoints(world, actor)
            if waypoints:
                if len(waypoints) > 1:
                    waypoints[0] = realignment_waypoint(world, actor, waypoints[1]) # Mitigates jitter from bumping actors
                waypoints = smooth_waypoints(world, actor, waypoints)
                nav.waypoints = waypoints
                nav.blocked = False
                new_goal_tile_center = waypoints[-1]
                if new_goal_tile_center != nav.goal_tile_center:
                    nav.goal_tile_center = new_goal_tile_center
                    nav.goal_center_reached = False
            else:
                mark_navigation_failure(nav)
            continue

        if not nav.initial_route_planned:
            nav.initial_route_planned = True
            plan_initial_route(world, actor, nav)
            continue

        elif route_is_stale(world, actor):
            plan_initial_route(world, actor, nav)
            continue


def plan_initial_route(world, actor, nav):
    """
    Requests initial waypoints for a new goal and if successful requests Walk action state and assigns goal_tile_center.
    If no waypoints, this indicates a path search failure.
    """
    nav.goal_center_reached = False
    nav.goal_tile_center = goal_tile_center(world, actor)
    waypoints = initial_waypoints(world, actor)
    waypoints = smooth_waypoints(world, actor, waypoints)
    if waypoints:
        nav.goal_tile_center = waypoints[-1]  # Make sure the goal tile syncs to the path destination
        nav.waypoints = waypoints
        world.action_state[actor].request_transition(world, actor, Walk())
    else:
        mark_navigation_failure(nav)


def initial_waypoints(world, actor):
    """Attempts to build initial waypoints for a new goal. Empty waypoints indicates a path search failure. """
    goal = world.goal[actor]
    current_tile = tile_from_cpos(world.transform[actor].cpos)
    footprint = world.footprint[actor]

    if actor == world.player:
        if goal.mode == GoalMode.WALK:
            goal_tile = tile_from_cpos(goal.position)
            if chebyshev_distance(current_tile, goal_tile) <= initial_waypoints_player_engagement_threshold:
                waypoints = engagement_waypoints(world, actor, current_tile, goal_tile, footprint, player=True)
            else:
                waypoints = avoidance_waypoints(world, actor, current_tile, goal_tile, footprint, player=True)
        elif goal.mode == GoalMode.INTERACT or goal.mode == GoalMode.USE_SKILL:
            target_tile = tile_from_cpos(world.transform[goal.target].cpos)
            waypoints = engagement_waypoints(world, actor, current_tile, target_tile, world.footprint[actor], player=True)

    else:
        if goal.mode == GoalMode.WALK:
            goal_tile = tile_from_cpos(goal.position)
            waypoints = engagement_waypoints(world, actor, current_tile, goal_tile, footprint)
        elif goal.mode == GoalMode.INTERACT or goal.mode == GoalMode.USE_SKILL:
            target_tile = tile_from_cpos(world.transform[goal.target].cpos)
            if chebyshev_distance(current_tile, target_tile) <= initial_waypoints_npc_engagement_threshold:
                waypoints = engagement_waypoints(world, actor, current_tile, target_tile, footprint)
            else:
                waypoints = avoidance_waypoints(world, actor, current_tile, target_tile, footprint)

    return waypoints


def mark_navigation_failure(navigator):
    navigator.failed = True
    navigator.waypoints.clear()


def reroute_waypoints(world, actor):
    """
    Determines if a reroute is appropriate, and if it is, builds waypoints using A*. An empty list indicates
     that a reroute is not allowed or that the path search failed.
    Reroutes being appropriate are a function of the actor and goal. In particular, the player has different rules
     for when reroutes are allowed compared to other NPCS.
    Reroute waypoints are tile centers in world units, but realignment waypoints can be off-center.
    """
    current_tile = tile_from_cpos(world.transform[actor].cpos)
    goal = world.goal[actor]
    footprint = world.footprint[actor]

    if actor == world.player:
        # Walk goals should fail when blocked.
        if goal.mode == GoalMode.WALK:
            return []

        # Targeted goals should rebuild waypoints when blocked.
        else:
            target_tile = tile_from_cpos(world.transform[goal.target].cpos)
            waypoints = engagement_waypoints(world, actor, current_tile, target_tile, footprint, player=True)
            return waypoints

    elif actor != world.player:
        # NPC walk goals should have waypoints rebuilt when blocked.
        if goal.mode == GoalMode.WALK:
            goal_tile = tile_from_cpos(goal.position)
            waypoints = engagement_waypoints(world, actor, current_tile, goal_tile, footprint)
            return waypoints
        # When blocked, NPC targeted goals should rebuild using avoidance when far or engagement waypoints when close.
        else:
            engagement_range = goal.completion_range + npc_engagement_buffer
            target_tile = tile_from_cpos(world.transform[goal.target].cpos)
            if chebyshev_distance(current_tile, target_tile) <= engagement_range:
                waypoints = engagement_waypoints(world, actor, current_tile, target_tile, footprint)
                return waypoints
            else:
                waypoints = avoidance_waypoints(world, actor, current_tile, target_tile, footprint)
                return waypoints


def realignment_waypoint(world, actor, next_waypoint):
    """
    Creates a waypoint within the actor's tile that allows them to align with their next waypoint so traversal
    is guaranteed (barring new dynamic obstructions).
    For example if an actor is moving south in tile (0, 0) and gets obstructed (e.g. at (512, 812)) and the first
    reroute waypoint is the center of the southeast adjacent tile, then traversing from the current actor's position
    may re-encounter the south blocked tile. This is due to the path searches only checking placement legality,
    not LOS. The realignment waypoint created would be 300 units southeast of the current tile center. This guarantees
    that the actor upon reaching this waypoint is lined up perfectly to transition to the next waypoint.

    This not only helps congestion but visually drastically reduces stuttering from actors bumping into each other.
    This is a very useful fix! DO NOT REMOVE.
    """
    curr_pos = world.transform[actor].cpos
    curr_tile = tile_from_cpos(curr_pos)
    center = tile_center(curr_tile)

    offset = curr_pos - center
    direction = tile_from_cpos(next_waypoint) - curr_tile

    progress = max(0, offset.x * direction.x, offset.y * direction.y)
    progress = min(progress, WORLD_UNITS // 2 - 1)

    return center + direction * progress


def is_walkable(world, actor, start, end):
    """
    Does a LOS check using get_tiles_traversed and checks those tiles for legality, then returns True if
    the entire set is legal which indicates that an actor can move from (center of) start tile to end tile.
    Used for path smoothing. Since actors are often off-center, realignment waypoint ensures that they can actually
    reach the next of the smoothed waypoints.
    """
    traversed = get_tiles_traversed(start, end, check_corners=True)
    footprint = world.footprint[actor]
    center, wings = get_footprint_tiles(world.transform[actor].cpos, footprint)
    actor_tiles = {center, *wings}
    return all(legal_tile(world, tile, actor_tiles, footprint) for tile in traversed)


def smooth_waypoints(world, actor, waypoints):
    """
    Uses LOS algorithm in is_walkable to greedily smooth the path and reduce total number of waypoints.
    This also allows actors to try and move between tile centers of tiles that are non-adjacent.
    """
    if len(waypoints) <= 1:
        return waypoints

    curr_pos = world.transform[actor].cpos
    waypoints = [curr_pos] + waypoints
    smoothed = []
    current_idx = 0

    while current_idx < len(waypoints) - 1:
        next_idx = len(waypoints) - 1
        while next_idx > current_idx + 1:
            if is_walkable(world, actor, waypoints[current_idx], waypoints[next_idx]):
                break
            next_idx -= 1

        smoothed.append(waypoints[next_idx])
        current_idx = next_idx

    return smoothed


def engagement_waypoints(world, actor, start_tile, target_tile, footprint, player=False):
    """
    Uses multiple goal A* (unbounded) to find a path to a viable engagement position.
    max_expansions: the maximum number of nodes that may be expanded during the path search.
    weight: a tuning parameter that is used to determine preference in goal tile. Higher values prefers tiles
     closer to the target while lower values prefers tiles closer to the actor.
    """
    if player:
        max_expansions = player_engagement_max_expansions
        weight = player_engagement_weight
    else:
        max_expansions = npc_engagement_max_expansions
        weight = npc_engagement_weight

    potential_goals = all_tiles_in_completion_range(world, actor)
    waypoints = multigoal_a_star(
        world, actor, start_tile, potential_goals, target_tile, footprint, max_expansions, weight)
    return waypoints


def avoidance_waypoints(world, actor, start_tile, target_tile, footprint, player=False):
    """
    Uses bounded single goal A* to find a path to the tile that is closest to the goal tile within the bounded box.

    player_strategic_avoidance_radius defines the radius of the bounding box around the player to check.
    npc_strategic_avoidance_radius defines the radius of the bounding box around the player to check.
    """
    if player:
        radius = player_strategic_avoidance_radius
    else:
        radius = npc_strategic_avoidance_radius

    bounds = (
        Vec2i(start_tile.x - radius, start_tile.y - radius),
        Vec2i(start_tile.x + radius, start_tile.y + radius),
    )
    waypoints = bounded_a_star(world, actor, start_tile, target_tile, footprint, bounds)
    if waypoints:
        # Avoidance waypoints don't connect to the goal tile so manually add it as the last waypoint.
        waypoints.append(world.goal[actor].navigator.goal_tile_center)
    return waypoints


def route_is_stale(world, actor) -> bool:
    """
    Determines if the actor's navigation route is stale.
    The route is considered stale if the goal tile center is now outside of goal completion range.
    """
    goal = world.goal[actor]

    if goal.mode == GoalMode.WALK:
        # Walk goal targets are immutable. The goal tile never changes.
        return False

    stored_goal_tile = tile_from_cpos(world.goal[actor].navigator.goal_tile_center)
    actual_target_tile = tile_from_cpos(world.transform[goal.target].cpos)
    tile_delta = chebyshev_distance(stored_goal_tile, actual_target_tile)
    return tile_delta > stale_tile_range or tile_delta > goal.completion_range


def goal_tile_center(world, actor) -> Vec2i | None:
    """
    Returns the goal tile center for the actor's goal: the center of the tile closest to the actor that is also
     in completion range of the target.

    Actors navigate towards the goal tile center when there are no other waypoints.
    """
    goal = world.goal[actor]
    if goal.mode == GoalMode.WALK:
        gtc = goal.position
    else:
        goal_tile = get_closest_in_range_tile(world, actor, goal.target, goal.completion_range)
        gtc = tile_center(goal_tile)
    return gtc


def get_closest_in_range_tile(world, actor, target, tile_range):
    """
    Finds the closest tile to the target that is in completion range of the goal.

    Does not check this closest tile for legality. Navigation handles rerouting to a valid location if this closest tile
    turns out to be blocked.
    """
    actor_tile = tile_from_cpos(world.transform[actor].cpos)
    target_tile = tile_from_cpos(world.transform[target].cpos)

    if actor_tile.y > target_tile.y + tile_range:
        y = target_tile.y + tile_range
    elif actor_tile.y < target_tile.y - tile_range:
        y = target_tile.y - tile_range
    else:
        y = actor_tile.y

    if actor_tile.x > target_tile.x + tile_range:
        x = target_tile.x + tile_range
    elif actor_tile.x < target_tile.x - tile_range:
        x = target_tile.x - tile_range
    else:
        x = actor_tile.x
    return Vec2i(x, y)