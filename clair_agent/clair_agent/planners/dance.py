# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Planner for the dance. The choreography is the plan, so there is nothing to search."""

from typing import Iterable, List

from clair_agent.core import Planner, Policy
from clair_agent.policies import DanceStep, ScriptedDancePolicy
from clair_agent.states import DanceState


class DancePlanner(Planner):

    def __init__(self, steps: Iterable[DanceStep]):
        self._steps: List[DanceStep] = list(steps)

    def get_policy(self, state: DanceState, goal: DanceState) -> Policy:
        return ScriptedDancePolicy(self._steps)
