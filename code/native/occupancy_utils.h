#pragma once

#include "blocker_grid.h"


inline bool legal_tile(const BlockerGrid& static_blockers,
    const BlockerGrid& dynamic_blockers,
    int x, int y, bool own_blocker)
{
    if (!static_blockers.in_map_bounds(x, y))
    {
        return false;
    }

    if (static_blockers.get_count(x, y) > 0)
    {
        return false;
    }

    if (dynamic_blockers.get_count(x, y) > own_blocker)
    {
        return false;
    }

    return true;
}