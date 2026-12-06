#pragma once

#include <algorithm>
#include <cstdlib>
#include <utility>
#include <array>
#include <queue>
#include <vector>
#include <optional>
#include <unordered_map>
#include <limits>
#include "vec2i.h"
#include "occupancy_utils.h"


constexpr int ORTH_COST = 10;
constexpr int DIAG_COST = 14;

inline constexpr std::array<std::pair<Vec2i, int>, 8> DIRECTIONS{{
    {{1, 0}, ORTH_COST},     // East
    {{-1, 0}, ORTH_COST},    // West
    {{0, 1}, ORTH_COST},     // South
    {{0, -1}, ORTH_COST},    // North
    {{1, 1}, DIAG_COST},     // Southeast
    {{-1, -1}, DIAG_COST},   // Northwest
    {{-1, 1}, DIAG_COST},    // Southwest
    {{1, -1}, DIAG_COST},    // Northeast
}};

// Converts a tile within the search bounds into a local array index.
inline int get_search_index(const Vec2i& tile, const Vec2i& minimum, int search_width)
{
    return (tile.y - minimum.y) * search_width + (tile.x - minimum.x);
}

// Reconstructs a path found by A* from start to goal inclusive.
// Returns tile coordinates in traversal order.
inline std::vector<Vec2i> reconstruct_path(const std::vector<Vec2i>& came_from,
    const Vec2i& start, const Vec2i& goal, const Vec2i& minimum, int search_width)
{
    std::vector<Vec2i> path;
    Vec2i current = goal;

    while (current != start)
    {
        path.push_back(current);
        current = came_from[get_search_index(current, minimum, search_width)];
    }

    path.push_back(start);
    std::reverse(path.begin(), path.end());

    return path;
}

inline std::vector<Vec2i> reconstruct_path(const std::unordered_map<Vec2i, Vec2i, Vec2iHash>& came_from,
    const Vec2i& start, const Vec2i& goal)
{
    std::vector<Vec2i> path;
    Vec2i current = goal;

    while (current != start)
    {
        path.push_back(current);
        current = came_from.at(current);
    }

    path.push_back(start);
    std::reverse(path.begin(), path.end());

    return path;
}
// A node in the A* frontier.
// f: Estimated total path cost from the start tile to this node tile.
// g: Actual path cost from the start tile to this node tile.
struct PathNode
{
    double f;
    int g;
    Vec2i tile;

    bool operator>(const PathNode& other) const
    {
        if (f != other.f)
        {
            return f > other.f;
        }

        if (g != other.g)
        {
            return g > other.g;
        }

        if (tile.x != other.tile.x)
        {
            return tile.x > other.tile.x;
        }

        return tile.y > other.tile.y;
    }
};

// A valid potential goal and its precomputed heuristic values.
struct GoalNode
{
    double bound_offset;
    double penalty;
    Vec2i tile;
};

// Octile distance using integer movement costs.
inline int heuristic(const Vec2i& start, const Vec2i& goal)
{
    int dx = std::abs(goal.x - start.x);
    int dy = std::abs(goal.y - start.y);

    return ORTH_COST * std::max(dx, dy)
        + (DIAG_COST - ORTH_COST) * std::min(dx, dy);
}

// Filters illegal goals and sorts them ascendingly by bound_offset.
inline std::vector<GoalNode> prepare_goals(
    const BlockerGrid& static_blockers,
    const BlockerGrid& dynamic_blockers,
    const std::vector<Vec2i>& goals,
    const std::vector<Vec2i>& actor_tiles,
    const Vec2i& central_tile,
    double weight)
{
    std::vector<GoalNode> ordered_goals;

    for (const auto& goal: goals)
    {
        bool own_blocker = std::find(actor_tiles.begin(), actor_tiles.end(), goal) != actor_tiles.end();

        if (!legal_tile(static_blockers, dynamic_blockers, goal.x, goal.y, own_blocker))
        {
            continue;
        }

        int radius = heuristic(goal, central_tile);
        double penalty = weight * radius;
        double bound_offset = penalty - radius;

        ordered_goals.push_back({bound_offset, penalty, goal});
    }

    std::sort(ordered_goals.begin(), ordered_goals.end(), [](const GoalNode& a, const GoalNode& b)
    {
        return a.bound_offset < b.bound_offset;
    });

    return ordered_goals;
}

