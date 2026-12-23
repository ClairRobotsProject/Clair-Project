# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Skill: one thing the robot's hardware can do, through one or more Drivers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Sequence, Tuple, Type

from .action import Action
from .driver import Driver


class SkillStatus(Enum):
    """How a Skill is doing right now."""

    IDLE = 'idle'            # not started yet, or stopped
    RUNNING = 'running'
    SUCCEEDED = 'succeeded'
    FAILED = 'failed'


class ExecutionStatus(Enum):
    """How a whole run ended."""

    SUCCEEDED = 'succeeded'
    CANCELLED = 'cancelled'
    FAILED = 'failed'


@dataclass(frozen=True)
class ExecutionResult:
    status: ExecutionStatus
    message: str = ''

    @property
    def ok(self) -> bool:
        return self.status is ExecutionStatus.SUCCEEDED


class Skill(ABC):
    """One thing the hardware can do: drive a base, move an arm, close a gripper.

    A robot's Skills are the list of what it can do. ``start`` begins the work and
    returns at once; the work goes on afterwards and ``status`` tells how it is going.
    At every later step the Agent calls ``update`` while the Skill is running. ``stop``
    is called when the Policy moves on to another Skill and when a run ends.

    None of these may wait. A Skill never sees a clock or a Sensor and never decides
    what to do next. Raise an exception when something goes wrong.
    """

    #: The Action types this Skill carries out. A Policy may return only Actions
    #: that one of its Agent's Skills lists here.
    actions: Tuple[Type[Action], ...] = ()

    def __init__(self, name: str, drivers: Sequence[Driver]):
        if not drivers:
            raise ValueError(f'Skill {name!r} needs at least one Driver')
        if not self.actions:
            raise ValueError(
                f'{type(self).__name__} must list the Action types it accepts in `actions`')
        self.name = name
        self.drivers = list(drivers)

    def can_execute(self, action: Action) -> bool:
        return isinstance(action, self.actions)

    @abstractmethod
    def start(self, action: Action) -> None:
        """Begin carrying out ``action``, replacing whatever this Skill was doing."""

    @abstractmethod
    def status(self) -> SkillStatus:
        """How the started Action is going."""

    def update(self) -> None:
        """Called at every later step while running. Override it to re-send a command
        that the hardware must keep hearing; a goal that is sent once needs nothing."""

    def stop(self) -> None:
        for driver in self.drivers:
            driver.stop()
