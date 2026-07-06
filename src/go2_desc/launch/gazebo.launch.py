import os
from os import pathsep
from pathlib import Path

import launch_ros
from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    ExecuteProcess,
    IncludeLaunchDescription,
    SetEnvironmentVariable,
    TimerAction,
    RegisterEventHandler,
)
from launch.event_handlers import OnProcessExit
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution, PythonExpression


def generate_launch_description():
    """Launch the go2_desc robot in Ignition Fortress with the full CHAMP locomotion stack.

    Sending /cmd_vel will make the robot walk.
    """

    # ── Package share directories ─────────────────────────────────────────────
    pkg_share = launch_ros.substitutions.FindPackageShare(
        package="go2_desc"
    ).find("go2_desc")

    # ── Config paths ──────────────────────────────────────────────────────────
    joints_config    = os.path.join(pkg_share, "config/joints/joints.yaml")
    links_config     = os.path.join(pkg_share, "config/links/links.yaml")
    gait_config      = os.path.join(pkg_share, "config/gait/gait.yaml")
    bridge_config    = os.path.join(pkg_share, "config/ros_gz_bridge.yaml")
    default_model    = os.path.join(pkg_share, "urdf/go2_description.urdf.xacro")

    # ── Launch arguments ──────────────────────────────────────────────────────
    declare_use_sim_time = DeclareLaunchArgument(
        "use_sim_time", default_value="true",
        description="Use simulation (Gazebo) clock if true",
    )
    declare_rviz = DeclareLaunchArgument(
        "rviz", default_value="false", description="Launch rviz"
    )
    declare_robot_name = DeclareLaunchArgument(
        "robot_name", default_value="go2", description="Robot name in Gazebo"
    )
    declare_lite = DeclareLaunchArgument(
        "lite", default_value="false", description="CHAMP lite mode"
    )
    world_name_arg = DeclareLaunchArgument(
        "world_name", default_value="small_house",
        description="World file name (without extension) inside worlds/ folder",
    )
    
    declare_world_init_x = DeclareLaunchArgument("world_init_x", default_value="0.0")
    declare_world_init_y = DeclareLaunchArgument("world_init_y", default_value="0.0")
    declare_world_init_z = DeclareLaunchArgument("world_init_z", default_value="0.50")
    declare_world_init_heading = DeclareLaunchArgument(
        "world_init_heading", default_value="0.0"
    )
    declare_publish_odom = DeclareLaunchArgument(
        "publish_odom", default_value="true",
        description="Launch dynamic_pose_to_odom node to publish /odom and odom->base_link TF",
    )
    declare_pointcloud_time = DeclareLaunchArgument(
        "add_pointcloud_time", default_value="false",
        description="Launch pointcloud_time_adder node to add time field for LIO-SAM",
    )

    # ── World path (built from world_name arg) ────────────────────────────────
    world_path = PathJoinSubstitution([
        pkg_share,
        "worlds",
        PythonExpression(["'", LaunchConfiguration("world_name"), "' + '.world'"])
    ])

    # ── GZ_SIM_RESOURCE_PATH so Gazebo finds meshes/models ───────────────────
    model_path = str(Path(pkg_share).parent.resolve())
    model_path += pathsep + os.path.join(pkg_share, "models")

    gazebo_resource_path = SetEnvironmentVariable(
        "GZ_SIM_RESOURCE_PATH",
        model_path,
    )

    # ── Environment variables ─────────────────────────────────────────────────
    gz_plugin_path = SetEnvironmentVariable(
        name="GZ_SIM_SYSTEM_PLUGIN_PATH",
        value="/opt/ros/humble/lib",
    )

    # ── Robot description (processed from xacro) ──────────────────────────────
    robot_description = {
        "robot_description": Command(["xacro ", default_model])
    }

    # ── robot_state_publisher ─────────────────────────────────────────────────
    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        output="screen",
        parameters=[robot_description, {"use_sim_time": LaunchConfiguration("use_sim_time")}],
    )

    # ── Start Gazebo via gz_sim.launch.py ─────────────────────────────────────
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            os.path.join(get_package_share_directory("ros_gz_sim"), "launch"),
            "/gz_sim.launch.py"
        ]),
        launch_arguments={
            "gz_args": PythonExpression(["'", world_path, " -v 4 -r'"])
        }.items(),
    )

    # ── Spawn robot into Gazebo ───────────────────────────────────────────────
    spawn_robot = Node(
        package="ros_gz_sim",
        executable="create",
        output="screen",
        arguments=[
            "-topic", "/robot_description",
            "-name",  LaunchConfiguration("robot_name"),
            "-allow_renaming", "true",
            "-x",    LaunchConfiguration("world_init_x"),
            "-y",    LaunchConfiguration("world_init_y"),
            "-z",    LaunchConfiguration("world_init_z"),
            "-Y",    LaunchConfiguration("world_init_heading"),
        ],
    )

    # ── Ignition ↔ ROS 2 bridges ─────────────────────────────────────────────
    gz_bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        arguments=[
            "--ros-args",
            "-p",
            f"config_file:={bridge_config}",
        ],
        parameters=[
            {"use_sim_time": LaunchConfiguration("use_sim_time")},
        ],
        output="screen",
    )

    # ── Add 'time' field to lidar point cloud (required by LIO-SAM deskewing) ──
    pointcloud_time_adder = Node(
        package='go2_desc',
        executable='add_pointcloud_time.py',
        name='pointcloud_time_adder',
        output='screen',
        condition=IfCondition(LaunchConfiguration('add_pointcloud_time')),
        parameters=[{
            'use_sim_time': LaunchConfiguration('use_sim_time'),
            'scan_period': 0.1,
            'input_topic': '/lidar/points',
            'output_topic': '/lidar/points_timed',
        }],
    )
