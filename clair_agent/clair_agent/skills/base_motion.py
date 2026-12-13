# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Skill that carries out base-motion Actions on a differential-drive Driver."""

from clair_agent.actions import ArcAction, DriveAction, RotateAction, StopAction
from clair_agent.core import Skill
from clair_agent.drivers import DifferentialDriveDriver


class BaseMotionSkill(Skill):
    """Sends the Action's velocity to the Driver.

    The Agent calls ``execute`` at every step, so the command is re-sent and the base
    keeps moving on drivers with a command timeout.
    """

    actions = (DriveAction, RotateAction, ArcAction, StopAction)

    def __init__(self, driver: DifferentialDriveDriver, name: str = 'base_motion'):
        super().__init__(name, [driver])
        self.driver = driver

    def execute(self, action) -> None:
        self.driver.set_velocity(action.linear, action.angular)
