import bpy
import math
import numpy as np
from pathlib import Path
from tempfile import TemporaryDirectory

scene = bpy.context.scene
root = bpy.data.objects["SpriteRoot"]

output_path = bpy.path.abspath("//player_walk.png")

directions = {
    "N": 135,
    "NE": 90,
    "E": 45,
    "SE": 0,
    "S": -45,
    "SW": -90,
    "W": -135,
    "NW": 180,
}

scale = scene.render.resolution_percentage / 100
frame_width = int(scene.render.resolution_x * scale)
frame_height = int(scene.render.resolution_y * scale)

frames = range(scene.frame_start, scene.frame_end + 1)
sheet_width = frame_width * len(frames)
sheet_height = frame_height * len(directions)

# Allocate empty RGBA spritesheet
sheet_pixels = np.zeros((sheet_height, sheet_width, 4), dtype=np.float32)

# Preserve the original scene state for restoring after
original_rotation = root.rotation_euler.z
original_frame = scene.frame_current
original_filepath = scene.render.filepath

try:
    with TemporaryDirectory() as temp_dir:
        frame_path = str(Path(temp_dir) / "frame.png")

        for row, (direction, angle) in enumerate(directions.items()):
            root.rotation_euler.z = math.radians(angle)

            for col, frame in enumerate(frames):
                scene.frame_set(frame)
                scene.render.filepath = frame_path

                # Render current frame
                bpy.ops.render.render(write_still=True)

                # Read rendered image
                image = bpy.data.images.load(frame_path, check_existing=False)

                try:
                    if tuple(image.size) != (frame_width, frame_height):
                        raise ValueError("Unexpected frame dimensions")

                    pixels = np.empty(frame_width * frame_height * 4, dtype=np.float32)

                    image.pixels.foreach_get(pixels)

                    pixels = pixels.reshape(frame_height, frame_width, 4)

                    x = col * frame_width
                    y = sheet_height - (row + 1) * frame_height

                    sheet_pixels[y:y + frame_height, x:x + frame_width] = pixels

                finally:
                    bpy.data.images.remove(image)

                print(f"Rendered {direction}, frame {frame}")

    # Create the final Blender image.
    sheet = bpy.data.images.new(
        "Spritesheet",
        width=sheet_width,
        height=sheet_height,
        alpha=True
    )

    sheet.alpha_mode = "STRAIGHT"
    sheet.colorspace_settings.name = "sRGB"
    sheet.pixels.foreach_set(sheet_pixels.ravel())
    sheet.update()

    # Save the spritesheet.
    sheet.filepath_raw = output_path
    sheet.file_format = "PNG"
    sheet.save()

finally:
    root.rotation_euler.z = original_rotation
    scene.frame_set(original_frame)
    scene.render.filepath = original_filepath

print(f"Spritesheet saved to {output_path}")