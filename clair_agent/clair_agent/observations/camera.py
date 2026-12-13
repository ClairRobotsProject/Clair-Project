# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""What a camera Sensor reports. Plain data, no ROS types."""

from dataclasses import dataclass
from typing import Any

from clair_agent.core import Observation


@dataclass(frozen=True)
class RGBObservation(Observation):
    """An RGB image as an ``(height, width, 3)`` uint8 array."""

    image: Any = None
    width: int = 0
    height: int = 0
