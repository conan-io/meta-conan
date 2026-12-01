cmake_minimum_required(VERSION 3.15)
project(conan_example CXX)

include(GNUInstallDirs)

find_package(fmt REQUIRED CONFIG)
find_package(flatbuffers REQUIRED CONFIG)
# Provided by the Yocto recipe sysroot, not by Conan
find_package(ZLIB REQUIRED)

add_custom_command(
    OUTPUT ${CMAKE_CURRENT_BINARY_DIR}/monster_generated.h
    COMMAND flatbuffers::flatc --cpp -o ${CMAKE_CURRENT_BINARY_DIR} ${CMAKE_CURRENT_SOURCE_DIR}/monster.fbs
    DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/monster.fbs
)

add_executable(conan-example main.cpp ${CMAKE_CURRENT_BINARY_DIR}/monster_generated.h)
target_compile_features(conan-example PRIVATE cxx_std_17)
target_include_directories(conan-example PRIVATE ${CMAKE_CURRENT_BINARY_DIR})
target_link_libraries(conan-example PRIVATE fmt::fmt flatbuffers::flatbuffers ZLIB::ZLIB)

install(TARGETS conan-example)
