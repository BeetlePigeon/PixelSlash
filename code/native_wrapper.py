import os
dll_directory = os.add_dll_directory(
    r"C:\Program Files\JetBrains\CLion 2026.3.0.3\bin\mingw\bin"
)
import occupancy_native as native


BlockerGrid = native.BlockerGrid
native_legal_tile = native.legal_tile
native_Vec2i = native.Vec2i
native_bounded_a_star = native.bounded_a_star
native_multigoal_a_star = native.multigoal_a_star