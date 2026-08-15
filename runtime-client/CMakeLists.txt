cmake_minimum_required(VERSION 3.25)

project(runtime_config_client LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

include(FetchContent)

FetchContent_Declare(
    cpp_httplib
    GIT_REPOSITORY https://github.com/yhirose/cpp-httplib.git
    GIT_TAG v0.53.1
    GIT_SHALLOW TRUE
)

FetchContent_Declare(
    nlohmann_json
    GIT_REPOSITORY https://github.com/nlohmann/json.git
    GIT_TAG v3.12.0
    GIT_SHALLOW TRUE
)

FetchContent_MakeAvailable(
    cpp_httplib
    nlohmann_json
)

add_executable(
    runtime_config_client
    src/main.cpp
    src/config_client.cpp
)

target_include_directories(
    runtime_config_client
    PRIVATE include
)

target_link_libraries(
    runtime_config_client
    PRIVATE
        httplib::httplib
        nlohmann_json::nlohmann_json
)

if(MSVC)
    target_compile_options(
        runtime_config_client PRIVATE /W4 /permissive-
    )
else()
    target_compile_options(
        runtime_config_client PRIVATE -Wall -Wextra -Wpedantic
    )
endif()
