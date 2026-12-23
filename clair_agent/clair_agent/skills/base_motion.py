# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Skill that drives a wheeled base through a differential-drive Driver."""

from typing import Optional

from clair_agent.actions import (
    ArcAction, BaseMotionAction, DriveAction, RotateAction, StopAction)
from clair_agent.core import Skill, SkillStatus
from clair_agent.drivers import DifferentialDriveDriver


class BaseMotionSkill(Skill):
    """Drives the base at the Action's velocity until it is stopped.

    A velocity has no end of its own, so this Skill stays running and never succeeds
    by itself. The command is re-sent at every step, which keeps the base moving on
    drivers with a command timeout.
    """

    actions = (DriveAction, RotateAction, ArcAction, StopAction)

    def __init__(self, driver: DifferentialDriveDriver, name: str = 'base_motion'):
        super().__init__(name, [driver])
        self.driver = driver
        self._action: Optional[BaseMotionAction] = None

    def start(self, action: BaseMotionAction) -> None:
        self._action = action
        self.update()

    def update(self) -> None:
        self.driver.set_velocity(self._action.linear, self._action.angular)

    def status(self) -> SkillStatus:
        return SkillStatus.IDLE if self._action is None else SkillStatus.RUNNING

    def stop(self) -> None:
        self._action = None
        super().stop()
