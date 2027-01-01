import pygame
from pathlib import Path
import numpy as np
from objects import Vec2i
from chat_utils import pygame_key_to_char
import re


class GameplayUI:
    def __init__(self, game):
        self.game = game
        self.widgets = []
        self.player_message = []
        self.player_text_panel_open = False
        self.console_messages = []

        self.console_message_duration = 600  # 10 seconds... like a bad amount of time.

        render_size = self.game.display.internal_size
        self.ui_surface = pygame.Surface((render_size.x, render_size.y), pygame.SRCALPHA)

        font_path = Path(__file__).resolve().parent.parent
        self.player_message_font = pygame.font.Font(font_path / "fonts" / "roboto.ttf", 18)

        self.debug_menu_open = True

        self.widget_instances = []
        self.text_instances = []
        self.text_colors = {
            "white": (1.0, 1.0, 1.0, 1.0),
            "yellow": (1.0, 1.0, 0.0, 1.0),
            "gold": (165/255, 146/255, 99/255, 1.0),
            "red": (1.0, 0.0, 0.0, 1.0),
        }


    def handle_ui_interaction(self, widget, button):
        """Handles the response to clicking on a UI widget. Placeholder - currently does nothing."""
        return False


    def handle_key_input(self, key, shift_held):
        if key == pygame.K_RETURN:
            self.input_message()
        elif key == pygame.K_ESCAPE:
            self.clear_message_entry()
        elif key == pygame.K_BACKSPACE:
            if self.player_message:
                self.player_message.pop()
        else:
            char = pygame_key_to_char(key, shift_held)
            if char:
                self.player_message.append(char)


    def input_message(self):
        """
        Outputs the player message to the console and handles any developer commands the message contains, then
        closes the player message entry box and clears its contents.
        """
        message = "".join(self.player_message)
        if message:
            self.output_message(message)
            self.handle_message_command(message)
        self.clear_message_entry()


    def output_message(self, message):
        """Adds the message contents and the tick it was entered to the list of console messages."""
        self.console_messages.append((message, self.game.world.tick))


    def handle_message_command(self, message):
        """Parses message contents for potential developer commands. Only works in developer_mode."""
        if not self.game.developer_mode:
            return

        if message == "d":
            self.game.debug_mode = not self.game.debug_mode
            self.output_message(f"Debug mode on: {self.game.debug_mode}")

        elif message == "wp":
            self.game.state.debug.display_debug_movement_visuals = not self.game.state.debug.display_debug_movement_visuals
            self.output_message(f"Display movement debug visuals on: {self.game.state.debug.display_debug_movement_visuals}")

        elif message.startswith("ticks"):
            matches = re.findall(r"-?\d+", message)
            numbers = [int(x) for x in matches]
            if numbers:
                if 1 <= numbers[0] <= 1000:
                    NEW_TICKS_PER_SECOND = numbers[0]
                    self.game.sim_dt = 1.0 / NEW_TICKS_PER_SECOND
                    self.output_message(f"Sim now running at {NEW_TICKS_PER_SECOND} ticks per second")


    def clear_message_entry(self):
        """Cancels the current message being typed."""
        self.player_message = []
        self.player_text_panel_open = False


    def string_to_glyph_instances(self, string, render_pos, font_name, font_size, color):
        metadata = self.game.asset_manager.glyph_metadata
        cursor_x, cursor_y = render_pos.x, render_pos.y
        instances = []
        for char in string:
            key = f"{font_name}_{font_size}_{char}"
            char_metadata = metadata.get(key, None)
            if not char_metadata:
                raise ValueError("Combination of font name/size/character is invalid")
            if char != " ":
                instances.append((
                    cursor_x + char_metadata["offset"][0],
                    cursor_y + char_metadata["offset"][1],
                    char_metadata["size"][0], char_metadata["size"][1],
                    *char_metadata["uv_region"],
                    *color,
                ))
            cursor_x += char_metadata["advance"]

        return instances


    def update_instance_data(self):
        """Updates UI sprite instance data in preparation for rendering."""
        self.build_widget_instances()
        self.build_text_instances()


    def build_widget_instances(self):
        draw_list = []

        render_pos = Vec2i(0, 0)
        sprite_data = self.game.asset_manager.image_metadata["menu_panel"]
        sprite_offset = sprite_data["anchor"].value
        x = render_pos.x + sprite_offset.x
        y = render_pos.y + sprite_offset.y
        w, h = sprite_data["size"]
        draw_list.append((
            x, y, w, h,
            *sprite_data["uv_region"]
        ))

        self.widget_instances = np.array(
            draw_list,
            dtype="float32"
        ).reshape(-1, 8)


    def build_text_instances(self):
        while self.console_messages:
            _, tick = self.console_messages[0]
            if self.game.world.tick - tick < self.console_message_duration:
                break
            self.console_messages.pop(0)

        text_instances = []
        for index, (message, tick) in enumerate(self.console_messages):
            render_pos = Vec2i(60, 20 + index * 22)
            text_instances.extend(self.string_to_glyph_instances("Player:", render_pos, "roboto", 18, self.text_colors["gold"]))
            render_pos = Vec2i(120, 20 + index * 22)
            text_instances.extend(self.string_to_glyph_instances(message, render_pos, "roboto", 18, self.text_colors["white"]))

        if self.player_text_panel_open:
            render_pos = Vec2i(320, 440)
            if len(self.player_message) > 0:
                text_instances.extend(self.string_to_glyph_instances("".join(self.player_message), render_pos, "roboto", 18, self.text_colors["white"]))
            else:
                text_instances.extend(self.string_to_glyph_instances(" ", render_pos, "roboto", 18, self.text_colors["white"]))

        render_pos = Vec2i(4, 20)
        for line in self.game.state.debug.profiler_lines:
            text_instances.extend(self.string_to_glyph_instances(line, render_pos, "boldpixels", 16, self.text_colors["yellow"]))
            render_pos += Vec2i(0, 10)

        self.text_instances = np.array(
            text_instances,
            dtype="float32"
        ).reshape(-1, 12)