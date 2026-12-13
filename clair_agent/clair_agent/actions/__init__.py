# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Action types: what a Policy can ask the robot to do. Plain data, no ROS.

Add one: a frozen dataclass subclassing ``core.Action`` in a file named after the
kind of motion, then a Skill in ``skills/`` that can execute it.
"""

from .base_motion import (
    ArcAction, BaseMotionAction, DriveAction, RotateAction, StopAction)

__all__ = ['ArcAction', 'BaseMotionAction', 'DriveAction', 'RotateAction', 'StopAction']
