import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument, IncludeLaunchDescription, SetLaunchConfiguration, TimerAction)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    mi_create3_dir = get_package_share_directory('mi_create3')
    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('irobot_create_gazebo_bringup'),
                'launch',
                'create3_gazebo_aws_small.launch.py',
            )
        )
    )

    mapear_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('mi_create3'),
                'launch',
                'mapear.launch.py',
            )
        ),
        launch_arguments={
            'database_path': LaunchConfiguration('database_path'),
            'delete_db_on_start': LaunchConfiguration('delete_db_on_start'),
        }.items(),
    )

    # Da tiempo a Gazebo a cargar el mundo y el robot antes de mapear
    mapear_delayed = TimerAction(
        period=LaunchConfiguration('mapping_delay'),
        actions=[mapear_launch],
    )

    navegar_delayed = TimerAction(
        period=LaunchConfiguration('navigation_delay'),
        actions=[IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(mi_create3_dir, 'launch', 'navegar.launch.py')))],
    )

    rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz_mapa',
        output='screen',
        arguments=['-d', os.path.join(mi_create3_dir, 'rviz', 'map_camera.rviz')],
        parameters=[{'use_sim_time': True}],
        condition=IfCondition(LaunchConfiguration('mapping_rviz')),
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'x',
            default_value='0.0',
            description='Posición inicial del robot en el eje X',
        ),
        DeclareLaunchArgument(
            'mapping_delay',
            default_value='60.0',
            description='Segundos de espera tras lanzar Gazebo antes de iniciar el mapeo',
        ),
        DeclareLaunchArgument(
            'navigation_delay',
            default_value='70.0',
            description='Segundos de espera tras lanzar Gazebo antes de iniciar Nav2',
        ),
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
        DeclareLaunchArgument(
            'mapping_rviz',
            default_value='true',
            choices=['true', 'false'],
            description='Abrir RViz para visualizar el mapa',
        ),
        # Desactiva el RViz por defecto de Create 3 (los launch incluidos heredan este valor)
        SetLaunchConfiguration('use_rviz', 'false'),
        gazebo_launch,
        mapear_delayed,
        navegar_delayed,
        rviz,
    ])
