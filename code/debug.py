import pygame
from controllers import PushController
from objects import Vec2i
from support import tile_from_cpos, chebyshev_distance
from coordinates import world_to_screen, screen_to_world
from pathlib import Path


class Debug:
    def __init__(self, game):
        self.game = game
        font_path = Path(__file__).resolve().parent.parent
        self.label_font = pygame.font.Font(font_path / "fonts" / "roboto.ttf", 16)
        self.debug_font = pygame.font.Font(None, 18)

        render_size = self.game.display.internal_size
        self.debug_surface = pygame.Surface((render_size.x, render_size.y), pygame.SRCALPHA)

        self.display_debug_movement_visuals = True


    def process_debug_inputs(self, input_state):
        if self.game.state.ui.player_text_panel_open:
            return

        if input_state.keys_pressed:
            for key in input_state.keys_pressed:
                if key == pygame.K_p:
                    self.game.sim_paused = not self.game.sim_paused
                if key == pygame.K_o and self.game.sim_paused:
                    self.game.single_tick_step_requested = True
                if key == pygame.K_n:
                    self.clear_console_messages()
                if key == pygame.K_x:
                    self.push_enemies()
                if key == pygame.K_f:
                    self.debug_spawn_small_enemy(input_state.mouse_pos)
                if key == pygame.K_g:
                    self.debug_spawn_big_enemy(input_state.mouse_pos)
                if key == pygame.K_d:
                    self.kill_all_enemies()


    def debug_spawn_small_enemy(self, mouse_pos):
        mouse_vec = Vec2i(mouse_pos[0], mouse_pos[1])
        mouse_world_pos = screen_to_world(mouse_vec, self.game.world.world_camera.position, self.game.display.internal_size)
        spawn_tile = tile_from_cpos(mouse_world_pos)
        self.game.world.spawn_small_enemy(spawn_tile)


    def debug_spawn_big_enemy(self, mouse_pos):
        mouse_vec = Vec2i(mouse_pos[0], mouse_pos[1])
        mouse_world_pos = screen_to_world(mouse_vec, self.game.world.world_camera.position, self.game.display.internal_size)
        spawn_tile = tile_from_cpos(mouse_world_pos)
        self.game.world.spawn_big_enemy(spawn_tile)


    def clear_console_messages(self):
        self.game.state.ui.console_messages = []


    def push_enemies(self):
        world = self.game.world
        player = world.player
        player_pos = world.transform[player].cpos
        for actor in world.ai:
            actor_pos = world.transform[actor].cpos
            if chebyshev_distance(tile_from_cpos(player_pos), tile_from_cpos(actor_pos)) <= 15:
                direction = player_pos - actor_pos
                world.push_controller[actor] = PushController(world.tick, direction)


    def kill_all_enemies(self):
        player = self.game.world.player
        for actor in list(self.game.world.actor):
            if actor != player:
                self.game.world.delete_entity(actor)


    def update_debug_surface(self):
        self.debug_surface.fill((0, 0, 0, 0))
        world = self.game.world
        camera_pos = world.world_camera.position
        viewport_size = self.game.display.internal_size

        if self.display_debug_movement_visuals:
            self.draw_waypoint_tiles(world, camera_pos, viewport_size)
            self.draw_goal_tiles(world, camera_pos, viewport_size)
            self.draw_actor_canonical_positions(world, camera_pos, viewport_size)

        self.draw_pause_label()
        self.draw_profiler_overlay()


    def draw_waypoint_tiles(self, world, camera_pos, viewport_size):
        sprite_data = self.game.asset_manager.image_metadata["waypoint_tile"]
        image = sprite_data["image"]
        sprite_offset = sprite_data["anchor"].value
        for actor in world.actor:
            waypoints = world.navigation[actor].waypoints
            if waypoints:
                for waypoint in waypoints:
                    screen_pos = world_to_screen(waypoint, camera_pos, viewport_size)
                    draw_pos = (
                        screen_pos.x + sprite_offset.x,
                        screen_pos.y + sprite_offset.y,
                    )
                    self.debug_surface.blit(image, draw_pos)


    def draw_goal_tiles(self, world, camera_pos, viewport_size):
        sprite_data = self.game.asset_manager.image_metadata["goal_tile"]
        image = sprite_data["image"]
        sprite_offset = sprite_data["anchor"].value
        for actor, nav in world.navigation.items():
            if nav.goal_tile_center:
                screen_pos = world_to_screen(nav.goal_tile_center, camera_pos, viewport_size)
                draw_pos = (
                    screen_pos.x + sprite_offset.x,
                    screen_pos.y + sprite_offset.y,
                )
                self.debug_surface.blit(image, draw_pos)


    def draw_actor_canonical_positions(self, world, camera_pos, viewport_size):
        for actor in world.actor:
            cpos = world.transform[actor].cpos
            screen_pos = world_to_screen(cpos, camera_pos, viewport_size)
            pygame.draw.circle(self.debug_surface, "red", (screen_pos.x, screen_pos.y), 2)


    def draw_pause_label(self):
        if self.game.sim_paused:
            text_box_pos = (560, 20)
            text_surface = self.label_font.render("Paused", False, "white", "black")
            text_box_rect = text_surface.get_rect(midleft=text_box_pos)
            self.debug_surface.blit(text_surface, text_box_rect)


    def draw_profiler_overlay(self):
        gtc = 0
        for actor, nav in self.game.world.navigation.items():
            if nav.goal_tile_center:
                gtc += 1

        lines = [
            f"FPS: {self.game.fps:.1f}",
            f"FPS cap: {'uncapped' if self.game.display.fps_cap == 0 else self.game.display.fps_cap}",
            f"Transforms: {len(self.game.world.transform)}",
            f"Ticks: {self.game.world.tick}",
            f"Player angle: {self.game.world.facing_angle[self.game.world.player]}",
            f"Has gtc: {gtc}",
            f"Player goal: {self.game.world.goal.get(self.game.world.player, None)}",
            f"Player state: {self.game.world.action_state[self.game.world.player].state}",
        ]
        y = 4

        for line in lines:
            text_surface = self.debug_font.render(line, False, "white")
            self.debug_surface.blit(text_surface, (4, y))
            y += 14