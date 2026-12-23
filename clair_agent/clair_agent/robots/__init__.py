# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Robots: one file per robot, with the factory that creates its Skills and Sensors.

Each factory subclasses ``core.RobotFactory`` and reads the robot's own ROS parameters
(model, topics). Add one: copy ``turtlebot3.py``, then add it to ROBOTS in ``main.py``.
"""
