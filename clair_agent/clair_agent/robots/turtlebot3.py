# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""TurtleBot3: a wheeled base with a clock, odometry and, on the Waffle Pi, an RGB camera.

The factory reads the robot's own ROS parameters and creates its Driver, Skills and
Sensors. To add another robot, copy this file and list its factory in ROBOTS in main.py.
"""

import os
from typing import Dict, List, Type

from rclpy.node import Node

from clair_agent.actions import ArcAction, DriveAction, RotateAction, StopAction
from clair_agent.core import Action, RobotFactory, Sensor, Skill
from clair_agent.drivers.turtlebot3 import TurtleBot3Driver
from clair_agent.sensors.camera import RGBCamera
from clair_agent.sensors.odometry import OdometrySensor
from clair_agent.sensors.ros_clock import RosClockSensor
from clair_agent.skills import (
    DriveArcSkill, DriveStraightSkill, StandStillSkill, TurnInPlaceSkill)


class TurtleBot3Factory(RobotFactory):

    def __init__(self, node: Node):
        self.node = node
        self.model = node.declare_parameter(
            'model', os.environ.get('TURTLEBOT3_MODEL', 'burger')).value
        self.cmd_vel_topic = node.declare_parameter('cmd_vel_topic', 'cmd_vel').value
        self.odom_topic = node.declare_parameter('odom_topic', 'odom').value
        self.stamped = node.declare_parameter('stamped_cmd_vel', False).value
        self.use_camera = node.declare_parameter('use_camera', False).value
        self.camera_topic = node.declare_parameter('camera_topic', 'camera/image_raw').value
        self.name = f'TurtleBot3 {self.model}'

    def create_skill_map(self) -> Dict[Type[Action], Skill]:
        driver = TurtleBot3Driver(self.node, self.model, self.cmd_vel_topic, self.stamped)
        return {
            DriveAction: DriveStraightSkill(driver),
            RotateAction: TurnInPlaceSkill(driver),
            ArcAction: DriveArcSkill(driver),
            StopAction: StandStillSkill(driver),
        }

    def create_sensors(self) -> List[Sensor]:
        sensors = [RosClockSensor(self.node), OdometrySensor(self.node, self.odom_topic)]
        if self.use_camera:
            sensors.append(RGBCamera(self.node, self.camera_topic))
        return sensors
