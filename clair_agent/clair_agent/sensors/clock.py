# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""ClockSensor: a Sensor that reports the robot's time. No ROS.

Any time source can be one: simulation time, a real-time clock chip, the
computer's own clock. StateEstimators that need time read it like any other Sensor.
"""

from abc import abstractmethod
from typing import Optional

from clair_agent.core import Sensor
from clair_agent.observations import ClockObservation


class ClockSensor(Sensor):

    def __init__(self, name: str = 'clock'):
        super().__init__(name)

    @abstractmethod
    def now(self) -> Optional[float]:
        """Current time in seconds, or None while the clock has not started."""

    def read(self) -> Optional[ClockObservation]:
        seconds = self.now()
        return None if seconds is None else ClockObservation(stamp=seconds)
