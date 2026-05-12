cmake_minimum_required(VERSION 3.20)
project(aethertrack_core LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(aethertrack_core
    src/core.cpp
)

target_include_directories(aethertrack_core PUBLIC include)

add_executable(aethertrack_core_demo
    src/main.cpp
)

target_link_libraries(aethertrack_core_demo PRIVATE aethertrack_core)

