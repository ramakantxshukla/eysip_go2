import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, ExecuteProcess
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch.conditions import IfCondition


def generate_launch_description():

    share_dir = get_package_share_directory('lio_sam')
    parameter_file = LaunchConfiguration('params_file')
    rviz_config_file = os.path.join(share_dir, 'config', 'rviz2.rviz')

    params_declare = DeclareLaunchArgument(
        'params_file',
        default_value=os.path.join(share_dir, 'config', 'params.yaml'),
        description='Path to the ROS2 parameters file to use.')


    declare_save_pcd = DeclareLaunchArgument(
        'save_pcd',
        default_value='false',
        description='Whether to run the helper that saves a PointCloud2 to a PCD file on shutdown',
    )

    declare_map_topic = DeclareLaunchArgument(
        'map_topic',
        default_value='/full_cloud',
        description='PointCloud2 topic to save as PCD (default: /full_cloud)',
    )

    declare_pcd_output = DeclareLaunchArgument(
        'pcd_output',
        default_value=os.path.join(os.getcwd(), 'lio_sam_map.pcd'),
        description='Output PCD filename for saved map',
    )


    return LaunchDescription([
        params_declare,
        declare_save_pcd,
        declare_map_topic,
        declare_pcd_output,


        Node(
            package='lio_sam',
            executable='lio_sam_imuPreintegration',
            name='lio_sam_imuPreintegration',
            parameters=[parameter_file, {'use_sim_time': True}],
            output='screen'
        ),
        Node(
            package='lio_sam',
            executable='lio_sam_imageProjection',
            name='lio_sam_imageProjection',
            parameters=[parameter_file, {'use_sim_time': True}],
            output='screen'
        ),
        Node(
            package='lio_sam',
            executable='lio_sam_featureExtraction',
            name='lio_sam_featureExtraction',
            parameters=[parameter_file, {'use_sim_time': True}],
            output='screen'
        ),
        Node(
            package='lio_sam',
            executable='lio_sam_mapOptimization',
            name='lio_sam_mapOptimization',
            parameters=[parameter_file, {'use_sim_time': True}],
            output='screen'
        ),
            
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            arguments=['-d', rviz_config_file],
            parameters=[{'use_sim_time': True}],
            output='screen'
        )
        ,
        # Optional helper process: saves a PointCloud2 topic to a PCD on shutdown
        ExecuteProcess(
            cmd=[
                'python3',
                os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'scripts', 'save_pcd_node.py')),
                '--topic', LaunchConfiguration('map_topic'),
                '--output', LaunchConfiguration('pcd_output'),
            ],
            condition=IfCondition(LaunchConfiguration('save_pcd')),
            output='screen',
        )
    ])