import os


dll_directory = os.add_dll_directory(
    r"C:\Program Files\JetBrains\CLion 2026.3.0.3\bin\mingw\bin"
)

import occupancy_native as native

static_blockers = native.BlockerGrid(10, 10)
dynamic_blockers = native.BlockerGrid(10, 10)

start = native.Vec2i(2, 2)
goal = native.Vec2i(8, 2)

minimum = native.Vec2i(0, 0)
maximum = native.Vec2i(4, 4)

actor_tiles = [start]

dynamic_blockers.update_count(start.x, start.y, 1)

path = native.bounded_a_star(
    static_blockers,
    dynamic_blockers,
    start,
    goal,
    actor_tiles,
    minimum,
    maximum
)

print(type(path))

for tile in path:
    print(tile.x, tile.y)