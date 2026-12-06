#pragma once

#include <functional>
#include <cstddef>


// Represents a two-dimensional integer coordinate.
struct Vec2i
{
    int x;
    int y;

    Vec2i operator+(const Vec2i& other) const
    {
        return Vec2i{x + other.x, y + other.y};
    }

    bool operator==(const Vec2i& other) const
    {
        return x==other.x && y==other.y;
    }

    bool operator!=(const Vec2i& other) const
    {
        return x!=other.x || y!=other.y;
    }
};

struct Vec2iHash
{
    std::size_t operator()(const Vec2i& tile) const
    {
        std::size_t x = std::hash<int>{}(tile.x);
        std::size_t y = std::hash<int>{}(tile.y);

        return x ^ (y + 0x9e3779b9 + (x << 6) + (x >> 2));
    }
};