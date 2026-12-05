import os


dll_directory = os.add_dll_directory(
    r"C:\Program Files\JetBrains\CLion 2026.3.0.3\bin\mingw\bin"
)


from occupancy_native import BlockerGrid


grid = BlockerGrid(10, 10)
print(grid.get_count(2, 2))
grid.update_count(2, 2, 1)
print(grid.get_count(2, 2))