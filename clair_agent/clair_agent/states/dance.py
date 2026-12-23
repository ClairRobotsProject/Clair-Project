# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""The State of a dance: how far into the choreography the robot is."""

from dataclasses import dataclass

from clair_agent.core import State


@dataclass(frozen=True)
class DanceState(State):
    """``moves_done`` moves are finished; the goal is a State with all of them done."""

    moves_done: int = 0
