# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Robot: what a robot can do (its Skills) and what it can sense (its Sensors)."""

from dataclasses import dataclass, field
from typing import List

from .driver import Driver
from .sensor import Sensor
from .skill import Skill


@dataclass
class Robot:
    """A robot as the Agent sees it: a name, its Skills and its Sensors.

    The Drivers are the ones the Skills use, so they are not listed separately.
    A robot's ``build()`` function in ``robots/`` creates one of these.
    """

    name: str
    skills: List[Skill]
    sensors: List[Sensor] = field(default_factory=list)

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