// Returns the lowest estimated cost of reaching any valid goal,
// including its engagement penalty.
// Uses precomputed bound offsets to skip unnecessary evaluations.
inline double weighted_h(
    const Vec2i& node,
    const Vec2i& central_tile,
    const std::vector<GoalNode>& ordered_goals)
{
    int node_radius = heuristic(node, central_tile);
    double best = std::numeric_limits<double>::infinity();

    for (const auto& [bound_offset, penalty, goal] : ordered_goals)
    {
        if (node_radius + bound_offset >= best)
        {
            break;
        }

        double score = heuristic(node, goal) + penalty;

        if (score < best)
        {
            best = score;
        }
    }

    return best;
}

// Returns legal neighboring tiles and their movement costs.
// The supplied static and dynamic blocker grids should correspond to the actor's footprint type,
// so single_static + single_dynamic if the actor footprint is 'single', etc.
// actor_tiles contains the actor's own blocking contributions,
// which are used to evaluate dynamic blockage correctly.
inline std::vector<std::pair<Vec2i, int>> get_legal_neighbors(
    const BlockerGrid& static_blockers,
    const BlockerGrid& dynamic_blockers,
    const Vec2i& current,
    const std::vector<Vec2i>& actor_tiles)
{
    std::vector<std::pair<Vec2i, int>> neighbors;

    for (const auto& [direction, move_cost] : DIRECTIONS)
    {
        Vec2i neighbor = current + direction;

        bool own_blocker = std::find(
            actor_tiles.begin(), actor_tiles.end(), neighbor
            ) != actor_tiles.end();

        if (!legal_tile(static_blockers, dynamic_blockers, neighbor.x, neighbor.y, own_blocker))
        {
            continue;
        }

        neighbors.push_back({neighbor, move_cost});
    }
    return neighbors;
}

// Searches for a path to the goal or the closest reachable
// tile to the goal within the given search bounds.
//
// The blocker grids correspond to the actor's footprint:
// 'single' would use single_static_blockers along with
// single_dynamic_blockers, for example.
// actor_tiles is used to determine actor's own blocking
// contribution.
// minimum and maximum define inclusive search bounds and
// must contain the start tile.
//
// Returns a path in tile coordinates, including the start.
// An empty path indicates that the search failed.
inline std::vector<Vec2i> bounded_a_star(
    const BlockerGrid& static_blockers,
    const BlockerGrid& dynamic_blockers,
    const Vec2i& start,
    const Vec2i& goal,
    const std::vector<Vec2i>& actor_tiles,
    const Vec2i& minimum,
    const Vec2i& maximum)
{
    if (!static_blockers.in_map_bounds(start.x, start.y))
    {
        return {}; // Start node must be in map boundaries. If this line triggers, the actor is OOB.
    }

    // Used for search throttling
    int nodes_expanded = 0;

    // Used for array indexing
    int search_width = maximum.x - minimum.x + 1;
    int search_height = maximum.y - minimum.y + 1;

    Vec2i best_partial = start;
    std::pair<int, int> best_partial_score{heuristic(start, goal), 0}; // (h, g)

    // Initialize search
    std::priority_queue<PathNode, std::vector<PathNode>, std::greater<PathNode>> frontier; // (f, g, node)
    frontier.push({heuristic(start, goal), 0, start});
    // Max # of nodes in search is w * h, so that's why g_score and came_from are given this many elements.
    // g_score for each element is initialized to infinity but will get updated during search.
    std::vector<int> g_score(search_width * search_height, std::numeric_limits<int>::max());
    std::vector<Vec2i> came_from(search_width * search_height);
    g_score[get_search_index(start, minimum, search_width)] = 0; // Only starting node has known cost so far.

    // Search loop
    while (!frontier.empty())
    {
        auto [f, g, current] = frontier.top();
        frontier.pop();

        int current_index = get_search_index(current, minimum, search_width);

        // Ignore outdated priority queue entries.
        if (g != g_score[current_index])
        {
            continue;
        }

        nodes_expanded += 1;

        std::pair<int, int> score{heuristic(current, goal), g};

        if (score < best_partial_score)
        {
            best_partial = current;
            best_partial_score = score;
        }

        // Successful pathfind.
        if (current == goal)
        {
            return reconstruct_path(came_from, start, goal, minimum, search_width);
        }

        // Expand neighbors.
        for (const auto& [neighbor, move_cost] : get_legal_neighbors(
            static_blockers, dynamic_blockers, current, actor_tiles))
        {
            if (neighbor.x < minimum.x || neighbor.x > maximum.x ||
                neighbor.y < minimum.y || neighbor.y > maximum.y)
            {
                continue;
            }

            int new_cost = g + move_cost;
            int neighbor_index = get_search_index(neighbor, minimum, search_width);
            if (new_cost < g_score[neighbor_index])
            {
                g_score[neighbor_index] = new_cost;
                came_from[neighbor_index] = current;
                int f = new_cost + heuristic(neighbor, goal);
                frontier.push({f, new_cost, neighbor});
            }
        }
    }

    // Gives the path that provides best progress towards goal tile since search failed.
    if (best_partial != start)
    {
        return reconstruct_path(came_from, start, best_partial, minimum, search_width);
    }

    // Search failed.
    return {};
}

