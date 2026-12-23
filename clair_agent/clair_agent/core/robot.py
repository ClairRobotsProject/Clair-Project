# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Robot: what a robot can do (Actions and their Skills) and what it can sense."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Type

from .action import Action
from .driver import Driver
from .sensor import Sensor
from .skill import Skill


@dataclass
class Robot:
    """A robot as the Agent sees it: a name, a map from Actions to Skills, and Sensors.

    ``skill_map`` says which Skill carries out each type of Action. It is the only link
    between the two: Actions and Skills do not know each other. The Drivers are the ones
    the Skills use, so they are not listed separately. A RobotFactory creates a Robot.
    """

    name: str
    skill_map: Dict[Type[Action], Skill]
    sensors: List[Sensor] = field(default_factory=list)

    def skill_for(self, action: Action) -> Optional[Skill]:
        """The Skill that carries out ``action``, or None if the robot cannot do it.

        An Action type that is not in the map uses the entry of its parent type.
        """
        for kind in type(action).__mro__:
            if kind in self.skill_map:
                return self.skill_map[kind]
        return None

    @property
    def skills(self) -> List[Skill]:
        """What the robot can do: every Skill in the map, each listed once."""
        unique: List[Skill] = []
        for skill in self.skill_map.values():
            if not any(skill is seen for seen in unique):
                unique.append(skill)
        return unique

    @property
    def drivers(self) -> List[Driver]:
        """Every Driver the Skills use, each listed once."""
        unique: List[Driver] = []
        for skill in self.skills:
            for driver in skill.drivers:
                if not any(driver is seen for seen in unique):
                    unique.append(driver)
        return unique

    def not_ready(self) -> List[str]:
        """What the robot is still waiting for: Drivers not connected, Sensors with no data."""
        missing = [f'driver {type(d).__name__}' for d in self.drivers if not d.is_ready()]
        missing += [f'sensor {s.name!r}' for s in self.sensors if s.read() is None]
        return missing

    def stop(self) -> None:
        """Stop every Driver. All are tried even if one fails; the first error is re-raised."""
        error = None
        for driver in self.drivers:
            try:
                driver.stop()
            except Exception as exc:
                error = error or exc
        if error is not None:
            raise error
