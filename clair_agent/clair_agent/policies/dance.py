# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Scripted dance: base-motion Actions held for set times, timed with the clock Sensor."""

from dataclasses import dataclass
from typing import Iterable, List, Optional, Tuple

import yaml

from clair_agent.actions import (
    ArcAction, BaseMotionAction, DriveAction, RotateAction, StopAction)
from clair_agent.core import Action, CompositeObservation, Policy
from clair_agent.observations import ClockObservation


@dataclass(frozen=True)
class DanceStep:
    """One move of a choreography: keep ``action`` going for ``duration`` seconds."""

    action: BaseMotionAction
    duration: float

    def __post_init__(self):
        if self.duration < 0:
            raise ValueError('duration must be >= 0')


class ScriptedDancePolicy(Policy):
    """Plays a choreography, timing each step with the robot's clock Sensor.

    At every step it returns the current move's Action. It moves on once the clock
    reading shows the move has lasted its ``duration``, and returns ``None`` after
    the last one. Steps follow a schedule, so small delays do not add up.
    """

    def __init__(self, steps: Iterable[DanceStep]):
        self._steps: List[DanceStep] = list(steps)
        if not self._steps:
            raise ValueError('choreography is empty')
        self.reset()

    def get_action(self, observation: CompositeObservation) -> Optional[Action]:
        clock = observation.find(ClockObservation)
        if clock is None:
            raise RuntimeError('the dance needs a clock Sensor on the robot')
        if self._step_start is None:
            self._step_start = clock.time
        while (self._index < len(self._steps)
               and clock.time - self._step_start + 1e-9 >= self._steps[self._index].duration):
            self._step_start += self._steps[self._index].duration
            self._index += 1
        if self._index >= len(self._steps):
            return None
        return self._steps[self._index].action

    def reset(self) -> None:
        self._index = 0
        self._step_start: Optional[float] = None

    @property
    def steps(self) -> Tuple[DanceStep, ...]:
        return tuple(self._steps)

    def __len__(self) -> int:
        return len(self._steps)

    @property
    def total_duration(self) -> float:
        return sum(step.duration for step in self._steps)

    @classmethod
    def from_yaml(cls, path: str) -> 'ScriptedDancePolicy':
        with open(path) as f:
            data = yaml.safe_load(f)
        return cls(parse_choreography(data))


def parse_choreography(data) -> List[DanceStep]:
    """Build steps from ``{'dance': [{name, linear, angular, duration, repeat}]}``."""
    if not isinstance(data, dict) or not isinstance(data.get('dance'), list):
        raise ValueError("choreography file needs a top-level 'dance' list")
    steps: List[DanceStep] = []
    for i, step in enumerate(data['dance']):
        if not isinstance(step, dict) or 'duration' not in step:
            raise ValueError(f"dance step {i} needs at least a 'duration'")
        unknown = set(step) - {'name', 'linear', 'angular', 'duration', 'repeat'}
        if unknown:
            raise ValueError(f'dance step {i} has unknown keys: {sorted(unknown)}')
        linear = float(step.get('linear', 0.0))
        angular = float(step.get('angular', 0.0))
        if linear and angular:
            kind = ArcAction
        elif linear:
            kind = DriveAction
        elif angular:
            kind = RotateAction
        else:
            kind = StopAction
        action = kind(linear=linear, angular=angular, label=str(step.get('name', '')))
        steps.extend([DanceStep(action, float(step['duration']))] * int(step.get('repeat', 1)))
    return steps
