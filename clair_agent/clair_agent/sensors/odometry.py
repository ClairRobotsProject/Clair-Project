# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Odometry Sensor: the robot's pose and velocity from a nav_msgs/Odometry topic."""

import math

from nav_msgs.msg import Odometry
from rclpy.node import Node

from clair_agent.observations import OdometryObservation

from .topic_sensor import TopicSensor, stamp_seconds


class OdometrySensor(TopicSensor):

    def __init__(self, node: Node, topic: str = 'odom', name: str = 'odom'):
        super().__init__(node, name, Odometry, topic, 10)

    def _convert(self, msg: Odometry) -> OdometryObservation:
        p, q = msg.pose.pose.position, msg.pose.pose.orientation
        yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y),
                         1.0 - 2.0 * (q.y * q.y + q.z * q.z))
        return OdometryObservation(
            stamp=stamp_seconds(msg.header.stamp), x=p.x, y=p.y, yaw=yaw,
            linear=msg.twist.twist.linear.x, angular=msg.twist.twist.angular.z)
