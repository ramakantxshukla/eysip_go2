import os
from launch import LaunchDescription
from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution


def generate_launch_description():

    use_sim_time = LaunchConfiguration("use_sim_time")
    slam_config = LaunchConfiguration("slam_config")

    ros_distro = os.environ["ROS_DISTRO"]
    lifecycle_nodes = ["map_saver_server"]
    if ros_distro != "humble":
        lifecycle_nodes.append("slam_toolbox")

    use_sim_time_arg = DeclareLaunchArgument(
        "use_sim_time",
        default_value="true"
    )

    declare_publish_odom = DeclareLaunchArgument(
        "publish_odom",
        default_value="true",
        description="Launch dynamic_pose_to_odom node in gazebo.launch.py",
    )

    declare_use_nav2 = DeclareLaunchArgument(
        "use_nav2",
        default_value="false",
        description="Launch localization_and_nav2.launch.py (use_amcl is always false here)",
    )

    slam_config_arg = DeclareLaunchArgument(
        "slam_config",
        default_value=os.path.join(
            get_package_share_directory("go2_desc"),
            "automation",
            "slam_toolbox.yaml"
        ),
        description="Full path to slam yaml file to load"
    )

    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory("go2_desc"),
                "launch",
                "gazebo.launch.py",
            )
        ),
        launch_arguments={
            "publish_odom": LaunchConfiguration("publish_odom"),
            "use_sim_time": use_sim_time,
        }.items(),
    )

    localization_nav2_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory("go2_desc"),
                "launch",
                "localization_and_nav2.launch.py",
            )
        ),
        launch_arguments={
            "use_amcl": "false",   # always false in slam mode
            "use_sim_time": use_sim_time,
        }.items(),
        condition=IfCondition(LaunchConfiguration("use_nav2")),
    )

    nav2_map_saver = Node(
        package="nav2_map_server",
        executable="map_saver_server",
        name="map_saver_server",
        output="screen",
        parameters=[
            {"save_map_timeout": 5.0},
            {"use_sim_time": use_sim_time},
            {"free_thresh_default", "0.196"},
            {"occupied_thresh_default", "0.65"},
        ],
    )

    slam_toolbox = Node(
        package="slam_toolbox",
        executable="sync_slam_toolbox_node",
        name="slam_toolbox",
        output="screen",
        parameters=[
            slam_config,
            {"use_sim_time": use_sim_time},
        ],
    )

    nav2_lifecycle_manager = Node(
        package="nav2_lifecycle_manager",
        executable="lifecycle_manager",
        name="lifecycle_manager_slam",
        output="screen",
        parameters=[
            {"node_names": lifecycle_nodes},
            {"use_sim_time": use_sim_time},
            {"autostart": True}
        ],
    )

    return LaunchDescription([
        use_sim_time_arg,
        declare_publish_odom,
        declare_use_nav2,
        slam_config_arg,
        gazebo_launch,
        localization_nav2_launch,
        nav2_map_saver,
        slam_toolbox,
        nav2_lifecycle_manager,
    ])
