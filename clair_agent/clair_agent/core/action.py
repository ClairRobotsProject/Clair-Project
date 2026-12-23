# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Action: what a Policy asks the robot to do, free of transport details."""

from abc import ABC


class Action(ABC):
    """Base class for every request a Policy can make.

    An Action belongs to the problem, not to the robot: it says what should happen and
    names no Skill, Driver or Sensor. Concrete actions are plain data (see
    ``clair_agent.actions``) without ROS types, so a Policy never depends on how the
    action is executed.
    An Action is a command for right now: the Policy returns it again at every
    step for as long as it wants it to continue.
    """

    @property
    def name(self) -> str:
        return type(self).__name__
