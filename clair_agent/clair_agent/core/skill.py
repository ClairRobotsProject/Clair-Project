# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Skill: knows *how* to carry out an Action through one or more Drivers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Sequence, Tuple, Type

from .action import Action
from .driver import Driver


class ExecutionStatus(Enum):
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
    """Carries out the Actions it accepts, through its Drivers.

    A Skill never sees a clock or a Sensor; it only receives Actions. The Agent
    calls ``execute`` once per step with the Policy's current Action, so it must
    return quickly. ``stop`` is called when the Policy moves on to another Skill
    and when a run ends.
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
    def execute(self, action: Action) -> None:
        """Apply ``action`` now, e.g. send one command. Raise an exception on failure."""

    def stop(self) -> None:
        for driver in self.drivers:
            driver.stop()
