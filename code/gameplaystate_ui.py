import pygame
from pathlib import Path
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


    def update_ui_surface(self):
        """Updates UI sprites and renders them to the screen."""
        if not self.console_messages and not self.player_text_panel_open:
            return

        self.ui_surface.fill((0, 0, 0, 0))

        while self.console_messages:
            _, tick = self.console_messages[0]
            if self.game.world.tick - tick < self.console_message_duration:
                break
            self.console_messages.pop(0)

        for index, (message, tick) in enumerate(self.console_messages):
            player_name_pos = (60, 20 + index * 22)
            player_name_surface = self.player_message_font.render("Player:", False, "brown", "black")
            player_name_rect = player_name_surface.get_rect(midright=player_name_pos)
            self.ui_surface.blit(player_name_surface, player_name_rect)

            message_pos = (60, 20 + index * 22)
            message_surface = self.player_message_font.render(message, False, "white", "black")
            message_rect = message_surface.get_rect(midleft=message_pos)
            self.ui_surface.blit(message_surface, message_rect)

        if self.player_text_panel_open:
            text_box_pos = (320, 440)
            if len(self.player_message) > 0:
                text_surface = self.player_message_font.render("".join(self.player_message), False, "white", "black")
                text_box_rect = text_surface.get_rect(center=text_box_pos)
            else:
                text_surface = self.player_message_font.render(" ", False, "white", "black")
                text_box_rect = text_surface.get_rect(center=text_box_pos)
            self.ui_surface.blit(text_surface, text_box_rect)
        self.game.renderer.draw_ui(self.ui_surface)