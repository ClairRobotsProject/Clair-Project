# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Robots: one file per robot, choosing its Driver, Skills and Sensors.

Each file has ``build(node, clock) -> Robot`` and reads the robot's own ROS parameters
(model, topics). Add one: copy ``turtlebot3.py``, then add it to ROBOTS in ``main.py``.
"""
