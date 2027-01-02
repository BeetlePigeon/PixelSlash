from action_state_system import action_state_system
from snapshot_system import snapshot_system
from ai_system import ai_system
from navigation_system import navigation_system
from movement_system import movement_system
from goal_utils import set_goal
from goal_resolution_system import goal_resolution_system
from draw_system import draw_system, interpolate_cpos
from objects import Vec2i
from coordinates import world_to_projected, screen_to_world
from clickbox_utils import get_clickbox_rect
from goal_utils import Goal
import pygame
from support import tile_center, tile_from_cpos
from gameplaystate_ui import GameplayUI
from animation_system import animation_system
from skill_utils import try_start_skill
from debug import Debug
from profiling import profiler


class State:
    """
    FSM for the game state.
    States:
        StateGameplay: main gameplay loop state.
    """
    def __init__(self, game):
        self.game = game

        # Internal state machine setup
        self.done = False
        self.quit = False
        self.next_state = None
        self.persist = {}


    def startup(self, persistent):
        self.persist = persistent


    def update(self, input_state):
        pass


    def draw(self, render_alpha):
        pass


class StateGameplay(State):
    """The game's state corresponding to the main game loop where combat, etc. occurs."""
    def __init__(self, game):
        super().__init__(game)
        self.ui = GameplayUI(game)
        self.debug = Debug(game)
        profiler.game_state_object = self   # For profiling performance, don't remove this


    def build_player_intents(self, input_state):
        """Routes player inputs through the appropriate handlers."""
        shift_held = False
        keys_held = input_state.keys
        if keys_held[pygame.K_LSHIFT] or keys_held[pygame.K_RSHIFT]:
            shift_held = True

        lmb = 1 in input_state.mouse_pressed
        rmb = 3 in input_state.mouse_pressed

        if lmb:
            self.handle_click("LMB", input_state.mouse_pos, shift_held)
        if rmb:
            self.handle_click("RMB", input_state.mouse_pos, shift_held)

        if input_state.keys_pressed:
            for key in input_state.keys_pressed:
                self.handle_key_press(key, input_state.mouse_pos, shift_held)


    def handle_click(self, mouse_button, mouse_screen_pos, shift_held):
        """
        Filters left click and shift + left click player inputs through UI elements and unconsumed inputs are processed
         as skill inputs.
        """
        consumed = self.mouse_over_ui(mouse_screen_pos, mouse_button)

        if not consumed:
            self.process_skill_input(self.game.world, mouse_button, mouse_screen_pos, shift_held)


    def handle_key_press(self, key, mouse_screen_pos, shift_held):
        """Filters key press player inputs through UI elements and unconsumed inputs are processed as skill inputs."""
        if self.ui.player_text_panel_open:
            self.ui.handle_key_input(key, shift_held)
            return

        consumed = self.mouse_over_ui(mouse_screen_pos, key)

        if not consumed:
            if key == pygame.K_RETURN:
                self.ui.player_text_panel_open = True
                return

            button = key
            self.process_skill_input(self.game.world, button, mouse_screen_pos, shift_held)


    def mouse_over_ui(self, screen_pos, button):
        """Filters inputs if mouse is over a UI element that consumes it."""
        consumed = False
        for widget, widget_data in self.ui.widgets.items():
            origin = widget_data["render_position"]
            size = widget_data["clickbox_size"]
            if origin.x <= screen_pos[0] <= (origin + size).x and origin.y <= screen_pos[1] <= (origin + size).y:
                consumed = self.ui.handle_ui_interaction(widget, button)
                if consumed:
                    break
        return consumed


    def process_skill_input(self, world, button, mouse_screen_pos, shift_held):
        player = world.player
        mouse_world_pos = screen_to_world(
            Vec2i(mouse_screen_pos[0], mouse_screen_pos[1]),
            world.world_camera.position,
            self.game.display.internal_size
        )
        target = self.get_hovered_target(mouse_screen_pos)

        bindings = {
            "LMB": 0,
            "RMB": 2,
            pygame.K_SPACE: 3,
        }
        if button not in bindings.keys():
            return

        skill_index = bindings[button]
        skill = world.skills[player][skill_index]
        approach = not shift_held and skill.approach
        force_skill_use = shift_held or (approach is False and button != "LMB")

        if force_skill_use or target in world.actor:
            success = try_start_skill(world, player, skill, position=mouse_world_pos, target=target, approach=approach)
        elif target in world.object:
            goal = Goal.interact(world=world, target=target)
            set_goal(world, actor=player, goal=goal)
        else:
            walk_destination = tile_center(tile_from_cpos(mouse_world_pos))
            goal = Goal.walk(position=walk_destination)
            set_goal(world, actor=player, goal=goal)


    def get_hovered_target(self, mouse_pos):
        """
        Returns the first entity that has a clickbox under the mouse cursor or None if there aren't any.
        Not implemented yet: sort overlapping clickboxes correctly instead of first eid returned.
        """
        world = self.game.world
        for eid, clickbox_dict in sorted(world.clickbox.items()):
            clickbox_rect = get_clickbox_rect(world, eid, clickbox_dict)
            if clickbox_rect.collidepoint(mouse_pos):
                return eid

        return None


    def update(self, input_state):
        """The main update loop for the game simulation. All combat and gameplay logic updates through here."""
        # Setup: advance the simulation and snapshot entity positions for interpolated position sprite rendering.
        self.game.world.tick += 1
        snapshot_system(self.game.world)

        # Phase 1: Update action states for actors.
        action_state_system(self.game.world)

        # Phase 2: Generate player and AI intents, and process them into goals.
        self.build_player_intents(input_state)
        ai_system(self.game.world)

        # Phase 3: Maintain navigation waypoints towards goals.
        navigation_system(self.game.world)

        # Phase 4: Apply movements based on active controllers.
        movement_system(self.game.world)

        # Phase 5: Perform goal actions when in range.
        goal_resolution_system(self.game.world)

        # Phase 6: Update animations for dynamic sprites.
        animation_system(self.game.world)

        # Cleanup: remove destroyed entities from component groups.
        self.game.entity_manager.cleanup(self.game.world)

        # Update debug elements.
        self.debug.update()


    def draw(self, render_alpha):
        """
        Center the camera on the player's interpolated position, calculate the camera offset, and invoke the sprite
         system.
        """
        world = self.game.world
        viewport_size = self.game.display.internal_size

        # Get the player's position at the moment being rendered.
        player_transform = world.transform[world.player]
        player_render_pos = interpolate_cpos(player_transform.prev_cpos, player_transform.cpos, render_alpha)

        # Center the camera on the player's DRAWN position.
        world.world_camera.center_on(player_render_pos)

        # Project the camera position into isometric pixel space.
        camera_x, camera_y = world_to_projected(world.world_camera.position)

        # Calculate the shared camera translation and viewport shift.
        camera_offset = (viewport_size.x // 2 - camera_x, viewport_size.y // 2 - camera_y)
        world.game.renderer.set_camera_offset(camera_offset)

        # Render static terrain and then depth-sorted non-terrain sprites and then text and UI.
        draw_system(world, self.game.renderer, render_alpha)