inline std::vector<Vec2i> multigoal_a_star(
    const BlockerGrid& static_blockers,
    const BlockerGrid& dynamic_blockers,
    const Vec2i& start,
    const std::vector<Vec2i>& goals,
    const Vec2i& central_tile,
    const std::vector<Vec2i>& actor_tiles,
    int max_expansions,
    double weight)
{
    if (!static_blockers.in_map_bounds(start.x, start.y))
    {
        return {}; // Start node must be in map boundaries. If this line triggers, the actor is OOB.
    }

    auto ordered_goals = prepare_goals(static_blockers, dynamic_blockers,
        goals, actor_tiles, central_tile, weight);

    if (ordered_goals.empty())
    {
        return {};
    }

    std::unordered_map<Vec2i, double, Vec2iHash> penalties;

    for (const auto& goal : ordered_goals)
    {
        penalties[goal.tile] = goal.penalty;
    }

    std::priority_queue<PathNode, std::vector<PathNode>, std::greater<PathNode>> frontier;

    frontier.push({weighted_h(start, central_tile, ordered_goals), 0, start});

    std::unordered_map<Vec2i, int, Vec2iHash> g_score;
    std::unordered_map<Vec2i, Vec2i, Vec2iHash> came_from;

    g_score[start] = 0;

    int nodes_expanded = 0;

    std::optional<Vec2i> best_goal;
    double best_score = std::numeric_limits<double>::infinity();

    // Search loop
    while (!frontier.empty() && nodes_expanded < max_expansions)
    {
        auto [f, g, current] = frontier.top();
        frontier.pop();

        // Ignore outdated priority queue entries.
        if (g != g_score.at(current))
        {
            continue;
        }

        // No remaining path can improve the best solution.
        if (f >= best_score)
        {
            break;
        }

        nodes_expanded++;

        auto it = penalties.find(current);

        if (it != penalties.end())
        {
            double score = g + it->second;

            if (score < best_score)
            {
                best_score = score;
                best_goal = current;
            }
        }

        // Expand neighbors
        for (const auto& [neighbor, move_cost] : get_legal_neighbors(static_blockers,
            dynamic_blockers, current, actor_tiles))
        {
            int new_cost = g + move_cost;

            auto it = g_score.find(neighbor);

            if (it == g_score.end() || new_cost < it->second)
            {
                g_score[neighbor] = new_cost;
                came_from[neighbor] = current;

                double f = new_cost + weighted_h(neighbor, central_tile, ordered_goals);

                frontier.push({f, new_cost, neighbor});
            }
        }
    }

    if (best_goal.has_value())
    {
        return reconstruct_path(came_from, start, best_goal.value());
    }

    return {};
}