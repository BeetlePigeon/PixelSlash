TEXT_COLORS = {
            "white": (1.0, 1.0, 1.0, 1.0),
            "red": (1.0, 0.0, 0.0, 1.0),
            "green": (0.0, 1.0, 0.0, 1.0),
            "yellow": (1.0, 1.0, 0.0, 1.0),
            "gold": (165/255, 146/255, 99/255, 1.0),
        }


def string_to_glyphs(asset_manager, string, render_pos, font_name, font_size, color):
    """Turns a string into glyph instance data that can be uploaded to a framebuffer for GPU rendering."""
    metadata = asset_manager.glyph_metadata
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