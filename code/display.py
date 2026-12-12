import pygame
import moderngl
from constants import INTERNAL_HEIGHT, INTERNAL_WIDTH, INTERNAL_RES


class Display:
    def __init__(self):
        """Create a pygame window using an OpenGL context with a ModernGL wrapper for the context object."""
        pygame.init()

        self.internal_width = INTERNAL_WIDTH
        self.internal_height = INTERNAL_HEIGHT
        self.internal_size = INTERNAL_RES

        self.w_scale = 1
        self.h_scale = 1
        self.window_size = (int(self.internal_width * self.w_scale), int(self.internal_height * self.h_scale))
        self.fps_cap = 0

        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)
        pygame.display.set_mode(self.window_size, pygame.OPENGL | pygame.DOUBLEBUF, vsync=0)

        self.ctx = moderngl.create_context()