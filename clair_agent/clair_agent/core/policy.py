# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Policy: decides *what* to do in each State."""

from abc import ABC, abstractmethod
from typing import Optional

from .action import Action
from .state import State


class Policy(ABC):
    """A map from State to Action, made by a Planner.

    The same State always gives the same Action, so a Policy remembers nothing. It must
    not contain robot transport or simulator code; it only returns Actions.
    """

    @abstractmethod
    def get_action(self, state: State) -> Optional[Action]:
        """The Action to do in ``state``.

        None means this Policy does not know ``state``: the plan no longer fits, and the
        Agent asks the Planner for a new Policy. It does not mean "finished"; a run is
        finished when the State satisfies the goal.
        """
