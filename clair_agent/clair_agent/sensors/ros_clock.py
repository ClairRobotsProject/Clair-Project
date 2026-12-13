# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""ROS clock Sensor: ROS time from a node.

With ``use_sim_time`` (as in the launch files) this is the simulator's clock,
published on /clock; otherwise it is the computer's clock.
"""

from typing import Optional

from rclpy.node import Node

from .clock import ClockSensor


class RosClockSensor(ClockSensor):

    def __init__(self, node: Node, name: str = 'clock'):
        super().__init__(name)
        self._clock = node.get_clock()

    def now(self) -> Optional[float]:
        seconds = self._clock.now().nanoseconds * 1e-9
        return seconds if seconds > 0 else None  # simulation time is 0 until /clock arrives
