# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""What a clock Sensor reports: the robot's current time. Plain data, no ROS."""

from dataclasses import dataclass

from clair_agent.core import Observation


@dataclass(frozen=True)
class ClockObservation(Observation):
    """The current time in seconds (also in ``stamp``)."""

    @property
    def time(self) -> float:
        return self.stamp
