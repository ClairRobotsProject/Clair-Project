# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Planner: finds a Policy that leads from a State to a goal."""

from abc import ABC, abstractmethod
from typing import Optional

from .policy import Policy
from .state import State
from .state_estimator import StateEstimator


class Planner(ABC):
    """Answers one question, as a PDDL solver does: how do I get from here to the goal?

    The Agent asks at the start of a run, and again whenever the Policy does not know the
    current State. Both are the same call, with the newest State.

    A Planner carries the StateEstimator that reports the States it plans with. The Agent
    calls it; the Planner itself does not.
    """

    def __init__(self, estimator: StateEstimator):
        self.estimator = estimator

    @abstractmethod
    def get_policy(self, state: State, goal: State) -> Optional[Policy]:
        """A Policy that leads from ``state`` to ``goal``, or None if there is none."""
