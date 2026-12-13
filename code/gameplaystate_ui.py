import pygame
from pathlib import Path


class GameplayUI:
    def __init__(self, game):
        self.game = game
        self.widgets = []
        self.player_message = []
        self.player_text_panel_open = False

        render_size = self.game.display.internal_size
        self.ui_surface = pygame.Surface((render_size.x, render_size.y), pygame.SRCALPHA)

        font_path = Path(__file__).resolve().parent.parent
        self.player_message_font = pygame.font.Font(font_path / "fonts" / "roboto.ttf", 26)


    def update_ui_surface(self):
        self.ui_surface.fill((0, 0, 0, 0))
        text_box_pos = (320, 440)
        text_surface = self.player_message_font.render("".join(self.player_message), False, "white", "black")
        text_box_rect = text_surface.get_rect(midleft=text_box_pos)
        self.ui_surface.blit(text_surface, text_box_rect)

        pre_surf = self.player_message_font.render(":", False, "white", "black")
        pre_rect = pre_surf.get_rect(midright=text_box_pos)
        self.ui_surface.blit(pre_surf, pre_rect)