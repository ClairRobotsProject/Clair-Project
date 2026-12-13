# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Sensors: read the robot and return the latest Observation. These use ROS.

``topic_sensor.py`` does the ROS work once: subscribe to a topic and keep the newest
message. A Sensor for a ROS topic only converts a message into an Observation.

Add one: subclass ``TopicSensor`` (or ``core.Sensor``), implement ``_convert(msg)``
(or ``read()``), and put its Observation type in ``observations/``. Then give it to a
robot in ``robots/<name>.py``.
"""

from .camera import RGBCamera
from .odometry import OdometrySensor
from .topic_sensor import TopicSensor

__all__ = ['OdometrySensor', 'RGBCamera', 'TopicSensor']
