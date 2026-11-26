cmake_minimum_required(VERSION 3.10)
project(navmsg_utils LANGUAGES CXX)

set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)



if(CMAKE_CURRENT_SOURCE_DIR STREQUAL CMAKE_SOURCE_DIR)
    set(NAVMSG_BUILD_TOOLS_DEFAULT ON)
else()
    set(NAVMSG_BUILD_TOOLS_DEFAULT OFF)
endif()
option(NAVMSG_BUILD_TOOLS
    "Build navmsg Python bindings, standalone shared library, and tests"
    ${NAVMSG_BUILD_TOOLS_DEFAULT})

find_package(Protobuf REQUIRED)

protobuf_generate_cpp(RINEX_CONSTELLATION_SOURCES RINEX_CONSTELLATION_HEADERS
    proto/rinex_constellation.proto)
add_library(rinex_constellation STATIC ${RINEX_CONSTELLATION_SOURCES})
add_library(navmsg::rinex_constellation ALIAS rinex_constellation)
target_include_directories(rinex_constellation PUBLIC
    ${CMAKE_CURRENT_BINARY_DIR})
target_compile_features(rinex_constellation PUBLIC cxx_std_17)
target_link_libraries(rinex_constellation PUBLIC protobuf::libprotobuf)

set(Protobuf_IMPORT_DIRS "${CMAKE_CURRENT_SOURCE_DIR}/proto")
protobuf_generate_cpp(RINEX_RECORD_SOURCES RINEX_RECORD_HEADERS
    proto/rinex_record.proto)

# Compile librinex_record
add_library(rinex_record STATIC    ${RINEX_RECORD_SOURCES})
add_library(navmsg::rinex_record   ALIAS rinex_record)
target_include_directories(rinex_record PUBLIC
    ${CMAKE_CURRENT_BINARY_DIR})
target_compile_features(rinex_record PUBLIC cxx_std_17)
target_link_libraries(rinex_record PUBLIC
    protobuf::libprotobuf
    navmsg::rinex_constellation)

# Compile librinex_manager
add_library(rinex_manager STATIC
    src/rinex_manager/rinex_manager.cpp
    src/rinex_manager/rinex_reader.cpp)
add_library(navmsg::rinex_manager ALIAS rinex_manager)
target_include_directories(rinex_manager PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}/src)
target_link_libraries(rinex_manager PUBLIC rinex_record)

if(NAVMSG_BUILD_TOOLS)
    add_library(rinex_manager_shared SHARED
        src/rinex_manager/rinex_manager.cpp
        src/rinex_manager/rinex_reader.cpp)
    set_target_properties(rinex_manager_shared PROPERTIES
        OUTPUT_NAME rinex_manager
        LIBRARY_OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}")
    target_include_directories(rinex_manager_shared PUBLIC
        ${CMAKE_CURRENT_SOURCE_DIR}/src)
    target_link_libraries(rinex_manager_shared PRIVATE rinex_record)

    find_package(Python3 REQUIRED COMPONENTS Interpreter Development.Module)
    execute_process(
        COMMAND ${Python3_EXECUTABLE} -m pybind11 --cmakedir
        OUTPUT_VARIABLE PYBIND11_CMAKE_DIR
        OUTPUT_STRIP_TRAILING_WHITESPACE
        RESULT_VARIABLE PYBIND11_CMAKE_DIR_RESULT)
    if(NOT PYBIND11_CMAKE_DIR_RESULT EQUAL 0)
        message(FATAL_ERROR "Could not locate pybind11's CMake package")
    endif()
    list(APPEND CMAKE_PREFIX_PATH "${PYBIND11_CMAKE_DIR}")
    find_package(pybind11 CONFIG REQUIRED)

    pybind11_add_module(nav_utils MODULE
        src/nav_utils.cpp
        src/word_serializer.cpp
        src/word_definition.cpp
        src/encoder.cpp
        src/crc.cpp
        src/conversions.cpp)
    target_include_directories(nav_utils PRIVATE
        ${CMAKE_CURRENT_SOURCE_DIR}/src)
    target_link_libraries(nav_utils PRIVATE navmsg::rinex_manager)

    add_custom_command(
        OUTPUT
            "${CMAKE_CURRENT_BINARY_DIR}/rinex_record_pb2.py"
            "${CMAKE_CURRENT_BINARY_DIR}/rinex_record_pb2.pyi"
            "${CMAKE_CURRENT_BINARY_DIR}/rinex_constellation_pb2.py"
            "${CMAKE_CURRENT_BINARY_DIR}/rinex_constellation_pb2.pyi"
        COMMAND ${Protobuf_PROTOC_EXECUTABLE}
            "--proto_path=${CMAKE_CURRENT_SOURCE_DIR}/proto"
            "--python_out=${CMAKE_CURRENT_BINARY_DIR}"
            "--pyi_out=${CMAKE_CURRENT_BINARY_DIR}"
            "${CMAKE_CURRENT_SOURCE_DIR}/proto/rinex_constellation.proto"
            "${CMAKE_CURRENT_SOURCE_DIR}/proto/rinex_record.proto"
        DEPENDS
            "${CMAKE_CURRENT_SOURCE_DIR}/proto/rinex_constellation.proto"
            "${CMAKE_CURRENT_SOURCE_DIR}/proto/rinex_record.proto"
        VERBATIM)
    add_custom_target(rinex_record_python ALL
        DEPENDS
            "${CMAKE_CURRENT_BINARY_DIR}/rinex_record_pb2.py"
            "${CMAKE_CURRENT_BINARY_DIR}/rinex_record_pb2.pyi"
            "${CMAKE_CURRENT_BINARY_DIR}/rinex_constellation_pb2.py"
            "${CMAKE_CURRENT_BINARY_DIR}/rinex_constellation_pb2.pyi")

    add_custom_command(
        OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/nav_utils.pyi"
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "${CMAKE_CURRENT_SOURCE_DIR}/py_i/nav_utils.pyi"
            "${CMAKE_CURRENT_BINARY_DIR}/nav_utils.pyi"
        DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/py_i/nav_utils.pyi"
        VERBATIM)
    add_custom_target(nav_utils_stub ALL
        DEPENDS "${CMAKE_CURRENT_BINARY_DIR}/nav_utils.pyi")


### TESTS
    find_package(GTest REQUIRED)
    include(CTest)
    include(GoogleTest)

    add_executable(test_rinex_reader tst/test_rinex_reader.cpp)
    target_include_directories(test_rinex_reader PRIVATE
        ${CMAKE_CURRENT_SOURCE_DIR}/src)
    target_link_libraries(test_rinex_reader PRIVATE
        rinex_manager GTest::gtest_main)

    add_executable(test_rinex_manager tst/test_rinex_manager.cpp)
    target_include_directories(test_rinex_manager PRIVATE
        ${CMAKE_CURRENT_SOURCE_DIR}/src)
    target_link_libraries(test_rinex_manager PRIVATE
        rinex_manager GTest::gtest_main)

    gtest_discover_tests(test_rinex_reader)
    gtest_discover_tests(test_rinex_manager)

    add_custom_target(wheel
        COMMAND ${Python3_EXECUTABLE} -m pip wheel
            "${CMAKE_CURRENT_SOURCE_DIR}"
            --no-deps
            --wheel-dir "${CMAKE_CURRENT_SOURCE_DIR}/dist"
        DEPENDS nav_utils rinex_record_python nav_utils_stub
        VERBATIM)
endif()
