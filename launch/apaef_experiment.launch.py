"""Launch one APAEF experiment condition with a single command.

Usage (from the workspace root, after `colcon build` and sourcing):
    ros2 launch launch/apaef_experiment.launch.py condition:=fog

condition: clear | fog | lowlight | fog_lowlight   (default: fog)
viewers:   true | false   (open raw and enhanced image viewers, default: true)

Copyright (c) 2026 Mrityunjay Tiwari. All Rights Reserved. See LICENSE.
"""

import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, OpaqueFunction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

WS_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(WS_ROOT, 'src', 'sar_quadrotor', 'models')
DRONE_SDF = os.path.join(MODELS, 'sar_quad', 'model.sdf')
CONDITIONS = ('clear', 'fog', 'lowlight', 'fog_lowlight')

# ROS 2 Humble's cv_bridge needs the system OpenCV 4. Ignoring the user
# site-packages stops a pip-installed OpenCV 5 in ~/.local from being used.
PY_ENV = {'PYTHONNOUSERSITE': '1'}


def start_gazebo(context):
    condition = LaunchConfiguration('condition').perform(context)
    if condition not in CONDITIONS:
        raise RuntimeError(
            f"condition must be one of {CONDITIONS}, got '{condition}'")
    world = os.path.join(WS_ROOT, 'worlds', f'sar_{condition}.world')
    cmd = (
        'source /usr/share/gazebo/setup.sh && '
        f'export GAZEBO_MODEL_PATH={MODELS}:$GAZEBO_MODEL_PATH && '
        f'gazebo --verbose {world} '
        '-s libgazebo_ros_init.so -s libgazebo_ros_factory.so'
    )
    return [ExecuteProcess(cmd=['bash', '-c', cmd], output='screen')]


def generate_launch_description():
    viewers = LaunchConfiguration('viewers')

    return LaunchDescription([
        DeclareLaunchArgument(
            'condition', default_value='fog',
            description='clear | fog | lowlight | fog_lowlight'),
        DeclareLaunchArgument(
            'viewers', default_value='true',
            description='Open raw and enhanced image viewers'),

        # 1. Gazebo with the selected degradation world
        OpaqueFunction(function=start_gazebo),

        # 2. Spawn the SAR drone with its front camera
        Node(
            package='gazebo_ros', executable='spawn_entity.py',
            arguments=['-entity', 'sar_drone', '-file', DRONE_SDF,
                       '-x', '0', '-y', '0', '-z', '0.2', '-timeout', '120'],
            output='screen'),

        # 3. Adaptive enhancement node
        Node(
            package='sar_image_enhancement',
            executable='adaptive_enhancement',
            output='screen',
            additional_env=PY_ENV),

        # 4. Raw and enhanced image viewers
        Node(
            package='rqt_image_view', executable='rqt_image_view',
            name='raw_view',
            arguments=['/sar_drone/front_camera/image_raw'],
            condition=IfCondition(viewers)),
        Node(
            package='rqt_image_view', executable='rqt_image_view',
            name='enhanced_view',
            arguments=['/sar_drone/enhanced_image'],
            condition=IfCondition(viewers)),
    ])
