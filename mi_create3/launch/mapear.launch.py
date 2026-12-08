#!/usr/bin/env python3
"""Mapeo RGB-D con RTAB-Map y odometría de ruedas e IMU."""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    package_dir = get_package_share_directory('mi_create3')
    ekf_config = os.path.join(package_dir, 'config', 'ekf.yaml')
    rtabmap_config = os.path.join(package_dir, 'config', 'rtabmap.yaml')

    imu_covariance = Node(
        package='mi_create3',
        executable='imu_covariance',
        name='imu_covariance',
        parameters=[ekf_config],
        output='screen',
    )

    ekf = Node(
        package='robot_localization',
        executable='ekf_node',
        name='ekf_filter_node',
        parameters=[ekf_config],
        output='screen',
    )

    depth_cloud = Node(
        package='rtabmap_util',
        executable='point_cloud_xyz',
        name='depth_cloud',
        parameters=[{
            'use_sim_time': True,
            'approx_sync': True,
            'qos': 2,
            'qos_camera_info': 2,
            'decimation': 2,
            'min_depth': 0.28,
            'max_depth': 5.0,
            'filter_nans': True,
        }],
        remappings=[
            ('depth/image', '/camera/depth/image_raw'),
            ('depth/camera_info', '/camera/depth/camera_info'),
            ('cloud', '/camera/depth/points_nav'),
        ],
        output='screen',
    )

    obstacles_detection = Node(
        package='rtabmap_util',
        executable='obstacles_detection',
        name='obstacles_detection',
        parameters=[rtabmap_config],
        remappings=[
            ('cloud', '/camera/depth/points_nav'),
            ('ground', '/camera/depth/ground'),
            ('obstacles', '/camera/depth/obstacles'),
        ],
        output='screen',
    )

    def rtabmap_node(delete_db, condition):
        return Node(
            package='rtabmap_slam',
            executable='rtabmap',
            name='rtabmap',
            parameters=[
                rtabmap_config,
                {'database_path': ParameterValue(
                    LaunchConfiguration('database_path'), value_type=str)},
            ],
            arguments=['-d'] if delete_db else [],
            remappings=[
                ('rgb/image', '/camera/image_raw'),
                ('depth/image', '/camera/depth/image_raw'),
                ('rgb/camera_info', '/camera/camera_info'),
            ],
            output='screen',
            condition=condition,
        )

    return LaunchDescription([
        DeclareLaunchArgument(
            'database_path',
            default_value=os.path.expanduser('~/.ros/mi_create3_rtabmap.db'),
            description='Base de datos de RTAB-Map',
        ),
        DeclareLaunchArgument(
            'delete_db_on_start',
            default_value='true',
            description='Borra la base de datos al iniciar (mapa nuevo)',
        ),
        imu_covariance,
        ekf,
        depth_cloud,
        obstacles_detection,
        rtabmap_node(True, IfCondition(LaunchConfiguration('delete_db_on_start'))),
        rtabmap_node(False, UnlessCondition(LaunchConfiguration('delete_db_on_start'))),
    ])
