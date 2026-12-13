# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""ROS 2 plumbing shared by every robot. You rarely need to change it.

    node.py            the node that runs an Agent: wait for the robot, run, reset, stop
    clock.py           RosClock, so durations follow simulation time
    launch_helpers.py  launch arguments and the Agent node, used by launch/*.launch.py
"""
