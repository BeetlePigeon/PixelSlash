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

    Vec2i start{2, 2};
    Vec2i goal{8, 2};

    Vec2i minimum{0, 0};
    Vec2i maximum{4, 4};

    std::vector<Vec2i> actor_tiles{start};

    auto path = bounded_a_star(
        static_blockers,
        dynamic_blockers,
        start,
        goal,
        actor_tiles,
        minimum,
        maximum
    );

    for (const auto& tile : path)
    {
        std::cout << tile.x << ", " << tile.y << '\n';
    }

    return 0;
}