cmake_minimum_required(VERSION 4.4)
project(native)

set(CMAKE_CXX_STANDARD 17)

add_executable(native main.cpp)

find_package(Python COMPONENTS Interpreter Development.Module REQUIRED)
find_package(pybind11 CONFIG REQUIRED)

pybind11_add_module(occupancy_native bindings.cpp)
if(MINGW)
    target_link_options(occupancy_native PRIVATE
            -static-libgcc
            -static-libstdc++
    )

    target_link_libraries(occupancy_native PRIVATE
            "-Wl,-Bstatic,-lstdc++,-lwinpthread,-Bdynamic"
    )
endif()