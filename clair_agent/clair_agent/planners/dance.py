# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Planner for the dance. The choreography is the plan, so there is nothing to search."""

from typing import Iterable, List

from clair_agent.core import Planner, PlannerFactory, Policy, StateEstimator
from clair_agent.policies import DanceStep, ScriptedDancePolicy
from clair_agent.state_estimators import DanceStateEstimator
from clair_agent.states import DanceState


class DancePlanner(Planner):

    def __init__(self, estimator: StateEstimator, steps: Iterable[DanceStep]):
        super().__init__(estimator)
        self._steps: List[DanceStep] = list(steps)

    def get_policy(self, state: DanceState, goal: DanceState) -> Policy:
        return ScriptedDancePolicy(self._steps)


class DancePlannerFactory(PlannerFactory):
    """Everything a dance needs, made from the steps of its choreography."""

    def __init__(self, steps: Iterable[DanceStep]):
        self._steps: List[DanceStep] = list(steps)

    def create_state_estimator(self) -> DanceStateEstimator:
        return DanceStateEstimator([step.duration for step in self._steps])

    def create_planner(self) -> DancePlanner:
        return DancePlanner(self.create_state_estimator(), self._steps)

    def create_goal(self) -> DanceState:
        return DanceState(moves_done=len(self._steps))
