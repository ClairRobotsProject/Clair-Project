# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""What an odometry Sensor reports. Plain data, no ROS types."""

from dataclasses import dataclass

from clair_agent.core import Observation


@dataclass(frozen=True)
class OdometryObservation(Observation):
    """Planar pose (m, rad) and body velocity (m/s, rad/s) in the odom frame."""

    x: float = 0.0
    y: float = 0.0
    yaw: float = 0.0
    linear: float = 0.0
    angular: float = 0.0
