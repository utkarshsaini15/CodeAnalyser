cmake_minimum_required(VERSION 3.10)
project(cpp_flowchart_converter)
set(CMAKE_CXX_STANDARD 17)
include_directories(include)

file(GLOB SRC_FILES
    "src/*.cpp"
)

add_executable(cpp_flowchart_converter ${SRC_FILES})
