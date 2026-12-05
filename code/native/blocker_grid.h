#pragma once

#include <vector>
#include <cstdint>


// Contiguous two-dimensional grid of dynamic blocker counts.
// Each element represents the number of entities blocking
// placement of a particular footprint at that tile.
//
// Coordinates are zero-based.
// Elements are stored in row-major order.
class BlockerGrid
{
private:
    int width;
    int height;
    std::vector<std::uint16_t> counts;

    // Converts tile coordinates into a linear index.
    int get_index(int x, int y) const
    {
        return y * width + x;
    }

public:
    BlockerGrid(int w, int h)
        : width(w), height(h), counts(w * h, 0)
    {
    }

    // Determines if tile (x, y) is within the map boundaries.
    bool in_bounds(int x, int y) const
    {
        return x >= 0 && x < width && y >= 0 && y < height;
    }

    // Gets the occupancy count of tile (x, y).
    std::uint16_t get_count(int x, int y) const
    {
        return counts[get_index(x, y)];
    }

    // Either adds 1 or removes 1 from the count of tile (x, y).
    void update_count(int x, int y, int delta)
    {
        counts[get_index(x, y)] += delta;
    }
};


