# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""PlannerFactory: creates everything that depends on the problem to solve."""

from abc import ABC, abstractmethod

from .planner import Planner
from .state import State
from .state_estimator import StateEstimator


class PlannerFactory(ABC):
    """Abstract Factory for the parts of one problem, which must share the same State type.

    Each problem has its own concrete factory. The code that builds an Agent knows only
    this class, so another problem means another factory and no other change.
    """

    @abstractmethod
    def create_state_estimator(self) -> StateEstimator:
        """The StateEstimator that reports this problem's States."""

    @abstractmethod
    def create_planner(self) -> Planner:
        """The Planner, with its StateEstimator in it, ready to give to an Agent."""

    @abstractmethod
    def create_goal(self) -> State:
        """The goal to give to ``Agent.run``."""
