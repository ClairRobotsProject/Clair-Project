# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""State: what is true about the problem right now. A goal is a State too."""

from abc import ABC


class State(ABC):
    """Base class for the States of a problem. Each problem defines its own.

    A State is plain data (a frozen dataclass) and holds only what the problem needs to
    decide what to do next: no raw sensor readings, no ROS types.

    A goal is written as a State of the same kind, as in PDDL: it says what must be true
    at the end.
    """

    def satisfies(self, goal: 'State') -> bool:
        """Whether ``goal`` is reached in this State.

        By default the two must be equal. A goal that names only part of what is true,
        as PDDL goals do, needs its own check: a State that holds a set of facts returns
        ``goal.facts <= self.facts``.
        """
        return self == goal
