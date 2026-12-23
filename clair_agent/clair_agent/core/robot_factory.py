# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""RobotFactory: creates everything that depends on the robot's hardware."""

from abc import ABC, abstractmethod
from typing import Dict, List, Type

from .action import Action
from .robot import Robot
from .sensor import Sensor
from .skill import Skill


class RobotFactory(ABC):
    """Abstract Factory for the parts of one robot, which must fit the same hardware.

    Each robot has its own concrete factory. The code that builds an Agent knows only
    this class, so another robot means another factory and no other change.
    """

    #: The robot's name, for messages.
    name: str = 'robot'

    @abstractmethod
    def create_skill_map(self) -> Dict[Type[Action], Skill]:
        """The robot's Skills, each under the Action types it carries out."""

    @abstractmethod
    def create_sensors(self) -> List[Sensor]:
        """The robot's Sensors, the clock too."""

    def create_robot(self) -> Robot:
        """The finished Robot, ready to give to an Agent."""
        return Robot(name=self.name, skill_map=self.create_skill_map(),
                     sensors=self.create_sensors())
