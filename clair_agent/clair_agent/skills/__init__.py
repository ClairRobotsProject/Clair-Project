# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Skills: what the hardware can do, through one or more Drivers. No ROS, no clock.

Add one: subclass ``core.Skill``, list the Action types it accepts in ``actions``, and
implement ``start(action)`` and ``status()``. Then give it to a robot in
``robots/<name>.py``.
"""

from .base_motion import (
    DriveArcSkill, DriveStraightSkill, StandStillSkill, TurnInPlaceSkill)

__all__ = ['DriveArcSkill', 'DriveStraightSkill', 'StandStillSkill', 'TurnInPlaceSkill']
