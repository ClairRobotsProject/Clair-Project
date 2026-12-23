# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""How far the dance is, worked out from the clock Sensor."""

from typing import Iterable, List, Optional

from clair_agent.core import CompositeObservation, StateEstimator
from clair_agent.observations import ClockObservation
from clair_agent.states import DanceState


class DanceStateEstimator(StateEstimator):
    """Counts the finished moves: one is done once it has lasted its duration.

    The moves follow a schedule, so small delays do not add up.
    """

    def __init__(self, durations: Iterable[float]):
        self._durations: List[float] = list(durations)
        self.reset()

    def estimate(self, observation: CompositeObservation) -> DanceState:
        clock = observation.find(ClockObservation)
        if clock is None:
            raise RuntimeError('the dance needs a clock Sensor on the robot')
        if self._move_start is None:
            self._move_start = clock.time
        while (self._moves_done < len(self._durations)
               and clock.time - self._move_start + 1e-9 >= self._durations[self._moves_done]):
            self._move_start += self._durations[self._moves_done]
            self._moves_done += 1
        return DanceState(moves_done=self._moves_done)

    def reset(self) -> None:
        self._moves_done = 0
        self._move_start: Optional[float] = None
