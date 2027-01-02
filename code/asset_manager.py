from pathlib import Path
from facing_utils import Facing
from action_states import Idle, Walk, Attack
from sprite_anchor import SpriteAnchor
from chat_utils import char_set
import pygame
import pygame.freetype
import math


EIGHT_WAY_DIRS = [
    Facing.S,
    Facing.SW,
    Facing.W,
    Facing.NW,
    Facing.N,
    Facing.NE,
    Facing.E,
    Facing.SE
]

CUSTOM_EIGHT_WAY_DIRS = [
    Facing.N,
    Facing.NE,
    Facing.E,
    Facing.SE,
    Facing.S,
    Facing.SW,
    Facing.W,
    Facing.NW
]


class AnimationClip:
    """Specifies the number of ticks each frame of an animation sequence should play."""
    def __init__(self, frame_timings: tuple[int, ...]):
        self.frame_count = len(frame_timings)

        tick_frames = []
        for index, duration in enumerate(frame_timings):
            for _ in range(duration):
                tick_frames.append(index)
        self.tick_frames = tuple(tick_frames)


    def frame_index(self, elapsed: int):
        return self.tick_frames[elapsed % len(self.tick_frames)]


class AssetManager:
    """
    Stores metadata for each texture atlas along with animation_clips, a table that dictates animation lengths
    and number of ticks per animation frame.
    """
    def __init__(self):
        self.image_metadata = {}
        self.glyph_metadata = {}
        # image_metadata["player_idle_s_0"] ->
        # {
        #   "image": <<pygame Surf>>
        #   "anchor": SpriteAnchor.PLAYER_IDLE
        #   "size": (36, 64)
        #   "uv_region: (0.235, 0.250, 0.05, 0.10)
        # }

        base_path = Path(__file__).resolve().parent.parent
        self.graphics_path = base_path / "sprites"
        self.fonts_path = base_path / "fonts"

        # animation_clips specifies which frame of an animation/sprite sheet row to use for a given tick.
        #
        # They can be configured so that certain frames last greater or fewer ticks than other frames for a given
        # animation.
        #
        # Since each animation clip is tied to an action state, if the action state doesn't loop then the
        # duration of the state is how long the animation should last. If the sum of animation frames is fewer than this
        # limit, the animation will loop for the remaining ticks.
        #
        # Make sure the animation frame lengths add up to the number of action state ticks. The action state is the
        # source of truth for animation length.

        # Example:
        # ("player", Action.DIE): AnimationClip((2,) * 2)
        # self.animation_clips["player, Action.IDLE].frame_count = 2
        # self.animation_clips["player, Action.IDLE].tick_frames = (0, 0, 1, 1)
        #   -> the DIE action state has a 4 tick animation: use frame 0 on first tick, frame 0 on second tick,
        # frame 1 on third tick, and frame 1 on fourth tick.
        self.animation_clips = {
            ("player", Idle.animation_str): AnimationClip((5,) * 6),
            ("player", Walk.animation_str): AnimationClip((5,) * 6),
            ("player", Attack.animation_str): AnimationClip((3,) * 7),

            ("small_enemy", Idle.animation_str): AnimationClip((5,) * 10),
            ("small_enemy", Walk.animation_str): AnimationClip((4,) * 8),

            ("big_enemy", Idle.animation_str): AnimationClip((5,) * 8),
            ("big_enemy", Walk.animation_str): AnimationClip((4,) * 8),
        }


    def load_sprites(self):
        """
        Loads all the sprites used in the game and pairs them along with their metadata to their animation key in
        image_metadata.
        """
        # Player
        self.load_player_sheets()

        # Enemies
        self.load_small_enemy_sheets()
        self.load_big_enemy_sheets()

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

        # Debug visuals
        self.image_metadata["debug_menu_panel"] = {
            "image": self.load_image("ui", "debug_menu_panel.png"),
            "anchor": SpriteAnchor.DEFAULT_ANCHOR,
        }
        self.image_metadata["debug_menu_box"] = {
            "image": self.load_image("ui", "debug_menu_box.png"),
            "anchor": SpriteAnchor.DEFAULT_ANCHOR,
        }
        self.image_metadata["waypoint_tile"] = {
            "image": self.load_image("debug", "debug_waypoint_decal.png"),
            "anchor": SpriteAnchor.FLOOR_BLOCK
        }
        self.image_metadata["goal_tile"] = {
            "image": self.load_image("debug", "debug_goal_flag.png"),
            "anchor": SpriteAnchor.DEBUG_FLAG
        }
        self.image_metadata["cpos_indicator"] = {
            "image": self.load_image("debug", "cpos_indicator.png"),
            "anchor": SpriteAnchor.CPOS_INDICATOR
        }


    def load_player_sheets(self):
        """Loads spritesheets per player animation."""
        self.load_sheet(
            animation_set="player",
            action_state=Idle,
            sheet=self.load_image("characters", "player_idle.png"),
            directions=CUSTOM_EIGHT_WAY_DIRS,
            anchor=SpriteAnchor.PLAYER_IDLE
        )

        self.load_sheet(
            animation_set="player",
            action_state=Walk,
            sheet=self.load_image("characters", "player_walk.png"),
            directions=CUSTOM_EIGHT_WAY_DIRS,
            anchor=SpriteAnchor.PLAYER_WALK
        )

        self.load_sheet(
            animation_set="player",
            action_state=Attack,
            sheet=self.load_image("characters", "player_attack.png"),
            directions=CUSTOM_EIGHT_WAY_DIRS,
            anchor=SpriteAnchor.PLAYER_WALK
        )


    def load_small_enemy_sheets(self):
        self.load_sheet(
            animation_set="small_enemy",
            action_state=Idle,
            sheet=self.load_image("characters", "small_enemy_idle.png"),
            directions=EIGHT_WAY_DIRS,
            anchor=SpriteAnchor.SMALL_ENEMY_IDLE
        )

        self.load_sheet(
            animation_set="small_enemy",
            action_state=Walk,
            sheet=self.load_image("characters", "small_enemy_walk.png"),
            directions=EIGHT_WAY_DIRS,
            anchor=SpriteAnchor.SMALL_ENEMY_WALK
        )


    def load_big_enemy_sheets(self):
        self.load_sheet(
            animation_set="big_enemy",
            action_state=Idle,
            sheet=self.load_image("characters", "big_enemy_idle.png"),
            directions=EIGHT_WAY_DIRS,
            anchor=SpriteAnchor.BIG_ENEMY_IDLE
        )

        self.load_sheet(
            animation_set="big_enemy",
            action_state=Walk,
            sheet=self.load_image("characters", "big_enemy_walk.png"),
            directions=EIGHT_WAY_DIRS,
            anchor=SpriteAnchor.BIG_ENEMY_WALK
        )


    def load_sheet(self, animation_set, action_state, sheet, directions, anchor):
        """
        Processes a sprite sheet to associate each frame of each facing direction of each animation with its key and
        sprite anchor and stores these in AssetManager.image_metadata dict.
        The other image_metadata components of the images are later built by the build_atlas function.
        """
        frames = self.animation_clips[animation_set, action_state.animation_str].frame_count

        # Catch incorrectly built sprite sheets
        assert sheet.get_width() % frames == 0
        assert sheet.get_height() % len(directions) == 0

        frame_w = sheet.get_width() // frames
        frame_h = sheet.get_height() // len(directions)
        for row, facing in enumerate(directions):
            for col in range(frames):
                rect = pygame.Rect(
                    col * frame_w,
                    row * frame_h,
                    frame_w,
                    frame_h
                )
                key = f"{animation_set}_{action_state.animation_str}_{facing.direction_str}_{col}"

                self.image_metadata[key] = {
                    "image": sheet.subsurface(rect).copy(),
                    "anchor": anchor,
                }


    def load_image(self, *path_parts):
        """Creates a pygame Surface with the image from the specified location."""
        path = self.graphics_path.joinpath(*path_parts)
        return pygame.image.load(path)


    def load_fonts(self):
        """Loads individual font/size combinations."""
        self.load_font("thaleah", 16, "thaleah.ttf")
        self.load_font("boldpixels", 16, "boldpixels.ttf")
        self.load_font("roboto", 18, "roboto.ttf")


    def load_font(self, font_name, font_size, *path_parts):
        """Turns a font .ttf file into a set of glyph images and stores them along with their metadata."""
        path = self.fonts_path.joinpath(*path_parts)
        font = pygame.freetype.Font(path)
        font.antialiased = False
        for pair in char_set.values():
            for char in pair:
                surface, rect = font.render(char, fgcolor="white", size=font_size)
                metrics = font.get_metrics(char, size=font_size)[0]
                h_advance = metrics[4]
                key = f"{font_name}_{font_size}_{char}"
                self.glyph_metadata[key] = {
                    "image": surface,
                    "size": surface.get_size(),
                    "offset": (rect.x, -rect.y),
                    "advance": h_advance,
                }


    @staticmethod
    def pack_images(images, atlas_width, padding):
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


    def build_atlas(self, image_library, max_texture_size, padding=0):
        """
        Builds a texture atlas: a pygame Surface containing a packed arrangement of images. Stores the relevant
        metadata to retrieve the keyed image from this single Surface in image_metadata for the sprite atlas and
        glyph_metadata for the font atlas.

        Currently only a single sprite atlas is used for the entire game. Later, multiple sprite atlases may be used
        (e.g. an atlas for sprites that are used throughout the game + additional atlases that have area-specific
        sprites). This would reduce the amount of memory used by sprites at any given time (called 'asset streaming'.)
        """
        images = [(image_id, metadata["image"]) for image_id, metadata in image_library.items()]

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
            metadata = image_library[image_id]

            metadata["size"] = (w, h)
            # UV coordinates are normalized: (0, 0) is the bottom left corner, (1, 1) is the top right corner.
            # Converts the image's top-left origin pixel coordinates to the bottom-left origin UV coordinates of
            # its atlas region, while also normalizing the dimensions.
            metadata["uv_region"] = (x / atlas_width, 1.0 - (y + h) / atlas_height, w / atlas_width, h / atlas_height)

        return atlas