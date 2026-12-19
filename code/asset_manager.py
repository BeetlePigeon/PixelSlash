from pathlib import Path
from sprite_anchor import SpriteAnchor
from facing_utils import Facing
from action_states import Action
import pygame
import math


class AssetManager:
    def __init__(self):
        self.image_metadata = {}

        base_path = Path(__file__).resolve().parent.parent
        self.graphics_path = base_path / "sprites"


    def load_player_sheets(self):
        self.load_sheet(
            animation_set="player",
            action=Action.IDLE,
            sheet=self.load_image("characters", "player_idle.png"),
            frame_w=61,
            frame_h=77,
            anchor=SpriteAnchor.PLAYER_IDLE
        )

        self.load_sheet(
            animation_set="player",
            action=Action.WALK,
            sheet=self.load_image("characters", "player_walk.png"),
            frame_w=65,
            frame_h=75,
            anchor=SpriteAnchor.PLAYER_WALK
        )


    def load_bigboy_sheets(self):
        self.load_sheet(
            animation_set="enemy",
            action=Action.IDLE,
            sheet=self.load_image("characters", "enemy_idle.png"),
            frame_w=178,
            frame_h=177,
            anchor=SpriteAnchor.ENEMY_IDLE
        )

        self.load_sheet(
            animation_set="enemy",
            action=Action.WALK,
            sheet=self.load_image("characters", "enemy_walk.png"),
            frame_w=148,
            frame_h=183,
            anchor=SpriteAnchor.ENEMY_WALK
        )


    def load_sheet(self, animation_set, action, sheet, frame_w, frame_h, anchor):
        frame_count = sheet.get_width() // frame_w
        for row, facing in enumerate(Facing):
            for col in range(frame_count):
                rect = pygame.Rect(
                    col * frame_w,
                    row * frame_h,
                    frame_w,
                    frame_h
                )
                key = f"{animation_set}_{action.action_str}_{facing.direction_str}_{col}"

                self.image_metadata[key] = {
                    "image": sheet.subsurface(rect).copy(),
                    "anchor": anchor,
                }


    def load_image(self, *path_parts):
        path = self.graphics_path.joinpath(*path_parts)
        return pygame.image.load(path)


    def load(self):
        # Player
        self.load_player_sheets()

        # Enemies
        self.load_bigboy_sheets()

        # Tiles
        self.image_metadata["block"] = {
            "image": self.load_image("tiles", "block.png"),
            "anchor": SpriteAnchor.FLOOR_BLOCK
        }
        self.image_metadata["water"] = {
            "image": self.load_image("tiles", "water.png"),
            "anchor": SpriteAnchor.FLOOR_BLOCK
        }

        # Objects
        self.image_metadata["chest"] = {
            "image": self.load_image("objects", "chest.png"),
            "anchor": SpriteAnchor.CHEST
        }

        # Debug
        self.image_metadata["waypoint_tile"] = {
            "image": self.load_image("debug", "debug_waypoint_decal.png"),
            "anchor": SpriteAnchor.FLOOR_BLOCK
        }
        self.image_metadata["goal_tile"] = {
            "image": self.load_image("debug", "debug_goal_flag.png"),
            "anchor": SpriteAnchor.DEBUG_FLAG
        }


    def pack_images(self, images, atlas_width, padding):
        """
        Pack images into horizontal shelves. This helps the atlas to be created in a space-efficient manner.

        images: sequence of (image_id, pygame.Surface) pairs.

        Returns:
            placements: image_id -> (x, y)
            used_width: actual occupied width
            used_height: actual occupied height

        Placement coordinates exclude padding.
        """

        placements = {}

        x = 0
        y = 0

        shelf_height = 0
        used_width = 0

        for image_id, image in images:
            w, h = image.get_size()

            packed_w = w + padding * 2
            packed_h = h + padding * 2

            # Start a new shelf if image doesn't fit.
            if x + packed_w > atlas_width:
                x = 0
                y += shelf_height
                shelf_height = 0

            placements[image_id] = (x + padding, y + padding)
            x += packed_w
            shelf_height = max(shelf_height, packed_h)
            used_width = max(used_width, x)

        used_height = y + shelf_height

        return placements, used_width, used_height


    def build_atlas(self, max_texture_size, padding=0):
        images = [(image_id, metadata["image"]) for image_id, metadata in self.image_metadata.items()]

        # Sort by height, tallest first.
        images.sort(key=lambda item: item[1].get_height(), reverse=True)

        total_area = 0
        max_width = 0

        for _, image in images:
            w, h = image.get_size()

            packed_w = w + padding * 2
            packed_h = h + padding * 2

            if max(packed_w, packed_h) > max_texture_size:
                raise ValueError(f"image exceeds max texture size (after adding padding={padding}")

            total_area += packed_w * packed_h
            max_width = max(max_width, packed_w)

        # Estimate a packing width and ensure it is not more than max_texture_size
        atlas_width = max(max_width, math.ceil(math.sqrt(total_area)))
        atlas_width = min(atlas_width, max_texture_size)

        # Increase the packing width if the resulting atlas is too tall.
        while True:
            placements, used_width, used_height = self.pack_images(images, atlas_width, padding)
            if used_height <= max_texture_size:
                break

            if atlas_width == max_texture_size:
                raise ValueError("images do not fit in a single atlas")

            atlas_width = min(atlas_width * 2, max_texture_size)

        atlas_width = used_width
        atlas_height = used_height
        atlas = pygame.Surface((atlas_width, atlas_height), pygame.SRCALPHA)

        for image_id, image in images:
            x, y = placements[image_id]
            w, h = image.get_size()

            atlas.blit(image, (x, y))
            metadata = self.image_metadata[image_id]

            metadata["size"] = (w, h)
            metadata["atlas_id"] = 0
            # UV coordinates are normalized: (0, 0) is the bottom left corner, (1, 1) is the top right corner.
            # Converts the image's top-left origin pixel coordinates to the bottom-left origin UV coordinates of
            # its atlas region, while also normalizing the dimensions.
            metadata["uv_region"] = (x / atlas_width, 1.0 - (y + h) / atlas_height, w / atlas_width, h / atlas_height)

        return atlas