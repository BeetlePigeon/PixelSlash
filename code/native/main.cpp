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
    Vec2i minimum{0, 0};
    int search_width = 5;
    int search_height = 5;

    std::vector<Vec2i> came_from(search_width * search_height);

    Vec2i start{0, 1};
    Vec2i goal{4, 3};

    came_from[get_search_index({1, 1}, minimum, search_width)] = start;
    came_from[get_search_index({2, 2}, minimum, search_width)] = {1, 1};
    came_from[get_search_index({3, 2}, minimum, search_width)] = {2, 2};
    came_from[get_search_index({4, 3}, minimum, search_width)] = {3, 2};

    auto path = reconstruct_path(
        came_from, start, goal, minimum, search_width
    );

    for (const auto& tile : path)
    {
        std::cout << tile.x << ", " << tile.y << '\n';
    }

    return 0;
}