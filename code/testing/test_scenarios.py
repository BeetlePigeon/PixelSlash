from objects import Vec2i


def open_chase_spawns():
    tiles = []
    for y in range(1, 6):
        for x in range(1, 11):
            spawn_x = 3 * x + 2
            spawn_y = 3 * y + 1
            tiles.append(Vec2i(spawn_x, spawn_y))
    return {
        "small": tiles,
        "big": [],
    }


def collapse_inward_spawns():
    return {
        "small": [
            Vec2i(5, 5),
            Vec2i(7, 7),
            Vec2i(5, 7),
            Vec2i(7, 5),
            Vec2i(5, 9),
        ],
        "big": [],
    }


def chaotic_battle_spawns():
    return {
        "small": [
            Vec2i(5, 5),
            Vec2i(5, 7),
            Vec2i(5, 9),
            Vec2i(7, 5),
            Vec2i(7, 7),
            Vec2i(7, 9),
            Vec2i(9, 5),
            Vec2i(9, 7),
            Vec2i(9, 9),

            Vec2i(15, 15),
            Vec2i(15, 17),
            Vec2i(15, 19),
            Vec2i(17, 15),
            Vec2i(17, 17),
            Vec2i(17, 19),
            Vec2i(19, 15),
            Vec2i(19, 17),
            Vec2i(19, 19),
        ],
        "big": [
            Vec2i(15, 21),
            Vec2i(12, 21),
            Vec2i(15, 17),

            Vec2i(5, 14),
            Vec2i(9, 15),
            Vec2i(13, 16),
        ]
    }


open_chase = {
    "area_map": "open_map",
    "enemy_positions": open_chase_spawns(),
    "inputs": {
            16: [("move_mouse", (320, 50))],
            17: [("mouse_press", 0)],
            18: [("mouse_release", 0)],
            250: [("move_mouse", (20, 450))],
            251: [("mouse_press", 0)],
            252: [("mouse_release", 0)],
        }
    }


collapse_inwards = {
    "area_map": "collapse_scenario_map",
    "enemy_positions": collapse_inward_spawns(),
    "inputs": {
        32: [("move_mouse", (350, 300))],
        33: [("mouse_press", 0)],
        34: [("mouse_release", 0)],
        300: [("move_mouse", (290, 180))],
        301: [("mouse_press", 0)],
        302: [("mouse_release", 0)],
    }
}


chaotic_battle = {
    "area_map": "collapse_scenario_map",
    "enemy_positions": chaotic_battle_spawns(),
    "inputs": {
            1: [("move_mouse", (50, 40))],
            2: [("mouse_press", 0)],
            3: [("mouse_release", 0)],
            6: [("move_mouse", (200, 250))],
            7: [("mouse_press", 0)],
            8: [("mouse_release", 0)],
            252: [("move_mouse", (100, 440))],
            253: [("mouse_press", 0)],
            254: [("mouse_release", 0)],

        }
    }

scenarios = {
    "open_chase": open_chase,
    "collapse_inwards": collapse_inwards,
    "chaotic_battle": chaotic_battle,
}