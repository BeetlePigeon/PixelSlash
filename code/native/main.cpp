#include <iostream>
#include "blocker_grid.h"

int main()
{
    BlockerGrid grid(5, 4);

    grid.update_count(2, 1, 1);
    grid.update_count(2, 1, 1);

    std::cout << grid.get_count(2, 1) << '\n';
    return 0;
}