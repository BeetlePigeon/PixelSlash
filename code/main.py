import sys
import pygame
from constants import SIM_DT, MAX_FRAME_DT
from dataclasses import replace
from settings_manager import load_settings, save_settings
from display import Display
from input import InputHandler, InputBuffer
from entity_manager import EntityManager
from asset_manager import AssetManager
from gamestate import StateGameplay
from world import World
from profiling.profiler import PROFILER_RESULTS_PATH, write_profiler_results
from area_maps import area_maps
from renderer import Renderer


class Game:
    def __init__(self):
        # Timing
        self.done = False
        self.clock = pygame.time.Clock()
        self.fps = 0
        self.sim_dt = SIM_DT
        self.sim_accumulator = 0.0
        self.last_caption_update = 0

        # Settings
        self.settings = load_settings()

        # Display and Renderer
        self.display = Display()
        pygame.display.set_caption('PixelSlash')
        self.renderer = Renderer(self.display.ctx, (self.display.internal_width, self.display.internal_height))

        # Input
        self.input_handler = InputHandler()
        self.input_buffer = InputBuffer()
        self.mouse_pos_internal = (0, 0)

        # Entity manager
        self.entity_manager = EntityManager()

        # Asset manager - load and build sprite and font atlas textures
        self.asset_manager = AssetManager()
        self.asset_manager.load_sprites()
        max_texture_size = self.display.ctx.info["GL_MAX_TEXTURE_SIZE"]
        sprite_atlas = self.asset_manager.build_atlas(self.asset_manager.image_metadata, max_texture_size)
        self.renderer.load_sprite_atlas(sprite_atlas)

        self.asset_manager.load_fonts()
        glyph_atlas = self.asset_manager.build_atlas(self.asset_manager.glyph_metadata, max_texture_size, padding=1)
        self.renderer.load_glyph_atlas(glyph_atlas)
        pygame.image.save(glyph_atlas, "glyph_atlas_test.png")

        # World
        self.world = World(self, self.entity_manager)

        # Game state machine
        self.states = {
            'STARTUP': StateGameplay(self),
        }
        self.state_name = 'STARTUP'  # Beginning state when user opens the application.
        self.state = self.states[self.state_name]
        self.state.startup({})

        # Developer mode
        self.developer_mode = True
        self.debug_mode = True
        self.sim_paused = False
        self.single_tick_step_requested = False


    def flip_state(self):
        next_state = self.state.next_state
        self.state.done = False
        self.state_name = next_state
        persistent = self.state.persist
        self.state = self.states[self.state_name]
        self.state.startup(persistent)


    def update_state(self, input_state):
        if self.state.quit:
            self.done = True
        elif self.state.done:
            self.flip_state()
        self.state.update(input_state)


    def save_settings(self):
        save_settings(self.settings)


    def add_mouse_pos(self, input_state):
        return replace(input_state, mouse_pos=self.window_to_internal_mouse_pos(input_state.mouse_pos))


    def window_to_internal_mouse_pos(self, window_pos):
        window_x, window_y = window_pos
        window_w, window_h = self.display.window_size
        internal_w = self.display.internal_width
        internal_h = self.display.internal_height
        internal_x = window_x * internal_w // window_w
        internal_y = window_y * internal_h // window_h
        # Clamp to internal surface bounds.
        internal_x = max(0, min(internal_w - 1, internal_x))
        internal_y = max(0, min(internal_h - 1, internal_y))
        return internal_x, internal_y


    def draw(self, render_interpolation_factor):
        self.renderer.begin_frame()
        self.state.draw(render_interpolation_factor)
        self.renderer.end_frame()


    def run(self):
        while not self.done:
            raw_frame_dt = self.clock.tick(self.display.fps_cap) / 1000.0
            self.fps = self.clock.get_fps()
            now = pygame.time.get_ticks()
            if now - self.last_caption_update >= 500:
                pygame.display.set_caption(f"Pixel Slash | FPS: {self.fps:.1f}")
                self.last_caption_update = now
            frame_dt = raw_frame_dt
            if frame_dt > MAX_FRAME_DT:
                frame_dt = MAX_FRAME_DT

            key_and_mouse_buttons = self.input_handler.collect()
            input_state = self.add_mouse_pos(key_and_mouse_buttons)
            if self.debug_mode:
                self.state.debug.process_debug_inputs(input_state)

            if not self.sim_paused or self.single_tick_step_requested:
                # Only buffer inputs if the game is either not paused, or paused and manually advancing ticks.
                self.input_buffer.add_frame_input(input_state)
            self.mouse_pos_internal = input_state.mouse_pos
            if input_state.quit:
                self.done = True
                break

            self.sim_accumulator += frame_dt
            if self.sim_paused:
                self.sim_accumulator = 0.0
            ticks_to_run = 0
            should_advance_single_tick = self.sim_paused and self.single_tick_step_requested
            should_advance_ticks = not self.sim_paused or should_advance_single_tick
            if should_advance_ticks:
                if should_advance_single_tick:
                    ticks_to_run = 1
                else:
                    while self.sim_accumulator >= self.sim_dt:
                        ticks_to_run += 1
                        self.sim_accumulator -= self.sim_dt

                for _ in range(ticks_to_run):
                    tick_input = self.input_buffer.consume(input_state)
                    self.update_state(tick_input)

                if self.sim_paused:
                    # Draw sprites at their current position when the simulation is paused.
                    render_interpolation_factor = 1
                else:
                    # Interpolates sprite render positions.
                    render_interpolation_factor = self.sim_accumulator / self.sim_dt
                    render_interpolation_factor = max(0.0, min(1.0, render_interpolation_factor))

                self.single_tick_step_requested = False
                self.draw(render_interpolation_factor)
            else:
                self.draw(1)    # Draw sprites at their current position when the simulation is paused.


if __name__ == '__main__':
    game = Game()
    game.world.load_area(area_maps["obstacle_map"])
    game.run()
    pygame.quit()
    with open(PROFILER_RESULTS_PATH, "w", encoding="utf-8") as file:
        write_profiler_results(file)
    sys.exit()
