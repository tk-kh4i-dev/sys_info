cmake_minimum_required(VERSION 3.28)
project(SysInfo LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(sys_info 
    run.cpp 
    src/classes.cpp 
    src/debug_logger.cpp 
    src/gpustats.cpp 
    src/netstats.cpp 
    src/os_info.cpp 
    src/sys_info.cpp
)

target_link_libraries(sys_info PRIVATE
    ws2_32
    iphlpapi
    dxgi
)