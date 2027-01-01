import pygame
import moderngl
import numpy as np


INSTANCE_STRIDE = 8 * 4         # 8 float32 values per instance
WIDGET_INSTANCE_STRIDE = 8 * 4         # 8 float32 values per instance
TEXT_INSTANCE_STRIDE = 12 * 4   # 12 float32 values per instance


class Renderer:
    def __init__(self, ctx, render_size):
        self.ctx = ctx
        self.render_size = render_size
        self.sprite_atlas = None
        self.glyph_atlas = None

        # Geometry that is used by every sprite
        vertices = np.array([
            # Unit square mapping from local geometry coordinates to local texture coordinates
            # XY -> local geometry coordinates (X increases to the right, Y increases downwards).
            # UV -> local texture coordinates (U increases to the right, V increases upwards).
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
        self.terrain_instance_count = 0

        self.widget_instance_capacity = 4096
        self.widget_instance_buffer = ctx.buffer(reserve=self.widget_instance_capacity * WIDGET_INSTANCE_STRIDE, dynamic=True)

        self.text_instance_capacity = 4096
        self.text_instance_buffer = ctx.buffer(reserve=self.text_instance_capacity * TEXT_INSTANCE_STRIDE, dynamic=True)

        # Scene framebuffer
        self.scene_texture = ctx.texture(render_size, 4)  # Create a render_size (640x480p) canvas. 4: color components.
        self.scene_texture.filter = (moderngl.NEAREST, moderngl.NEAREST)    # Configures how the scene texture is
        # sampled from (nearest-neighbor) when rendering to the window framebuffer.
        # This line essentially says 'when rendering to this framebuffer, store the resulting colors in scene_texture.'
        self.scene_fbo = ctx.framebuffer(color_attachments=[self.scene_texture])

        # Shader programs
        self.sprite_program = self.create_sprite_program()
        self.widget_program = self.create_widget_program()
        self.text_program = self.create_text_program()
        self.present_program = self.create_present_program()

        # Vertex array objects
        self.sprite_vao = ctx.vertex_array(
            self.sprite_program,
            [
                (self.vbo, "2f 2f", "in_position", "in_uv"),
                (self.instance_buffer, "2f 2f 4f /i", "sprite_position", "sprite_size", "sprite_uv_region")
            ]
        )
        self.terrain_vao = None
        self.widget_vao = ctx.vertex_array(
            self.widget_program,
            [
                (self.vbo, "2f 2f", "in_position", "in_uv"),
                (self.instance_buffer, "2f 2f 4f /i", "sprite_position", "sprite_size", "sprite_uv_region")
            ]
        )
        self.text_vao = ctx.vertex_array(
            self.text_program,
            [
                (self.vbo, "2f 2f", "in_position", "in_uv"),
                (self.text_instance_buffer, "2f 2f 4f 4f /i", "glyph_position", "glyph_size", "glyph_uv_region", "glyph_color")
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
        self.sprite_program["sprite_texture"].value = 0  # Tells sprite_program to sample from texture unit 0. Later,
        # in draw_sprites() we use atlas.use(location=0), binding atlas texture to texture unit 0 and allowing
        # sprite_program to use the atlas texture as the sprite_texture.
        self.text_program["screen_size"].value = render_size
        self.text_program["glyph_texture"].value = 0  # Glyph texture atlas is slot 0
        self.present_program["scene"].value = 0  # Tells present_program to sample from texture unit 0. Later, in
        # end_frame(), scene_texture is bound to texture unit 0.

        # Configure color blending when BLEND is enabled:
        # result = source * source_alpha + destination * (1 - source_alpha)
        ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)


    def load_sprite_atlas(self, surface):
        self.sprite_atlas = self.ctx.texture(surface.get_size(), 4, pygame.image.tobytes(surface, "RGBA", True))
        self.sprite_atlas.filter = (moderngl.NEAREST, moderngl.NEAREST)

        # Prevent sampling from wrapping.
        self.sprite_atlas.repeat_x = False
        self.sprite_atlas.repeat_y = False


    def load_glyph_atlas(self, surface):
        self.glyph_atlas = self.ctx.texture(surface.get_size(), 4, pygame.image.tobytes(surface, "RGBA", True))
        self.glyph_atlas.filter = (moderngl.NEAREST, moderngl.NEAREST)

        # Prevent sampling from wrapping.
        self.glyph_atlas.repeat_x = False
        self.glyph_atlas.repeat_y = False


    def begin_frame(self):
        self.scene_fbo.use()    # Sets the scene_fbo as the destination framebuffer for subsequent sprite_vao
        # and terrain_vao renders.
        self.ctx.viewport = (0, 0, *self.render_size)   # Configures our viewport with (0, 0) as the bottom-left origin
        # and (width, height) = (640, 480). This maps NDC coordinates onto the entire scene framebuffer with bottom-left
        # origin and dimensions of render_size.
        self.ctx.enable(moderngl.BLEND)  # Allows newly rendered pixels to mix with previously rendered ones. If this
        # is disabled, images' transparent/0-alpha portions will completely overwrite images underneath. That's why this
        # is necessary.
        self.ctx.clear(0.0, 0.0, 0.0, 1.0)  # Completely wipe the current bound framebuffer (scene_fbo) and fill it
        # with solid black, in preparation for this frame's sprites to be drawn anew.


    def draw_terrain(self):
        """Renders terrain instances into the scene framebuffer using atlas texture."""
        if self.terrain_instance_count == 0:
            return
        self.sprite_atlas.use(location=0)
        self.terrain_vao.render(mode=moderngl.TRIANGLE_STRIP, vertices=4, instances=self.terrain_instance_count)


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
            # Dynamically expand the instance buffer when there are too many instances.
            self.instance_capacity = max(count, self.instance_capacity * 2)
            self.instance_buffer.orphan(self.instance_capacity * INSTANCE_STRIDE)

        self.instance_buffer.write(instances.tobytes())  # Upload sprite instance attributes to the instance buffer.
        # Bind atlas texture to texture unit 0 and render our sprite instances into the currently bound scene
        # framebuffer.
        self.sprite_atlas.use(location=0)
        self.sprite_vao.render(mode=moderngl.TRIANGLE_STRIP, vertices=4, instances=count)


    def draw_ui_widgets(self, instances):
        count = len(instances)
        if count == 0:
            return
        if count > self.widget_instance_capacity:
            # Dynamically expand the instance buffer when there are too many instances.
            self.widget_instance_capacity = max(count, self.widget_instance_capacity * 2)
            self.widget_instance_buffer.orphan(self.widget_instance_capacity * WIDGET_INSTANCE_STRIDE)

        self.widget_instance_buffer.write(instances.tobytes())  # Upload sprite instance attributes to the instance buffer.
        # Bind atlas texture to texture unit 0 and render our sprite instances into the currently bound scene
        # framebuffer.
        self.sprite_atlas.use(location=0)
        self.widget_vao.render(mode=moderngl.TRIANGLE_STRIP, vertices=4, instances=count)


    def draw_ui_text(self, instances):
        count = len(instances)
        if count == 0:
            return
        if count > self.text_instance_capacity:
            # Dynamically expand the instance buffer when there are too many instances.
            self.text_instance_capacity = max(count, self.text_instance_capacity * 2)
            self.text_instance_buffer.orphan(self.text_instance_capacity * TEXT_INSTANCE_STRIDE)

        self.text_instance_buffer.write(instances.tobytes())  # Upload text instance attributes to the instance buffer.
        # Bind atlas texture to texture unit 0 and render our sprite instances into the currently bound scene
        # framebuffer.
        self.glyph_atlas.use(location=0)
        self.text_vao.render(mode=moderngl.TRIANGLE_STRIP, vertices=4, instances=count)


    def end_frame(self):
        """Sets the screen framebuffer as the output framebuffer."""
        self.ctx.screen.use()   # Set the window framebuffer as the output framebuffer.
        self.ctx.viewport = (0, 0, *self.ctx.screen.size)   # Context's screen.size is the game display's scaled size.
        self.ctx.disable(moderngl.BLEND)  # Disable blending because the scene should overwrite the window framebuffer,
        # not blend with its contents.

        # Bind our scene texture to texture unit 0 and render our scene texture to our window framebuffer.
        self.scene_texture.use(location=0)
        self.present_vao.render(mode=moderngl.TRIANGLE_STRIP, vertices=4)
        pygame.display.flip()


    def set_camera_offset(self, camera_offset):
        self.sprite_program["camera_offset"].value = camera_offset


    def load_terrain_instances(self, instances):
        """
        Unlike dynamic sprite instances, terrain instances are static; thus, the terrain instance buffer is populated
        only once during world tilemap initialization instead of every frame.
        """
        if self.terrain_vao is not None:
            # Release the existing OpenGL terrain VAO and buffer resources before replacing them.
            self.terrain_vao.release()
            self.terrain_buffer.release()

        # Remove references to the released resources.
        self.terrain_buffer = None
        self.terrain_vao = None

        # Prevents creating an empty buffer which is prohibited by ModernGL.
        self.terrain_instance_count = len(instances)
        if self.terrain_instance_count == 0:
            return

        # Create the terrain instance buffer and its associated VAO. Later during begin_frame() our we set our output
        # framebuffer as the scene framebuffer. Then when draw_terrain is called during the draw loop, our atlas is
        # bound to texture unit 0 and terrain instances are drawn to the scene framebuffer using the atlas texture.
        self.terrain_buffer = self.ctx.buffer(instances.tobytes())
        self.terrain_vao = self.ctx.vertex_array(
            self.sprite_program,
            [
                (self.vbo, "2f 2f", "in_position", "in_uv"),
                (self.terrain_buffer, "2f 2f 4f /i", "sprite_position", "sprite_size", "sprite_uv_region")
            ]
        )


    def create_sprite_program(self):
        return self.ctx.program(
            # Example used: image of size (32 x 16) at location (64, 32) - in atlas pixel coords / pygame convention -
            # in our atlas which is size (256 x 128) at projected map space position (100, 200).
            #
            # in_position: Position relative to the origin of a unit square in local geometry coordinates.
            #   origin: top-left, X rightward, Y downward.
            # in_uv: Position relative to the origin of a unit square in local texture coordinates.
            # Determines which corner of the sprite image corresponds to the current geometry vertex.
            #   origin: bottom-left, U rightward, V upward.
            # sprite_position: Top-left of the sprite in pixel coordinates after isometric projection, including
            # anchor and elevation adjustments, but before accounting for camera translation and viewport centering.
            #   Example: projected map position at (100, 200). sprite_position -> vec2(100, 200)
            # sprite_size: Desired width and height of the rendered rectangle in pixels.
            #   Example: assume no scaling: sprite_size -> vec2(32, 16).
            # sprite_uv_region.xy: Bottom-left corner of the image within the texture atlas, in normalized UV coords.
            #   Example: bottom left corner of the image in atlas in UV coordinates.
            #       U: 64 / 256 -> 0.25
            #       V: 1 - (32 + 16) / 128 -> 0.625
            # sprite_uv_region.zw: Width and height of the sprite in the atlas, in normalized UV coords.
            #   Example:
            #       UV width: image_w / atlas_w -> 32 / 256 -> 0.125
            #       UV height: image_h / atlas_h -> 16 / 128 -> 0.125
            #       Resulting sprite_uv_region: vec4(0.25, 0.625, 0.125, 0.125)
            vertex_shader="""
            #version 330 core
            
            in vec2 in_position;
            in vec2 in_uv;
            
            in vec2 sprite_position;
            in vec2 sprite_size;
            in vec4 sprite_uv_region;
            
            // Internal display size in pixels: 640 x 480.
            uniform vec2 screen_size;
            // camera_offset: Translation in projected pixels required to bring the projected camera position
            //  to the viewport center.
            // camera_offset = viewport_center - projected_camera_position
            uniform vec2 camera_offset;

            // Output the current vertex's atlas UV coordinates.
            // These are interpolated during rasterization and passed to the fragment shader.
            out vec2 uv;
            
            void main()
            {
                // Translate the sprite origin from projected map space to screen space, then align it to whole pixels.
                // Scale the local geometry coordinates by sprite_size to obtain the position of the current vertex.
                vec2 pixel_position = floor(sprite_position + camera_offset) + in_position * sprite_size;
                
                // Convert screen-space pixel coordinates to NDC.
                // NDC reverses the Y direction from screen coordinates: screen Y increases downwards where as NDC
                // Y increases upwards. The visible range in NDC coordinates is [-1, 1] along each axis. That is,
                // NDC -> screen pixel coordinates is [-1, 1] -> [0, screen_w] and [-1, 1] -> [screen_h, 0].
                vec2 ndc;
                ndc.x = 2.0 * pixel_position.x / screen_size.x - 1.0;
                ndc.y = 1.0 - 2.0 * pixel_position.y / screen_size.y;
                
                // Output the vertex position in OpenGL's clip space. This is a mandatory OpenGL output.
                // Z = 0.0: depth is handled by sprite_system's depth ordering.
                // W = 1.0: no perspective division effect is needed.
                // If you want to add perspective mode, just replace w=1.0 with w=1.0 + 0.15 * ndc.y.
                gl_Position = vec4(ndc, 0.0, 1.0);
                
                // Scale local texture coordinates by the atlas region dimensions and translate by the atlas region
                // origin. The input vertices creates four UV corners (one per invocation): the resulting atlas
                // UV coordinates are then interpolated during rasterization.
                uv = sprite_uv_region.xy + in_uv * sprite_uv_region.zw;
            }
            """,
            fragment_shader="""
            #version 330 core
            
            // Sampler referencing the texture unit to which our atlas is bound.
            uniform sampler2D sprite_texture;
            
            // Interpolated atlas UV coordinates received from rasterization.
            in vec2 uv;
            
            // RGBA color output of the fragment shader. OpenGL automatically routes this to color attachment 0 of
            // the active framebuffer since it is the only output.
            out vec4 frag_color;
            
            void main()
            {
                // Sample the atlas texture at the interpolated UV coordinates.
                // Syntax is texture(sampler, texCoord).
                frag_color = texture(sprite_texture, uv);
            }
            """
        )


    def create_widget_program(self):
        return self.ctx.program(
            vertex_shader="""
            #version 330 core

            in vec2 in_position;
            in vec2 in_uv;

            in vec2 sprite_position;
            in vec2 sprite_size;
            in vec4 sprite_uv_region;

            // Internal display size in pixels: 640 x 480.
            uniform vec2 screen_size;

            // Output the current vertex's atlas UV coordinates.
            // These are interpolated during rasterization and passed to the fragment shader.
            out vec2 uv;

            void main()
            {
                vec2 pixel_position = floor(sprite_position) + in_position * sprite_size;

                vec2 ndc;
                ndc.x = 2.0 * pixel_position.x / screen_size.x - 1.0;
                ndc.y = 1.0 - 2.0 * pixel_position.y / screen_size.y;

                gl_Position = vec4(ndc, 0.0, 1.0);

                uv = sprite_uv_region.xy + in_uv * sprite_uv_region.zw;
            }
            """,
            fragment_shader="""
            #version 330 core

            // Sampler referencing the texture unit to which our atlas is bound.
            uniform sampler2D sprite_texture;

            // Interpolated atlas UV coordinates received from rasterization.
            in vec2 uv;

            // RGBA color output of the fragment shader. OpenGL automatically routes this to color attachment 0 of
            // the active framebuffer since it is the only output.
            out vec4 frag_color;

            void main()
            {
                // Sample the atlas texture at the interpolated UV coordinates.
                // Syntax is texture(sampler, texCoord).
                frag_color = texture(sprite_texture, uv);
            }
            """
        )


    def create_text_program(self):
        return self.ctx.program(
            vertex_shader="""
            #version 330 core

            // This is pretty much identical to the sprite_program except camera_offset isn't included in the calc so
            // I'm omitting inline comments that are identical.
            in vec2 in_position;
            in vec2 in_uv;

            in vec2 glyph_position;
            in vec2 glyph_size;
            in vec4 glyph_uv_region;
            in vec4 glyph_color;

            uniform vec2 screen_size;

            out vec2 uv;
            out vec4 color;

            void main()
            {
                // Align sprite origin to whole pixels.
                // Scale the local geometry coordinates by sprite_size to obtain the position of the current vertex.
                vec2 pixel_position = floor(glyph_position) + in_position * glyph_size;

                vec2 ndc;
                ndc.x = 2.0 * pixel_position.x / screen_size.x - 1.0;
                ndc.y = 1.0 - 2.0 * pixel_position.y / screen_size.y;

                gl_Position = vec4(ndc, 0.0, 1.0);

                uv = glyph_uv_region.xy + in_uv * glyph_uv_region.zw;
                color = glyph_color * mix(0.8, 1.0, in_uv.y);
            }
            """,
            fragment_shader="""
            #version 330 core

            // Sampler referencing the texture unit to which our atlas is bound.
            uniform sampler2D glyph_texture;

            // Interpolated atlas UV coordinates received from rasterization.
            in vec2 uv;
            in vec4 color;

            // RGBA color output of the fragment shader. OpenGL automatically routes this to color attachment 0 of
            // the active framebuffer since it is the only output.
            out vec4 frag_color;

            void main()
            {
                // Sample the atlas texture at the interpolated UV coordinates.
                // Syntax is texture(sampler, texCoord).
                frag_color = texture(glyph_texture, uv) * color;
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
                frag_color = texture(scene, uv);
            }
            """
        )