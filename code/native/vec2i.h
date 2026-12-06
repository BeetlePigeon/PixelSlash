#pragma once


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