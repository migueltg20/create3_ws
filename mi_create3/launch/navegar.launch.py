#!/usr/bin/env python3
# navegar.launch.py - Nav2 sin AMCL ni map_server (RTAB-Map ya publica
# /map y map->odom).
#
# Uso (con simulacion y mapear.launch.py en marcha):
#   ros2 launch mi_create3 navegar.launch.py
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.logging import get_logger
from launch_ros.actions import Node


def generate_launch_description():
    nav2_dir = get_package_share_directory('nav2_bringup')
    params = os.path.join(
        get_package_share_directory('mi_create3'), 'config', 'nav2_params.yaml')

    navigation = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2_dir, 'launch', 'navigation_launch.py')),
        launch_arguments={
            'use_sim_time': 'true',
            'params_file': params,
            'autostart': 'true',
        }.items())

    wait_for_mapping = Node(
        package='mi_create3',
        executable='wait_for_mapping',
        name='wait_for_mapping',
        parameters=[{'use_sim_time': True}],
        output='screen',
    )

    def start_navigation(event, context):
        if context.is_shutdown:
            return []
        if event.returncode == 0:
            return [navigation]
        get_logger('mi_create3').error(
            'No se pudo comprobar el mapa RGB-D; Nav2 no se iniciará.')
        return []

    return LaunchDescription([
        RegisterEventHandler(OnProcessExit(
            target_action=wait_for_mapping, on_exit=start_navigation)),
        wait_for_mapping,
    ])
