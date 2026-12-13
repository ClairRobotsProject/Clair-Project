# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Action types: what a Policy can ask the robot to do. Plain data, no ROS.

An Action is a command for right now; the Policy repeats it for as long as it wants.
Add one: a frozen dataclass subclassing ``core.Action``, then a Skill in ``skills/``
that lists it in its ``actions``.
"""

from .base_motion import (
    ArcAction, BaseMotionAction, DriveAction, RotateAction, StopAction)

__all__ = ['ArcAction', 'BaseMotionAction', 'DriveAction', 'RotateAction', 'StopAction']
