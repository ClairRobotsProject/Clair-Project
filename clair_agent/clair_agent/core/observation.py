# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Observation: what the Sensors report, the input of a StateEstimator."""

from abc import ABC
from dataclasses import dataclass, field
from typing import Dict, Optional, Type, TypeVar

T = TypeVar('T', bound='Observation')


@dataclass(frozen=True)
class Observation(ABC):
    """Base class for sensor output. ``stamp`` is when the reading was taken, in
    seconds of the Sensor's own time source (0 if it has none)."""

    stamp: float = 0.0


@dataclass(frozen=True)
class CompositeObservation(Observation):
    """The latest Observation from each of the Agent's Sensors, keyed by sensor name.

    A sensor that has produced nothing yet maps to ``None``.
    """

    observations: Dict[str, Optional[Observation]] = field(default_factory=dict)

    def get(self, sensor_name: str) -> Optional[Observation]:
        return self.observations.get(sensor_name)

    def find(self, kind: Type[T]) -> Optional[T]:
        """The first reading of type ``kind``, whatever its Sensor is called."""
        for reading in self.observations.values():
            if isinstance(reading, kind):
                return reading
        return None
