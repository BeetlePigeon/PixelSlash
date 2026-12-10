import pygame
import moderngl
import numpy as np
from profiling.profiler import timed


INSTANCE_STRIDE = 8 * 4  # 8 float32 values per instance


class Renderer:
    def __init__(self, ctx, render_size):
        self.ctx = ctx
        self.render_size = render_size
        self.atlas = None

        # Geometry that is used by every sprite
        vertices = np.array([
            # X   Y    U    V
            0.0, 1.0, 0.0, 0.0,
            1.0, 1.0, 1.0, 0.0,
            0.0, 0.0, 0.0, 1.0,
            1.0, 0.0, 1.0, 1.0,
        ], dtype="float32")

        self.vbo = ctx.buffer(vertices.tobytes())

        # Dynamic instance buffer
        self.instance_capacity = 4096
        self.instance_buffer = ctx.buffer(reserve=self.instance_capacity * INSTANCE_STRIDE, dynamic=True)
        self.terrain_buffer = None
        self.terrain_vao = None
        self.terrain_instance_count = 0

        # Scene framebuffer
        self.scene_texture = ctx.texture(render_size, 4)
        self.scene_texture.filter = (moderngl.NEAREST, moderngl.NEAREST)

        self.scene_fbo = ctx.framebuffer(color_attachments=[self.scene_texture])

        # Shader programs
        self.sprite_program = self.create_sprite_program()
        self.present_program = self.create_present_program()

        # Vertex array objects
        self.sprite_vao = ctx.vertex_array(
            self.sprite_program,
            [
                (self.vbo, "2f 2f", "in_position", "in_uv"),
                (self.instance_buffer, "2f 2f 4f /i", "sprite_position", "sprite_size", "sprite_uv_region")
            ]
        )

        self.present_vao = ctx.vertex_array(
            self.present_program,
            [
                (self.vbo, "2f 2f", "in_position", "in_uv")
            ]
        )

        # Uniforms
        self.sprite_program["screen_size"].value = render_size
        self.sprite_program["sprite_texture"].value = 0

        self.present_program["scene"].value = 0

        ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)


    def load_atlas(self, surface):
        self.atlas = self.ctx.texture(surface.get_size(), 4, pygame.image.tobytes(surface, "RGBA", True))

        self.atlas.filter = (moderngl.NEAREST, moderngl.NEAREST)

        # Prevent sampling from wrapping
        self.atlas.repeat_x = False
        self.atlas.repeat_y = False

    @timed
    def begin_frame(self):
        self.scene_fbo.use()
        self.ctx.viewport = (0, 0, *self.render_size)
        self.ctx.enable(moderngl.BLEND)
        self.ctx.clear(0.0, 0.0, 0.0, 1.0)

    @timed
    def draw_sprites(self, instances):
        """
        Draw a depth-ordered batch of sprites using the current atlas.

        instances: NumPy float32 array of shape (N, 8).

        Each row contains:
            x, y, width, height, u, v, uv_width, uv_height

        Position represents the top-left corner in projected map space.
        Dimensions are expressed in pixels.
        UV origin represents the bottom-left corner of the atlas region.
        Instances must be ordered back to front.

        The shader applies the camera offset and aligns sprites to the screen pixel grid.
        """
        count = len(instances)
        if count == 0:
            return
        if count > self.instance_capacity:
            # Dynamically expand the instance buffer when there are too many instances
            self.instance_capacity = max(count, self.instance_capacity * 2)
            self.instance_buffer.orphan(self.instance_capacity * INSTANCE_STRIDE)

        self.instance_buffer.write(instances.tobytes())
        self.atlas.use(location=0)
        self.sprite_vao.render(mode=moderngl.TRIANGLE_STRIP, vertices=4, instances=count)

    @timed
    def end_frame(self):
        self.ctx.screen.use()
        self.ctx.viewport = (0, 0, *self.ctx.screen.size)
        self.ctx.disable(moderngl.BLEND)
        self.scene_texture.use(location=0)
        self.present_vao.render(mode=moderngl.TRIANGLE_STRIP, vertices=4)
        pygame.display.flip()


    def set_camera_offset(self, camera_offset):
        self.sprite_program["camera_offset"].value = camera_offset


    def load_terrain_instances(self, instances):
        if self.terrain_vao is not None:
            self.terrain_vao.release()
            self.terrain_buffer.release()

        self.terrain_buffer = None
        self.terrain_vao = None
        self.terrain_instance_count = len(instances)

        if self.terrain_instance_count == 0:
            return

        self.terrain_buffer = self.ctx.buffer(instances.tobytes())
        self.terrain_vao = self.ctx.vertex_array(
            self.sprite_program,
            [
                (self.vbo, "2f 2f", "in_position", "in_uv"),
                (self.terrain_buffer, "2f 2f 4f /i", "sprite_position", "sprite_size", "sprite_uv_region")
            ]
        )

    @timed
    def draw_terrain(self):
        if self.terrain_instance_count == 0:
            return
        self.atlas.use(location=0)
        self.terrain_vao.render(mode=moderngl.TRIANGLE_STRIP, vertices=4, instances=self.terrain_instance_count)


    def create_sprite_program(self):
        return self.ctx.program(
            vertex_shader="""
            #version 330 core
            
            in vec2 in_position;
            in vec2 in_uv;
            
            in vec2 sprite_position;
            in vec2 sprite_size;
            in vec4 sprite_uv_region;
            
            uniform vec2 screen_size;
            uniform vec2 camera_offset;

            out vec2 uv;
            
            void main()
            {
                vec2 pixel_position = floor(sprite_position + camera_offset) + in_position * sprite_size;
                
                vec2 ndc;
                ndc.x = 2.0 * pixel_position.x / screen_size.x - 1.0;
                ndc.y = 1.0 - 2.0 * pixel_position.y / screen_size.y;
                
                gl_Position = vec4(ndc, 0.0, 1.0);
                
                uv = sprite_uv_region.xy + in_uv * sprite_uv_region.zw;
            }
            """,
            fragment_shader="""
            #version 330 core
            
            uniform sampler2D sprite_texture;
            
            in vec2 uv;
            out vec4 frag_color;
            
            void main()
            {
                frag_color = texture(sprite_texture, uv);
            }
            """
        )

    def create_present_program(self):
        return self.ctx.program(
            vertex_shader="""
            #version 330 core

            in vec2 in_position;
            in vec2 in_uv;

            out vec2 uv;

            void main()
            {
                vec2 ndc;
                ndc.x = in_position.x * 2.0 - 1.0;
                ndc.y = 1.0 - in_position.y * 2.0;

                gl_Position = vec4(ndc, 0.0, 1.0);
                uv = in_uv;
            }
            """,
            fragment_shader="""
            #version 330 core

            uniform sampler2D scene;

            in vec2 uv;
            out vec4 frag_color;

            void main()
            {
                frag_color = vec4(texture(scene, uv).rgb, 1.0);
            }
            """
        )