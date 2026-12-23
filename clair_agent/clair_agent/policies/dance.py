# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Scripted dance: one base-motion Action for each move of a choreography."""

from dataclasses import dataclass
from typing import Iterable, List, Optional

import yaml

from clair_agent.actions import (
    ArcAction, BaseMotionAction, DriveAction, RotateAction, StopAction)
from clair_agent.core import Action, Policy
from clair_agent.states import DanceState


@dataclass(frozen=True)
class DanceStep:
    """One move of a choreography: keep ``action`` going for ``duration`` seconds."""

    action: BaseMotionAction
    duration: float

    def __post_init__(self):
        if self.duration < 0:
            raise ValueError('duration must be >= 0')


class ScriptedDancePolicy(Policy):
    """Plays a choreography: the number of moves done decides which move comes now."""

    def __init__(self, steps: Iterable[DanceStep]):
        self._steps: List[DanceStep] = list(steps)
        if not self._steps:
            raise ValueError('choreography is empty')

    def get_action(self, state: DanceState) -> Optional[Action]:
        if not 0 <= state.moves_done < len(self._steps):
            return None
        return self._steps[state.moves_done].action


def load_choreography(path: str) -> List[DanceStep]:
    """Read the steps from a YAML file such as ``config/dance.yaml``."""
    with open(path) as f:
        return parse_choreography(yaml.safe_load(f))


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
