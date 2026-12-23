# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Skills: what the hardware can do, through one or more Drivers. No ROS, no clock.

Add one: subclass ``core.Skill`` and implement ``start(action)`` and ``status()``. Then
add it to a robot's map in ``robots/<name>.py``, under the Action it carries out.
"""

from .base_motion import (
    DriveArcSkill, DriveStraightSkill, StandStillSkill, TurnInPlaceSkill)

__all__ = ['DriveArcSkill', 'DriveStraightSkill', 'StandStillSkill', 'TurnInPlaceSkill']
