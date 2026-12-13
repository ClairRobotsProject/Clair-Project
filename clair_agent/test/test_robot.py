# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Robot: a name, its Skills and its Sensors. No ROS needed."""

import pytest

from clair_agent.core import Robot, Sensor
from clair_agent.observations import OdometryObservation
from clair_agent.skills import BaseMotionSkill
from test_architecture import FakeClock, FakeDriver


class FakeSensor(Sensor):

    def __init__(self, name, reading=None):
        super().__init__(name)
        self.reading = reading

    def read(self):
        return self.reading


class OfflineDriver(FakeDriver):

    def is_ready(self):
        return False


def test_drivers_come_from_the_skills_each_listed_once():
    driver = FakeDriver()
    robot = Robot('two skills, one driver',
                  skills=[BaseMotionSkill(driver, FakeClock(), name='a'),
                          BaseMotionSkill(driver, FakeClock(), name='b')])
    assert robot.drivers == [driver]


def test_not_ready_names_offline_drivers_and_silent_sensors():
    odom = FakeSensor('odom')
    robot = Robot('bot', skills=[BaseMotionSkill(OfflineDriver(), FakeClock())],
                  sensors=[odom])
    assert robot.not_ready() == ['driver OfflineDriver', "sensor 'odom'"]

    robot.skills = [BaseMotionSkill(FakeDriver(), FakeClock())]
    odom.reading = OdometryObservation(x=1.0)
    assert robot.not_ready() == []


def test_stop_reaches_every_driver_even_if_one_fails():
    class BrokenDriver(FakeDriver):
        def set_velocity(self, linear, angular):
            raise RuntimeError('link down')

    broken, healthy = BrokenDriver(), FakeDriver()
    robot = Robot('bot', skills=[BaseMotionSkill(broken, FakeClock(), name='a'),
                                 BaseMotionSkill(healthy, FakeClock(), name='b')])
    with pytest.raises(RuntimeError, match='link down'):
        robot.stop()
    assert healthy.commands == [(0.0, 0.0)]
