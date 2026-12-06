#include <pybind11/pybind11.h>
#include "blocker_grid.h"
#include "occupancy_utils.h"

namespace py = pybind11;

// Exposes native classes and functions to Python.
PYBIND11_MODULE(occupancy_native, m)
{
    py::class_<BlockerGrid>(m, "BlockerGrid")
        .def(py::init<int, int>())
        .def("in_bounds", &BlockerGrid::in_bounds)
        .def("get_count", &BlockerGrid::get_count)
        .def("update_count", &BlockerGrid::update_count);

    m.def("legal_tile", &legal_tile);
}