# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Drivers: the only code that commands the hardware.

``differential_drive.py`` is a family: the commands any wheeled base accepts (no ROS).
``turtlebot3.py`` implements that family for one robot over ROS. Import ROS-backed
Drivers from their own module, e.g. ``from clair_agent.drivers.turtlebot3 import ...``,
so this package stays importable without ROS.

Add one: subclass a family (or ``core.Driver`` for a new kind of hardware) and implement
its abstract methods. Then use it in ``robots/<name>.py``.
"""

from .differential_drive import DifferentialDriveDriver

__all__ = ['DifferentialDriveDriver']
