# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Action types: what a Policy can ask the robot to do. Plain data, no ROS.

An Action is a command for right now; the Policy repeats it for as long as it wants.
Add one: a frozen dataclass subclassing ``core.Action``. Then give it a Skill in the map
of every robot that can do it, in ``robots/``.
"""

from .base_motion import (
    ArcAction, BaseMotionAction, DriveAction, RotateAction, StopAction)

__all__ = ['ArcAction', 'BaseMotionAction', 'DriveAction', 'RotateAction', 'StopAction']
