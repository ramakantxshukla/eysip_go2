import os
from launch import LaunchDescription
from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.substitutions import FindPackageShare
from launch.substitutions import PathJoinSubstitution
from launch.conditions import IfCondition, UnlessCondition

def generate_launch_description():

    use_sim_time = LaunchConfiguration("use_sim_time")
    amcl_config = LaunchConfiguration("amcl_config")
    nav2_config = LaunchConfiguration("nav2_config")
    use_amcl = LaunchConfiguration("use_amcl")

    use_sim_time_arg = DeclareLaunchArgument(
        "use_sim_time",
        default_value="true"
    )

    declare_use_amcl = DeclareLaunchArgument(
        "use_amcl",
        default_value="true",
        description="Launch AMCL localization node",
    )

    amcl_config_arg = DeclareLaunchArgument(
        "amcl_config",
        default_value=os.path.join(
            get_package_share_directory("go2_desc"),
            "config",
            "amcl.yaml"
        ),
        description="Full path to amcl yaml file to load"
    )

    nav2_config_arg = DeclareLaunchArgument(
        "nav2_config",
        default_value=os.path.join(
            get_package_share_directory("go2_desc"),
            "config",
            "nav2.yaml"
        ),
        description="Full path to nav2 yaml file to load"
    )
    rviz_config = os.path.join(
            get_package_share_directory('nav2_bringup'),
            'rviz',
            'nav2_default_view.rviz'
        )

    map_path = PathJoinSubstitution([
        get_package_share_directory("go2_desc"),
        "maps",
        "map.yaml"
    ])

    # launch gazebo only when amcl is enabled
    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory("go2_desc"),
                "launch",
                "gazebo.launch.py",
            )
        ),
        launch_arguments={
            "use_sim_time": use_sim_time,
        }.items(),
        condition=IfCondition(use_amcl),
    )

    nav2_map_server = Node(
        package="nav2_map_server",
        executable="map_server",
        name="map_server",
        output="screen",
        parameters=[
            {"yaml_filename": map_path},
            {"use_sim_time": use_sim_time}
        ],
    )

    nav2_amcl = Node(
        package="nav2_amcl",
        executable="amcl",
        name="amcl",
        output="screen",
        emulate_tty=True,
        condition=IfCondition(use_amcl),
        parameters=[
            amcl_config,
            {"use_sim_time": use_sim_time},
        ],
    )

    # lifecycle manager with amcl
    nav2_lifecycle_manager = Node(
        package="nav2_lifecycle_manager",
        executable="lifecycle_manager",
        name="lifecycle_manager_localization",
        output="screen",
        condition=IfCondition(use_amcl),
        parameters=[
            {"node_names": ["map_server", "amcl"]},
            {"use_sim_time": use_sim_time},
            {"autostart": True}
        ],
    )

    # lifecycle manager with only map_server when amcl is disabled
    nav2_lifecycle_manager_no_amcl = Node(
        package="nav2_lifecycle_manager",
        executable="lifecycle_manager",
        name="lifecycle_manager_localization",
        output="screen",
        condition=UnlessCondition(use_amcl),
        parameters=[
            {"node_names": ["map_server"]},
            {"use_sim_time": use_sim_time},
            {"autostart": True}
        ],
    )

    nav2 = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare("nav2_bringup"),
                "launch",
                "navigation_launch.py"
            ])
        ),
        launch_arguments={
            "use_sim_time": use_sim_time,
            "params_file": nav2_config,
        }.items(),
    )

    rviz2 = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', rviz_config],
        parameters=[{'use_sim_time': use_sim_time}]
    )
    return LaunchDescription([
        use_sim_time_arg,
        declare_use_amcl,
        amcl_config_arg,
        nav2_config_arg,
        gazebo_launch,
        nav2_map_server,
        nav2_amcl,
        nav2,
        nav2_lifecycle_manager,
        nav2_lifecycle_manager_no_amcl,
        rviz2
    ])