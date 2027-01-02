import pygame
from objects import Vec2i
from support import tile_from_cpos
from coordinates import world_to_projected, world_to_screen, screen_to_world
from glyph_utils import TEXT_COLORS, string_to_glyphs


class Debug:
    def __init__(self, game):
        self.game = game
        self.profiler_lines = []

        self.debug_menu_open = False
        self.debug_menu_text_offset = Vec2i(7, 21)
        self.debug_menu_items = {
            "ai_enabled": {
                "value": True,
                "clickbox_size": Vec2i(160, 30),
                "render_position": Vec2i(20, 100)
            },
            "clickbox_visible":{
                "value": True,
                "clickbox_size": Vec2i(160, 30),
                "render_position": Vec2i(20, 132)
            },
            "goaltile_visible": {
                "value": True,
                "clickbox_size": Vec2i(160, 30),
                "render_position": Vec2i(20, 164)
            },
            "waypoint_visible": {
                "value": True,
                "clickbox_size": Vec2i(160, 30),
                "render_position": Vec2i(20, 196)
            },
            "cpos_visible": {
                "value": True,
                "clickbox_size": Vec2i(160, 30),
                "render_position": Vec2i(20, 228)
            },
            "actors_visible": {
                "value": True,
                "clickbox_size": Vec2i(160, 30),
                "render_position": Vec2i(20, 260)
            },
        }


    def process_developer_inputs(self, input_state):
        """
        Processes developer commands using input shortcuts while the player text entry panel is closed and
        the backquote key is held.
        """
        if self.game.state.ui.player_text_panel_open:
            return

        developer_input = input_state.keys[pygame.K_BACKQUOTE]
        if developer_input and input_state.keys_pressed:
            for key in input_state.keys_pressed:
                if key == pygame.K_SPACE:
                    self.toggle_debug_menu_open()
                if key == pygame.K_p:
                    self.game.sim_paused = not self.game.sim_paused
                if key == pygame.K_o and self.game.sim_paused:
                    self.game.single_tick_step_requested = True
                if key == pygame.K_n:
                    self.clear_console_messages()
                if key == pygame.K_F1:
                    self.debug_spawn_small_enemy(input_state.mouse_pos)
                if key == pygame.K_F2:
                    self.debug_spawn_big_enemy(input_state.mouse_pos)
                if key == pygame.K_F3:
                    self.kill_all_nonplayers()


    def toggle_debug_menu_open(self):
        if self.debug_menu_open:
            self.game.state.ui.widgets = {}
            self.debug_menu_open = False
        else:
            self.game.state.ui.widgets.update(self.game.state.debug.debug_menu_items)
            self.debug_menu_open = True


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


    def kill_all_nonplayers(self):
        player = self.game.world.player
        for actor in self.game.world.actor:
            if actor != player:
                self.game.entity_manager.destroy(actor)


    def update(self):
        self.update_profiler_lines()


    def update_profiler_lines(self):
        self.profiler_lines = [
            f"FPS: {self.game.fps:.1f}",
            f"FPS cap: {'uncapped' if self.game.display.fps_cap == 0 else self.game.display.fps_cap}",
            f"Ticks: {self.game.world.tick}",
            f"Player angle: {self.game.world.facing_angle[self.game.world.player]}",
            f"Player goal: {self.game.world.goal.get(self.game.world.player, None)}",
            f"Player state: {self.game.world.action_state[self.game.world.player].state}",
            f"Player eid: {self.game.world.player}",
            f"Active push controllers: {len(self.game.world.push_controller)}",
        ]


    def build_floor_overlay_sprite_instances(self):
        instances = []

        world = self.game.world
        if self.debug_menu_items["waypoint_visible"]["value"] is True:
            sprite_data = self.game.asset_manager.image_metadata["waypoint_tile"]
            sprite_offset = sprite_data["anchor"].value
            w, h = sprite_data["size"]
            for _, goal in world.goal.items():
                waypoints = goal.navigator.waypoints
                if waypoints:
                    for waypoint in waypoints:
                        projected_pos = world_to_projected(waypoint)
                        x = projected_pos[0] + sprite_offset.x
                        y = projected_pos[1] + sprite_offset.y
                        instances.append((
                            x, y, w, h,
                            *sprite_data["uv_region"]
                        ))

        if self.debug_menu_items["goaltile_visible"]["value"] is True:
            sprite_data = self.game.asset_manager.image_metadata["goal_tile"]
            sprite_offset = sprite_data["anchor"].value
            w, h = sprite_data["size"]
            for _, goal in world.goal.items():
                nav = goal.navigator
                if nav.goal_tile_center:
                    projected_pos = world_to_projected(nav.goal_tile_center)
                    x = projected_pos[0] + sprite_offset.x
                    y = projected_pos[1] + sprite_offset.y
                    instances.append((
                        x, y, w, h,
                        *sprite_data["uv_region"]
                    ))

        return instances


    def build_cpos_sprite_instances(self):
        instances = []

        if self.debug_menu_items["cpos_visible"]["value"] is True:
            world = self.game.world
            sprite_data = self.game.asset_manager.image_metadata["cpos_indicator"]
            sprite_offset = sprite_data["anchor"].value
            w, h = sprite_data["size"]
            for actor in world.actor:
                cpos = world.transform[actor].cpos
                projected_pos = world_to_projected(cpos)
                x = projected_pos[0] + sprite_offset.x
                y = projected_pos[1] + sprite_offset.y
                instances.append((
                    x, y, w, h,
                    *sprite_data["uv_region"]
                ))

        return instances


    def build_widget_sprite_instances(self):
        """Builds widget sprite instances for all debug related widgets."""
        instances = []
        if self.debug_menu_open:
            render_pos = Vec2i(0, 0)
            sprite_data = self.game.asset_manager.image_metadata["debug_menu_panel"]
            sprite_offset = sprite_data["anchor"].value
            x = render_pos.x + sprite_offset.x
            y = render_pos.y + sprite_offset.y
            w, h = sprite_data["size"]
            instances.append((
                x, y, w, h,
                *sprite_data["uv_region"]
            ))

            for line, data in self.debug_menu_items.items():
                render_pos = data["render_position"]
                sprite_data = self.game.asset_manager.image_metadata["debug_menu_box"]
                sprite_offset = sprite_data["anchor"].value
                x = render_pos.x + sprite_offset.x
                y = render_pos.y + sprite_offset.y
                w, h = sprite_data["size"]
                instances.append((
                    x, y, w, h,
                    *sprite_data["uv_region"]
                ))

        return instances


    def build_text_sprite_instances(self):
        """Builds text sprite instances for all debug related text."""
        instances = []

        # Debug menu text
        if self.debug_menu_open:
            for line, data in self.debug_menu_items.items():
                render_pos = data["render_position"] + self.debug_menu_text_offset
                color = TEXT_COLORS["green"] if data["value"] is True else TEXT_COLORS["red"]
                instances.extend(
                    string_to_glyphs(
                        self.game.asset_manager, line, render_pos, "roboto", 18, color
                    )
                )

        # Pause label
        if self.game.sim_paused:
            render_pos = Vec2i(560, 20)
            instances.extend(
                string_to_glyphs(
                    self.game.asset_manager, "PAUSED", render_pos, "roboto", 18, TEXT_COLORS["white"]
                )
            )

        # Profiler lines
        render_pos = Vec2i(4, 20)
        for line in self.game.state.debug.profiler_lines:
            instances.extend(
                string_to_glyphs(
                    self.game.asset_manager, line, render_pos, "boldpixels", 16, TEXT_COLORS["yellow"]
                )
            )
            render_pos += Vec2i(0, 10)

        return instances