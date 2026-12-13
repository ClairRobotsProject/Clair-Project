# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""TurtleBot3: a wheeled base with odometry and, on the Waffle Pi, an RGB camera.

``build()`` chooses the robot's Driver, Skills and Sensors and reads the robot's own
ROS parameters. To add another robot, copy this file and list it in ROBOTS in main.py.
"""

import os

from rclpy.node import Node

from clair_agent.core import Clock, Robot
from clair_agent.drivers.turtlebot3 import TurtleBot3Driver
from clair_agent.sensors import OdometrySensor, RGBCamera
from clair_agent.skills import BaseMotionSkill


def build(node: Node, clock: Clock) -> Robot:
    model = node.declare_parameter(
        'model', os.environ.get('TURTLEBOT3_MODEL', 'burger')).value
    cmd_vel_topic = node.declare_parameter('cmd_vel_topic', 'cmd_vel').value
    odom_topic = node.declare_parameter('odom_topic', 'odom').value
    stamped = node.declare_parameter('stamped_cmd_vel', False).value
    rate_hz = node.declare_parameter('command_rate_hz', 20.0).value
    use_camera = node.declare_parameter('use_camera', False).value
    camera_topic = node.declare_parameter('camera_topic', 'camera/image_raw').value

    driver = TurtleBot3Driver(node, model, cmd_vel_topic, stamped)
    sensors = [OdometrySensor(node, odom_topic)]
    if use_camera:
        sensors.append(RGBCamera(node, camera_topic))
    return Robot(name=f'TurtleBot3 {model}',
                 skills=[BaseMotionSkill(driver, clock, rate_hz)],
                 sensors=sensors)
