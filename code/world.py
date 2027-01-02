from support import tile_center, tile_from_cpos
from objects import Vec2i, Transform
from camera import Camera
from render_priority import RenderPriority
from occupancy_utils import add_dynamic_occupancy, remove_dynamic_occupancy, footprints
from native_wrapper import BlockerGrid
from action_states import ActionState
import numpy as np
from draw_system import build_sprite_instances
from skills import Skills


class World:
    """Container for the game world's entities, components, and map.

    Uses a lightweight entity-component architecture:
        - An entity is identified by a unique integer ID (eid).
        - Components store the data associated with an entity.
        - Systems read and modify components to implement game behavior.

    Components are stored in sets or dictionaries keyed by eid.
    A single entity may and almost always will belong to multiple component collections.

    World also owns the map, simulation tick counter, player entity ID, and camera.
    """
    def __init__(self, game, entity_manager):
        self.game = game
        self.entity_manager = entity_manager
        self.tick = 0

        # Component Setup
        """Entities only receive the components that are relevant to their behavior."""
        # Tag components
        self.actor = set()      # Entities such as the player and enemy characters.
        self.object = set()     # World objects that can be interacted with, distinct from actors/tiles.
        self.tile = set()       # Map floor tiles.

        # Gameplay components
        self.transform = {}             # World position and elevation.
        # transform[eid] -> Transform
        #
        # cpos: Current world position in longitudinal plane in world units.
        # prev_cpos: Position from the previous simulation state. Used
        #   for render interpolation. Gets updated at the start of each
        #   tick.
        # elevation: Height used to vertically offset the entity.
        self.facing_angle = {}            # The angle the actor is facing in degrees. -180 to 180 with 45 = visually S,
        #   90 visually SW, 135 visually W, etc.
        # facing_angle[1] -> 45          # Actor with eid 1 is facing angle 45 (facing visually south.)
        self.action_state = {}      # The action state of the actor.
        # action_state[eid] -> ActionState.IDLE
        self.goal = {}              # Current actor objective.
        self.footprint = {}         # The space occupying footprint of entity.
        self.walk_speed = {}        # The speed in world units per tick at which the actor walks towards its goal.
        self.ai = {}                # Controls which goals are generated for non-playable characters.
        self.walk_controller = {}    # What actors use to navigate to goal targets. Ephemeral. Given upon
        # entering Walk state and removed upon exiting. Handles local steering towards current navigation waypoint.
        self.push_controller = {}    # Actors getting pushed by the push ability have this component. Ephemeral.
        self.dash_controller = {}    # Actors actively dashing have this component. Ephemeral.
        self.skills = {}            # Skill slot bindings.
        # skills[eid] -> {
        #   0: "attack",    # Skill equipped to slot 1 (LMB for player)
        #   1: "block",     # Skill equipped to slot 2 (RMB for player)
        #   2: "dash",      # Skill equipped to slot 3 (which is spacebar for player)
        #   ...,            # And so on...
        # }

        # Presentation and interaction components
        self.clickbox = {}                 # Rectangles used for detecting mouse cursor overlap.
        # clickbox[eid] -> {
        #   "size": Vec2i(50, 50), # Clickbox (width, height) in pixels.
        #   "offset": Vec2i(0, 10), # Offsets the clickbox center from the entity.
        # }
        self.object_interact_range = {}     # Used for objects: specifies maximum tile distance away to interact with.
        self.sprite = {}        # Sprite asset and rendering properties.
        # sprite[eid] -> {
        #   "image_metadata": ...,  # Shared asset metadata: size, anchor, atlas_id, uv_region.
        #   "depth_offset": ...,    # Screen-pixel adjustment to sorting Y.
        #   "priority": ...,        # RenderPriority; breaks depth ties.
        # }
        self.terrain_sprite = {}  # Floor tile sprites.
        # terrain_sprite[eid] -> {
        #   "image_metadata": ...,  # Shared asset metadata: size, anchor, atlas_id, uv_region.
        #   "depth_offset": ...,    # Screen-pixel adjustment to sorting Y.
        #   "priority": ...,        # RenderPriority; breaks depth ties.
        # }
        # Initialize the map, occupancy grids, player, and camera variables
        self.player = None
        self.world_camera = Camera()
        self.map_tile_data = None
        self.map_width = None
        self.map_height = None
        # All blocker grids are dense contiguous C++ vectors keyed by tile. Each tile has a count >= 0.
        # For example, single_dynamic_blockers.get_count(3, 2) -> 1 corresponds to tile (3, 2) having count 1 so it is
        # blocked for entities having a 'single' shaped footprint.
        self.single_dynamic_blockers = None
        self.single_static_blockers = None
        self.plus_dynamic_blockers = None
        self.plus_static_blockers = None
        self.big_dynamic_blockers = None
        self.big_static_blockers = None


    def load_area(self, area_map):
        """
        Loads the area using the given area_map metadata.
        Loads map tile data, builds terrain sprite instances, spawns the player, centers the camera on the player, and
        spawns enemies.
        """
        # Loads map tiles and builds their collision and sprite instance data
        self.load_map_tiles(area_map["map_tiles"])
        terrain_instances = build_sprite_instances(self, self.terrain_sprite)
        terrain_instance_data = np.array(
            terrain_instances,
            dtype="float32"
        ).reshape(-1, 8)
        self.game.renderer.load_terrain_instances(terrain_instance_data)

        # Spawn the player
        self.player = self.spawn_player(area_map["player_spawn"])

        # Center the camera on the player
        self.world_camera.center_on(self.transform[self.player].cpos)

        # Debug
        self.debug_area_setup()


    def load_map_tiles(self, area_map):
        """Assigns map dimensions, creates BlockerGrids, updates static occupancy of blocked tiles, and assigns terrain
         sprite metadata."""
        self.map_tile_data = area_map
        self.map_width = len(self.map_tile_data[0])
        self.map_height = len(self.map_tile_data)
        self.single_dynamic_blockers = BlockerGrid(self.map_width, self.map_height)
        self.plus_dynamic_blockers = BlockerGrid(self.map_width, self.map_height)
        self.big_dynamic_blockers = BlockerGrid(self.map_width, self.map_height)
        self.single_static_blockers = BlockerGrid(self.map_width, self.map_height)
        self.plus_static_blockers = BlockerGrid(self.map_width, self.map_height)
        self.big_static_blockers = BlockerGrid(self.map_width, self.map_height)
        for y, row in enumerate(area_map):
            for x, tile_type in enumerate(row):
                tile = Vec2i(x, y)
                eid = self.entity_manager.create()
                self.tile.add(eid)
                if tile_type == 0:
                    image_metadata = self.game.asset_manager.image_metadata["block"]
                    self.add_static_occupancy(tile)
                elif tile_type == 1:
                    image_metadata = self.game.asset_manager.image_metadata["water"]
                self.transform[eid] = Transform(cpos=tile_center(tile), prev_cpos=tile_center(tile), elevation=0)
                self.terrain_sprite[eid] = {
                    "image_metadata": image_metadata,
                    "depth_offset": - image_metadata["size"][1] // 2, # Use the very top of the tile for depth sort.
                    "priority": RenderPriority.FLOOR,
                }



    def load_enemies(self, enemy_spawns):
        """Spawns enemies at the center of specified spawn tiles. Currently only used by the test harness scenarios."""
        small_spawns = enemy_spawns["small"]
        big_spawns = enemy_spawns["big"]

        for tile in small_spawns:
            self.spawn_small_enemy(tile)

        for tile in big_spawns:
            self.spawn_big_enemy(tile)


    def add_static_occupancy(self, tile):
        """
        Increments the static occupancy count of tiles affected by static blocking terrain being placed at (x, y) by 1.
        Tiles affected by this blockage are different for different footprint shapes hence. For example, placing a
        static blocking tile at (3, 3) also statically blocks the cardinally adjacent tiles (2, 3), (3, 2), (4, 3), and
        (3, 4) for entities having 'plus' footprints since standing at those tiles would cause illegal overlap.
        """
        self.single_static_blockers.update_count(tile.x, tile.y, 1)
        self.plus_static_blockers.update_count(tile.x, tile.y, 1)
        self.big_static_blockers.update_count(tile.x, tile.y, 1)
        for wing_offset in footprints["plus"]["wings"]:
            plus_tile = tile + wing_offset
            if self.plus_static_blockers.in_map_bounds(plus_tile.x, plus_tile.y):
                self.plus_static_blockers.update_count(plus_tile.x, plus_tile.y, 1)
        for wing_offset in footprints["big"]["wings"]:
            big_tile = tile + wing_offset
            if self.big_static_blockers.in_map_bounds(big_tile.x, big_tile.y):
                self.big_static_blockers.update_count(big_tile.x, big_tile.y, 1)


    def delete_entity(self, eid):
        """
        Removes the entity from all component maps. This should also remove all references to the entity so it is
        deleted from memory via Python garbage collection.

        NON-PLAYER ONLY! Player eid is never deleted, even during death. Handled separately.
        """
        if eid in self.footprint:
            tile = tile_from_cpos(self.transform[eid].cpos)
            footprint = self.footprint[eid]
            remove_dynamic_occupancy(self, tile, footprint)
        self.actor.discard(eid)
        self.transform.pop(eid, None)
        self.facing_angle.pop(eid, None)
        self.action_state.pop(eid, None)
        self.goal.pop(eid, None)
        self.footprint.pop(eid, None)
        self.walk_speed.pop(eid, None)
        self.ai.pop(eid, None)
        self.walk_controller.pop(eid, None)
        self.push_controller.pop(eid, None)
        self.dash_controller.pop(eid, None)
        self.skills.pop(eid, None)
        self.clickbox.pop(eid, None)
        self.sprite.pop(eid, None)


    def spawn_player(self, spawn_tile):
        """Spawns the player at the spawn_tile and gives it its components."""
        eid = self.entity_manager.create()

        self.actor.add(eid)
        self.transform[eid] = Transform(cpos=tile_center(spawn_tile), prev_cpos=tile_center(spawn_tile), elevation=0)
        self.facing_angle[eid] = 45
        self.action_state[eid] = ActionState(self.tick)
        self.footprint[eid] = "plus"
        self.walk_speed[eid] = 200
        add_dynamic_occupancy(self, spawn_tile, self.footprint[eid])
        self.skills[eid] = {
            0: Skills.ATTACK,
            1: Skills.SHOOT,
            2: Skills.PUSH,
            3: Skills.DASH,
        }
        self.sprite[eid] = {
            "image_metadata": self.game.asset_manager.image_metadata["player_idle_s_0"],
            "animation_set": "player",
            "depth_offset": 0,
            "priority": RenderPriority.ACTOR,
        }

        return eid


    def debug_area_setup(self):
        self.spawn_chest()


    def spawn_chest(self):
        """Spawns a chest. Prototype for testing interactable objects and interact goals."""
        eid = self.entity_manager.create()
        tile = Vec2i(28, 18)
        self.object.add(eid)
        self.add_static_occupancy(tile)
        self.transform[eid] = Transform(cpos=tile_center(tile), prev_cpos=tile_center(tile), elevation=0)
        image_metadata = self.game.asset_manager.image_metadata["chest"]
        self.clickbox[eid] = {
            "size": Vec2i(56, 80),
            "offset": Vec2i(0, 0),
        }
        self.object_interact_range[eid] = 2
        self.sprite[eid] = {
            "image_metadata": image_metadata,
            "depth_offset": 0,
            "priority": RenderPriority.CHEST,
        }


    def spawn_small_enemy(self, spawn_tile):
        """Spawns a small enemy at spawn_tile having 'plus' footprint and gives it its components."""
        if not self.plus_static_blockers.in_map_bounds(spawn_tile.x, spawn_tile.y):
            self.game.state.ui.output_message(
                f"Can not spawn small_enemy at tile ({spawn_tile.x}, {spawn_tile.y}): out of bounds.")
            return

        eid = self.entity_manager.create()
        self.actor.add(eid)
        self.transform[eid] = Transform(cpos=tile_center(spawn_tile), prev_cpos=tile_center(spawn_tile), elevation=0)
        self.facing_angle[eid] = 45
        self.action_state[eid] = ActionState(self.tick)
        self.footprint[eid] = "plus"
        self.walk_speed[eid] = 80
        add_dynamic_occupancy(self, spawn_tile, self.footprint[eid])
        self.ai[eid] = {
            "last_think": 0,
            "think_cooldown": 36,
        }
        self.skills[eid] = {
            0: Skills.ATTACK,
            1: Skills.SHOOT,
        }
        self.clickbox[eid] = {
            "size": Vec2i(56, 80),
            "offset": Vec2i(0, 0),
        }
        self.sprite[eid] = {
            "image_metadata": self.game.asset_manager.image_metadata["small_enemy_idle_s_0"],
            "animation_set": "small_enemy",
            "depth_offset": 0,
            "priority": RenderPriority.ACTOR,
        }


    def spawn_big_enemy(self, spawn_tile):
        """Spawns a big enemy at spawn_tile having 'big' footprint and gives it its components."""
        if not self.big_static_blockers.in_map_bounds(spawn_tile.x, spawn_tile.y):
            self.game.state.ui.output_message(
                f"Can not spawn big_enemy at tile ({spawn_tile.x}, {spawn_tile.y}): out of bounds.")
            return
        eid = self.entity_manager.create()

        self.actor.add(eid)
        self.transform[eid] = Transform(cpos=tile_center(spawn_tile), prev_cpos=tile_center(spawn_tile), elevation=0)
        self.facing_angle[eid] = 45
        self.action_state[eid] = ActionState(self.tick)
        self.footprint[eid] = "big"
        self.walk_speed[eid] = 50
        add_dynamic_occupancy(self, spawn_tile, self.footprint[eid])
        self.ai[eid] = {
            "last_think": 0,
            "think_cooldown": 36,
        }
        self.skills[eid] = {
            0: Skills.ATTACK,
            1: Skills.SHOOT,
        }
        self.clickbox[eid] = {
            "size": Vec2i(56, 80),
            "offset": Vec2i(0, 0),
        }
        self.sprite[eid] = {
            "image_metadata": self.game.asset_manager.image_metadata["big_enemy_idle_s_0"],
            "animation_set": "big_enemy",
            "depth_offset": 0,
            "priority": RenderPriority.ACTOR,
        }