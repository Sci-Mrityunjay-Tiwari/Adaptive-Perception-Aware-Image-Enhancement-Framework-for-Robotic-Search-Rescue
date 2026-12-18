"""Launch the APAEF experiment for the FOG_LOWLIGHT condition.

Usage (from the workspace root, after colcon build and sourcing):
    ros2 launch launch/apaef_fog_lowlight.launch.py

Starts Gazebo with worlds/sar_fog_lowlight.world, spawns the SAR drone, runs the
adaptive enhancement node and opens the raw and enhanced image viewers.
Add viewers:=false to skip the viewer windows.

Copyright (c) 2026 Mrityunjay Tiwari. All Rights Reserved. See LICENSE.
"""

import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

HERE = os.path.dirname(os.path.abspath(__file__))


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('viewers', default_value='true'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(HERE, 'apaef_experiment.launch.py')),
            launch_arguments={
                'condition': 'fog_lowlight',
                'viewers': LaunchConfiguration('viewers'),
            }.items()),
    ])
