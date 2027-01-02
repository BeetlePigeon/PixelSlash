import pygame
import numpy as np
from objects import Vec2i
from chat_utils import pygame_key_to_char
from glyph_utils import TEXT_COLORS, string_to_glyphs
import re


class GameplayUI:
    def __init__(self, game):
        self.game = game
        self.widgets = {}
        self.player_message = []
        self.player_text_panel_open = False
        self.console_messages = []
        self.console_message_duration = 600  # 10 seconds... like a bad amount of time.


    def handle_ui_interaction(self, widget, button):
        """Handles the response to clicking on a UI widget. The only widgets currently are debug menu toggle boxes."""
        if button != "LMB":
            return False
        self.widgets[widget]["value"] = not self.widgets[widget]["value"]
        return True


    def handle_key_input(self, key, shift_held):
        """Processes key inputs into opening/closing the message entry box or entering/deleting a character."""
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

        return True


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
        """Parses message contents for potential developer commands. Only works when developer_mode is enabled."""
        if not self.game.developer_mode:
            return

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


    def build_text_sprite_instances(self):
        """Builds text sprite instances for all UI related text."""
        while self.console_messages:
            _, tick = self.console_messages[0]
            if self.game.world.tick - tick < self.console_message_duration:
                break
            self.console_messages.pop(0)

        instances = []
        for index, (message, tick) in enumerate(self.console_messages):
            render_pos = Vec2i(60, 20 + index * 22)
            instances.extend(
                string_to_glyphs(
                    self.game.asset_manager, "Player:", render_pos, "roboto", 18, TEXT_COLORS["gold"]
                )
            )
            render_pos = Vec2i(120, 20 + index * 22)
            instances.extend(
                string_to_glyphs(
                    self.game.asset_manager, message, render_pos, "roboto", 18, TEXT_COLORS["white"]
                )
            )

        if self.player_text_panel_open:
            render_pos = Vec2i(320, 440)
            if len(self.player_message) > 0:
                instances.extend(
                    string_to_glyphs(
                        self.game.asset_manager, "".join(self.player_message), render_pos, "roboto", 18, TEXT_COLORS["white"]
                    )
                )
            else:
                instances.extend(
                    string_to_glyphs(self.game.asset_manager, " ", render_pos, "roboto", 18, TEXT_COLORS["white"]
                    )
                )


        return instances