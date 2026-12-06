#include <iostream>
#include <queue>
#include <vector>
#include <functional>
#include "blocker_grid.h"
#include "occupancy_utils.h"
#include "a_star.h"
#include "vec2i.h"


int main()
{
    BlockerGrid static_blockers(10, 10);
    BlockerGrid dynamic_blockers(10, 10);

    Vec2i central_tile{5, 5};

    std::vector<Vec2i> goals{
        {3, 3},
        {3, 5},
        {4, 5},
        {5, 6}
    };

    std::vector<Vec2i> actor_tiles{{4, 5}};

    // Block one potential goal.
    static_blockers.update_count(5, 6, 1);

    // Actor's own occupancy should not invalidate its goal.
    dynamic_blockers.update_count(4, 5, 1);

    auto ordered_goals = prepare_goals(
        static_blockers,
        dynamic_blockers,
        goals,
        actor_tiles,
        central_tile,
        2.1
    );

    Vec2i node{2, 5};

    double h = weighted_h(node, central_tile, ordered_goals);

    std::cout << h << '\n';

    for (const auto& [bound_offset, penalty, tile] : ordered_goals)
    {
        std::cout << tile.x << ", " << tile.y
                  << " | " << penalty
                  << " | " << bound_offset << '\n';
    }

    return 0;
}