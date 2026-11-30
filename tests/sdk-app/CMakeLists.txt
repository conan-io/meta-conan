cmake_minimum_required(VERSION 3.15)
project(sdk_app CXX)

find_package(fmt REQUIRED CONFIG)
find_package(flatbuffers REQUIRED CONFIG)
# Provided by the Yocto SDK target sysroot, not by Conan
find_package(ZLIB REQUIRED)

add_custom_command(
    OUTPUT ${CMAKE_CURRENT_BINARY_DIR}/monster_generated.h
    COMMAND flatbuffers::flatc --cpp -o ${CMAKE_CURRENT_BINARY_DIR} ${CMAKE_CURRENT_SOURCE_DIR}/monster.fbs
    DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/monster.fbs
)

add_executable(sdk_app main.cpp ${CMAKE_CURRENT_BINARY_DIR}/monster_generated.h)
target_compile_features(sdk_app PRIVATE cxx_std_17)
target_include_directories(sdk_app PRIVATE ${CMAKE_CURRENT_BINARY_DIR})
target_link_libraries(sdk_app PRIVATE fmt::fmt flatbuffers::flatbuffers ZLIB::ZLIB)
