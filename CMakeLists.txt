cmake_minimum_required(VERSION 3.24)
project(algo-evolve LANGUAGES CXX)
option(ALGO_EVOLVE_CUDA "Build the CUDA backend" OFF)
if(ALGO_EVOLVE_CUDA)
  if(NOT DEFINED CMAKE_CUDA_ARCHITECTURES)
    set(CMAKE_CUDA_ARCHITECTURES 89)
  endif()
  enable_language(CUDA)
  find_package(CUDAToolkit 13.2 REQUIRED)
endif()

find_package(OpenSSL REQUIRED COMPONENTS Crypto)
find_package(nlohmann_json 3.11 QUIET)
if(NOT nlohmann_json_FOUND)
  include(FetchContent)
  FetchContent_Declare(nlohmann_json
    URL https://codeload.github.com/nlohmann/json/tar.gz/refs/tags/v3.11.3
    URL_HASH SHA256=0d8ef5af7f9794e3263480193c491549b2ba6cc74bb018906202ada498a79406
    DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
  FetchContent_MakeAvailable(nlohmann_json)
endif()

add_executable(algo-evolve
  src/progress.cpp src/inspect.cpp src/frontier.cpp src/checkpoint.cpp src/laboratory.cpp src/lab_output.cpp src/generation_vectors.cpp
  src/main.cpp src/data.cpp src/genome.cpp src/engine.cpp src/manifest.cpp src/conform.cpp src/admission.cpp
  src/control.cpp src/dictionary.cpp)
if(ALGO_EVOLVE_CUDA)
  target_sources(algo-evolve PRIVATE src/cuda/kernels.cu src/cuda/batch.cpp src/cuda/checked.cpp
    src/cuda/workload.cpp src/cuda/benchmark.cpp)
  set_target_properties(algo-evolve PROPERTIES CUDA_STANDARD 17 CUDA_STANDARD_REQUIRED ON
    CUDA_RUNTIME_LIBRARY Static)
  target_compile_definitions(algo-evolve PRIVATE AE_CUDA=1 AE_NVCC_VERSION="${CMAKE_CUDA_COMPILER_VERSION}")
  target_link_libraries(algo-evolve PRIVATE CUDA::cudart_static)
endif()
target_compile_features(algo-evolve PRIVATE cxx_std_20)
set_target_properties(algo-evolve PROPERTIES CXX_EXTENSIONS OFF)
target_link_libraries(algo-evolve PRIVATE OpenSSL::Crypto nlohmann_json::nlohmann_json)
execute_process(COMMAND git rev-parse HEAD WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
  OUTPUT_VARIABLE revision OUTPUT_STRIP_TRAILING_WHITESPACE ERROR_QUIET)
if(revision)
  execute_process(COMMAND git symbolic-ref -q HEAD WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
    OUTPUT_VARIABLE branch_ref OUTPUT_STRIP_TRAILING_WHITESPACE)
  foreach(ref IN ITEMS HEAD packed-refs ${branch_ref})
    execute_process(COMMAND git rev-parse --git-path "${ref}" WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
      OUTPUT_VARIABLE git_path OUTPUT_STRIP_TRAILING_WHITESPACE)
    cmake_path(ABSOLUTE_PATH git_path BASE_DIRECTORY "${CMAKE_SOURCE_DIR}")
    if(EXISTS "${git_path}")
      set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${git_path}")
    endif()
  endforeach()
else()
  set(revision "unknown")
endif()
set_property(SOURCE src/manifest.cpp APPEND PROPERTY COMPILE_DEFINITIONS
  AE_BUILD_REVISION="${revision}" AE_BUILD_PLATFORM="${CMAKE_SYSTEM_NAME}-${CMAKE_SYSTEM_PROCESSOR}")

include(CTest)
if(BUILD_TESTING)
  if(ALGO_EVOLVE_CUDA)
    add_test(NAME cuda_parity COMMAND algo-evolve conform --backend cuda
      --vectors "${CMAKE_CURRENT_SOURCE_DIR}/docs/fixtures/platform-v1.json")
  endif()
  add_test(NAME reference COMMAND algo-evolve conform --backend reference
    --vectors "${CMAKE_CURRENT_SOURCE_DIR}/docs/fixtures/platform-v1.json")
  find_package(Python3 QUIET COMPONENTS Interpreter)
  if(Python3_Interpreter_FOUND)
    add_test(NAME reread_reference COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_reread.py"
      "$<TARGET_FILE:algo-evolve>")
    add_test(NAME zero_loss_reference COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_zero_loss.py"
      "$<TARGET_FILE:algo-evolve>")
    add_test(NAME spacing_review_reference COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_spacing_review.py"
      "$<TARGET_FILE:algo-evolve>")
    add_test(NAME spacing_paths_reference COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_spacing_paths.py"
      "$<TARGET_FILE:algo-evolve>")
    add_test(NAME spacing_ancestry_reference COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_spacing_ancestry.py"
      "$<TARGET_FILE:algo-evolve>")
    add_test(NAME spacing_binding_reference COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_spacing_binding.py"
      "$<TARGET_FILE:algo-evolve>")
    add_test(NAME opaque_gate_reference COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_opaque_gate.py"
      "$<TARGET_FILE:algo-evolve>")
    add_test(NAME association_review_reference COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_association_review.py"
      "$<TARGET_FILE:algo-evolve>")
    add_test(NAME selection_review_reference COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_selection_review.py"
      "$<TARGET_FILE:algo-evolve>")
    add_test(NAME accounting_watchdog COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_accounting.py")
    add_test(NAME run_experiment COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_run_experiment.py")
    add_test(NAME confirmation_benchmark_reference COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_confirmation_benchmark.py"
      "$<TARGET_FILE:algo-evolve>")
    add_test(NAME archive_access COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_checkpoint13.py"
      "$<TARGET_FILE:algo-evolve>")
    add_test(NAME unattended COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_checkpoint5.py")
    if(ALGO_EVOLVE_CUDA)
      add_test(NAME benchmark_cuda COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_benchmark.py"
        "$<TARGET_FILE:algo-evolve>")
      add_test(NAME cuda_cli COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_cuda_cli.py"
        "$<TARGET_FILE:algo-evolve>" "${CMAKE_CURRENT_SOURCE_DIR}/docs/fixtures")
    endif()
    add_test(NAME reference_generation COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_generation.py"
      "$<TARGET_FILE:algo-evolve>" "${CMAKE_CURRENT_SOURCE_DIR}/docs/fixtures" reference)
    if(ALGO_EVOLVE_CUDA)
      add_test(NAME cuda_generation COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_generation.py"
        "$<TARGET_FILE:algo-evolve>" "${CMAKE_CURRENT_SOURCE_DIR}/docs/fixtures" cuda)
    endif()
    set(recovery_backends reference)
    if(ALGO_EVOLVE_CUDA)
      list(APPEND recovery_backends cuda)
    endif()
    foreach(backend IN LISTS recovery_backends)
      add_test(NAME discovery_${backend} COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_discovery.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      set_tests_properties(discovery_${backend} PROPERTIES TIMEOUT 180)
      add_test(NAME zero_write_${backend} COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_zero_write.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      set_tests_properties(zero_write_${backend} PROPERTIES TIMEOUT 180)
      add_test(NAME zero_spacing_${backend} COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_zero_spacing.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      set_tests_properties(zero_spacing_${backend} PROPERTIES TIMEOUT 180)
      add_test(NAME association_${backend} COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_association.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      set_tests_properties(association_${backend} PROPERTIES TIMEOUT 180)
      add_test(NAME selection_${backend} COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_selection.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      set_tests_properties(selection_${backend} PROPERTIES TIMEOUT 180)
      add_test(NAME screen_benchmark_${backend} COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_screen_benchmark.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      add_test(NAME search_window_${backend} COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_search_window.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      set_tests_properties(search_window_${backend} PROPERTIES TIMEOUT 120)
      add_test(NAME repair_history_${backend} COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_repair_history.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      set_tests_properties(repair_history_${backend} PROPERTIES TIMEOUT 120)
      add_test(NAME service_ties_${backend} COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_service_ties.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      set_tests_properties(service_ties_${backend} PROPERTIES TIMEOUT 90)
      add_test(NAME final_banks_${backend} COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_final_banks.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      set_tests_properties(final_banks_${backend} PROPERTIES TIMEOUT 120)
      add_test(NAME campaign_pipeline_${backend} COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_campaign_pipeline.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      set_tests_properties(campaign_pipeline_${backend} PROPERTIES TIMEOUT 90)
      add_test(NAME paired_study_${backend} COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_paired_study.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      add_test(NAME tournament_${backend} COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_tournament.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      add_test(NAME memory_cost_${backend} COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_memory_cost.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      add_test(NAME opportunity_${backend} COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_opportunity.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      add_test(NAME priority_${backend} COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_priority.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      add_test(NAME pressure_${backend} COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_pressure.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      add_test(NAME pilot_${backend} COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_pilot.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      add_test(NAME dictionary_${backend} COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_dictionary.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      add_test(NAME control_${backend} COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_control.py"
        "$<TARGET_FILE:algo-evolve>" "${backend}")
      add_test(NAME recovery_${backend} COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_recovery.py"
        "$<TARGET_FILE:algo-evolve>" "${CMAKE_CURRENT_SOURCE_DIR}/docs/fixtures" "${backend}")
    endforeach()
    add_test(NAME cli_contracts COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_cli.py"
      "$<TARGET_FILE:algo-evolve>" "${CMAKE_CURRENT_SOURCE_DIR}/docs/fixtures")
  endif()
endif()
