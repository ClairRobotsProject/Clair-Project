# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""State types: what each problem needs to know. Plain data, no ROS.

Add one: a frozen dataclass subclassing ``core.State``. Goals are written with it too, so
override ``satisfies(goal)`` if reaching the goal means more than being equal to it.
"""

from .dance import DanceState

__all__ = ['DanceState']
