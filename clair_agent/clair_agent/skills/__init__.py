# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Skills: how Actions are carried out, through one or more Drivers. No ROS, no clock.

Add one: subclass ``core.Skill``, list the Action types it accepts in ``actions``, and
implement ``execute(action)`` to apply one Action (the Agent calls it at every step).
Then give it to a robot in ``robots/<name>.py``.
"""

from .base_motion import BaseMotionSkill

__all__ = ['BaseMotionSkill']
