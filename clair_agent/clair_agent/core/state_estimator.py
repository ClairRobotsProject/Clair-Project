# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""StateEstimator: works out the State from what the Sensors report."""

from abc import ABC, abstractmethod

from .observation import CompositeObservation
from .state import State


class StateEstimator(ABC):
    """Turns the latest Observation into the State the problem is in now.

    This is the only part that sees Observations, so a problem that depends on time
    reads the clock Sensor's reading here. It may remember earlier Observations.
    """

    @abstractmethod
    def estimate(self, observation: CompositeObservation) -> State:
        """The current State. Called once at every step, also for the first State."""

    def reset(self) -> None:
        """Forget earlier Observations so the behavior can run again."""
