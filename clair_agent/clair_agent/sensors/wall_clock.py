# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Wall clock Sensor: the computer's own clock. Needs no ROS and no simulator."""

import time

from .clock import ClockSensor


class WallClockSensor(ClockSensor):

    def now(self) -> float:
        return time.monotonic()
