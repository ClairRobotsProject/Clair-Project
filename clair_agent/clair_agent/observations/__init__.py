# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Observation types: what the Sensors report. Plain data, no ROS.

Add one: a frozen dataclass subclassing ``core.Observation``, returned by a Sensor
in ``sensors/`` (each file here has a Sensor file of the same name there).
"""

from .camera import RGBObservation
from .clock import ClockObservation
from .odometry import OdometryObservation

__all__ = ['ClockObservation', 'OdometryObservation', 'RGBObservation']