####   FOR USING LIO SAM ,  DONT USE THIS
    dynamic_pose_to_odom = Node(
        package="go2_desc",
        executable="dynamic_pose_to_odom.py",
        output="screen",
        condition=IfCondition(LaunchConfiguration("publish_odom")),
        parameters=[
            {
                "use_sim_time": LaunchConfiguration("use_sim_time"),
                "pose_name": LaunchConfiguration("robot_name"),
                "base_frame": "base_link",
                "odom_frame": "odom",
                "input_topic": "/world/default/dynamic_pose/info",
                "output_topic": "/odom",
            }
        ],
    )

#####################


    # ── Activate ros2_control controllers (delayed to wait for controller_manager) ─
    load_joint_state_broadcaster = RegisterEventHandler(
        OnProcessExit(
            target_action=spawn_robot,
            on_exit=[
                TimerAction(
                    period=2.0,
                    actions=[
                        ExecuteProcess(
                            cmd=[
                                "ros2",
                                "control",
                                "load_controller",
                                "--set-state",
                                "active",
                                "joint_states_controller",
                            ],
                            output="screen",
                        )
                    ],
                )
            ],
        )
    )
    load_joint_effort_controller = RegisterEventHandler(
        OnProcessExit(
            target_action=spawn_robot,
            on_exit=[
                TimerAction(
                    period=1.0,                                         ########  CHANGE THIS PARAMETER IF CONTROLLERS FAIL TO LOAD ON TIME  ########
                    actions=[
                        ExecuteProcess(
                            cmd=[
                                "ros2",
                                "control",
                                "load_controller",
                                "--set-state",
                                "active",
                                "joint_group_effort_controller",
                            ],
                            output="screen",
                        )
                    ],
                )
            ],
        )
    )


    point_cloud_to_laserscan = Node(
        package='pointcloud_to_laserscan',
        executable='pointcloud_to_laserscan_node',
        name='pointcloud_to_laserscan',
        parameters=[{
            'use_sim_time': LaunchConfiguration('use_sim_time'),
            'target_frame': 'laser_link',
            'transform_tolerance': 0.1,
            'min_height': -0.15,
            'max_height': 0.5,
            'angle_min': -3.14,
            'angle_max': 3.14,
            'angle_increment': 0.0174,
            'scan_time': 0.1,
            'range_min': 0.10,
            'range_max': 15.0,
            'use_inf': True,
            'qos_overrides': {
                '/scan': {
                    'publisher': {
                        'reliability': 'reliable',
                        'durability': 'volatile',
                        'history': 'keep_last',
                        'depth': 10,
                    }
                }
            },
        }],
        remappings=[
            ('cloud_in', '/lidar/points'),
            ('scan', '/scan')
        ]
    )

    # ── CHAMP bringup (locomotion controller, state estimator, EKF odometry) ──
    bringup_ld = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory("go2_desc"),
                "launch",
                "go2_bringup.launch.py",
            )
        ),
        launch_arguments={
            "description_path":       default_model,
            "joints_map_path":        joints_config,
            "links_map_path":         links_config,
            "gait_config_path":       gait_config,
            "use_sim_time":           LaunchConfiguration("use_sim_time"),
            "robot_name":             LaunchConfiguration("robot_name"),
            "gazebo":                 "true",
            "lite":                   LaunchConfiguration("lite"),
            "rviz":                   LaunchConfiguration("rviz"),
            "joint_controller_topic": "joint_group_effort_controller/joint_trajectory",
            "hardware_connected":     "false",
            "publish_foot_contacts":  "false",
            "close_loop_odom":        "true",
        }.items(),
    )

    # ── Assemble launch description ───────────────────────────────────────────
    return LaunchDescription(
        [
            gz_plugin_path,
            gazebo_resource_path,
            declare_use_sim_time,
            declare_rviz,
            declare_robot_name,
            declare_lite,
            world_name_arg,
            declare_world_init_x,
            declare_world_init_y,
            declare_world_init_z,
            declare_world_init_heading,
            declare_publish_odom,
            declare_pointcloud_time,
            # Start simulation
            gazebo,
            # Publish robot description + spawn
            robot_state_publisher,
            spawn_robot,
            # Bridges
            gz_bridge,
            pointcloud_time_adder,   #THIS NODE IS USED WHEN WE RUN LIO SAM 
            dynamic_pose_to_odom,    #THIS NODE CONVERTS THE POSE VECTOR GIVEN BY BRIDGE TO TOPIC AND TF  "/odom"
            # Controllers (delayed)
            load_joint_state_broadcaster,
            load_joint_effort_controller,
            # CHAMP locomotion stack
            bringup_ld,
            point_cloud_to_laserscan
        ]
    )
