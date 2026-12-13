# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""TopicSensor: the ROS part of a Sensor, written once.

It subscribes to one topic and keeps the newest message, converted to an Observation.
A Sensor for a new topic subclasses it and implements only ``_convert(msg)``.
"""

import threading
from typing import Optional

from rclpy.node import Node

from clair_agent.core import Observation, Sensor


def stamp_seconds(stamp) -> float:
    """A ROS header stamp as seconds."""
    return stamp.sec + stamp.nanosec * 1e-9


class TopicSensor(Sensor):
    """Keeps the latest converted message from one topic."""

    def __init__(self, node: Node, name: str, msg_type, topic: str, qos):
        super().__init__(name)
        self._lock = threading.Lock()
        self._latest: Optional[Observation] = None
        self._sub = node.create_subscription(msg_type, topic, self._on_msg, qos)

    def _convert(self, msg) -> Optional[Observation]:
        """Turn one message into an Observation, or None to skip it."""
        raise NotImplementedError

    def _on_msg(self, msg) -> None:
        observation = self._convert(msg)
        if observation is not None:
            with self._lock:
                self._latest = observation

    def read(self) -> Optional[Observation]:
        with self._lock:
            return self._latest
