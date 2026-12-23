# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Launch arguments and the Agent node, shared by every file in launch/."""

from launch.actions import DeclareLaunchArgument, EmitEvent, RegisterEventHandler
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import EnvironmentVariable, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def agent_arguments():
    return [
        DeclareLaunchArgument(
            'robot', default_value='turtlebot3',
            description='Robot to run on; a name from ROBOTS in main.py'),
        DeclareLaunchArgument(
            'planner', default_value='dance',
            description='Planner to run; a name from PLANNERS in main.py'),
        DeclareLaunchArgument(
            'model',
            default_value=EnvironmentVariable('TURTLEBOT3_MODEL', default_value='burger'),
            description='TurtleBot3 model: burger, waffle or waffle_pi'),
        DeclareLaunchArgument(
            'dance_file', default_value='',
            description='dance planner: choreography YAML; empty uses config/dance.yaml'),
        DeclareLaunchArgument(
            'runs', default_value='1', description='How many times to run the Planner'),
        DeclareLaunchArgument(
            'use_camera', default_value='false',
            description='Attach the RGB camera Sensor (waffle_pi only)'),
        DeclareLaunchArgument(
            'shutdown_when_done', default_value='false',
            description='Shut the whole launch down when the Agent finishes'),
        DeclareLaunchArgument(
            'start_agent', default_value='true',
            description='Start the Agent; false starts only the simulation'),
    ]


def agent_actions(reset_service='', reset_service_type='empty'):
    """The Agent node, plus an optional shutdown when it exits."""
    node = Node(
        package='clair_agent', executable='agent', name='agent',
        output='screen', condition=IfCondition(LaunchConfiguration('start_agent')),
        parameters=[{
            'use_sim_time': True,
            'robot': LaunchConfiguration('robot'),
            'planner': LaunchConfiguration('planner'),
            'model': LaunchConfiguration('model'),
            'dance_file': LaunchConfiguration('dance_file'),
            'runs': ParameterValue(LaunchConfiguration('runs'), value_type=int),
            'use_camera': ParameterValue(
                LaunchConfiguration('use_camera'), value_type=bool),
            'reset_service': reset_service,
            'reset_service_type': reset_service_type,
        }])
    shutdown = RegisterEventHandler(
        OnProcessExit(
            target_action=node,
            on_exit=[EmitEvent(event=Shutdown(reason='agent finished'))]),
        condition=IfCondition(LaunchConfiguration('shutdown_when_done')))
    return [node, shutdown]
