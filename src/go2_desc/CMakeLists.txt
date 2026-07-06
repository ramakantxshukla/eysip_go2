cmake_minimum_required(VERSION 3.8)
project(go2_desc)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)

install(DIRECTORY urdf dae meshes config launch worlds sensors automation models photos maps pcd_maps
  DESTINATION share/${PROJECT_NAME}
)

install(PROGRAMS
  scripts/dynamic_pose_to_odom.py
  scripts/add_pointcloud_time.py
  DESTINATION lib/${PROJECT_NAME}
)

if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  set(ament_cmake_copyright_FOUND TRUE)
  set(ament_cmake_cpplint_FOUND TRUE)
  ament_lint_auto_find_test_dependencies()
endif()

ament_package()
