# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""What a wheeled base can do: drive straight, turn in place, drive an arc, stand still."""

from typing import Optional

from clair_agent.actions import (
    ArcAction, BaseMotionAction, DriveAction, RotateAction, StopAction)
from clair_agent.core import Skill, SkillStatus
from clair_agent.drivers import DifferentialDriveDriver


class BaseMotionSkill(Skill):
    """The part the Skills below share. Give a robot those, not this one.

    Each sends its Action's velocity until it is stopped. A velocity has no end of its
    own, so these Skills stay running and never succeed by themselves. The command is
    re-sent at every step, which keeps the base moving on drivers with a command timeout.
    """

    def __init__(self, driver: DifferentialDriveDriver, name: str):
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


class DriveStraightSkill(BaseMotionSkill):
    """Drive straight, forward or backward."""

    actions = (DriveAction,)

    def __init__(self, driver: DifferentialDriveDriver, name: str = 'drive_straight'):
        super().__init__(driver, name)


class TurnInPlaceSkill(BaseMotionSkill):
    """Turn on the spot, left or right."""

    actions = (RotateAction,)

    def __init__(self, driver: DifferentialDriveDriver, name: str = 'turn_in_place'):
        super().__init__(driver, name)


class DriveArcSkill(BaseMotionSkill):
    """Drive along a curve: move and turn at the same time."""

    actions = (ArcAction,)

    def __init__(self, driver: DifferentialDriveDriver, name: str = 'drive_arc'):
        super().__init__(driver, name)


class StandStillSkill(BaseMotionSkill):
    """Hold the base still."""

    actions = (StopAction,)

    def __init__(self, driver: DifferentialDriveDriver, name: str = 'stand_still'):
        super().__init__(driver, name)
