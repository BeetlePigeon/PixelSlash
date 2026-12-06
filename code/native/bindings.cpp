#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "vec2i.h"
#include "blocker_grid.h"
#include "a_star.h"
#include "occupancy_utils.h"

namespace py = pybind11;

// Exposes native classes and functions to Python.
PYBIND11_MODULE(occupancy_native, m)
{
    py::class_<BlockerGrid>(m, "BlockerGrid")
        .def(py::init<int, int>())
        .def("in_map_bounds", &BlockerGrid::in_map_bounds)
        .def("get_count", &BlockerGrid::get_count)
        .def("update_count", &BlockerGrid::update_count);

    py::class_<Vec2i>(m, "Vec2i")
        .def(py::init<int, int>())
        .def_readwrite("x", &Vec2i::x)
        .def_readwrite("y", &Vec2i::y);

    m.def("legal_tile", &legal_tile);
    m.def("bounded_a_star", &bounded_a_star);
    m.def("multigoal_a_star", &multigoal_a_star);
}
