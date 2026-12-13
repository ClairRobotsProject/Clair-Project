# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Skills: how Actions are carried out, through one or more Drivers. No ROS.

Add one: subclass ``core.Skill`` and implement ``can_execute(action)`` and
``execute(action, cancel)``. Then give it to a robot in ``robots/<name>.py``.
"""

from .base_motion import BaseMotionSkill

__all__ = ['BaseMotionSkill']
