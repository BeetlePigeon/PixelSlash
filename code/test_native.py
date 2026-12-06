import os


dll_directory = os.add_dll_directory(
    r"C:\Program Files\JetBrains\CLion 2026.3.0.3\bin\mingw\bin"
)


from occupancy_native import BlockerGrid, legal_tile


static_grid = BlockerGrid(10, 10)
dynamic_grid = BlockerGrid(10, 10)
dynamic_grid.update_count(2, 2, 1)
result = legal_tile(static_grid, dynamic_grid, 2, 2, True)
print(result)