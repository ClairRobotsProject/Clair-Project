# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Robot: a name, its Skills and its Sensors. No ROS needed."""

import pytest

from clair_agent.core import Robot, Sensor
from clair_agent.observations import OdometryObservation
from clair_agent.skills import DriveStraightSkill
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
                  skills=[DriveStraightSkill(driver, name='a'),
                          DriveStraightSkill(driver, name='b')])
    assert robot.drivers == [driver]


def test_not_ready_names_offline_drivers_and_silent_sensors():
    odom = FakeSensor('odom')
    robot = Robot('bot', skills=[DriveStraightSkill(OfflineDriver())],
                  sensors=[odom])
    assert robot.not_ready() == ['driver OfflineDriver', "sensor 'odom'"]

    robot.skills = [DriveStraightSkill(FakeDriver())]
    odom.reading = OdometryObservation(x=1.0)
    assert robot.not_ready() == []


def test_a_clock_that_has_not_started_keeps_the_robot_waiting():
    class Stopped(FakeClock):
        def now(self):
            return None

    robot = Robot('bot', skills=[DriveStraightSkill(FakeDriver())], sensors=[Stopped()])
    assert robot.not_ready() == ["sensor 'clock'"]


def test_stop_reaches_every_driver_even_if_one_fails():
    class BrokenDriver(FakeDriver):
        def set_velocity(self, linear, angular):
            raise RuntimeError('link down')

    broken, healthy = BrokenDriver(), FakeDriver()
    robot = Robot('bot', skills=[DriveStraightSkill(broken, name='a'),
                                 DriveStraightSkill(healthy, name='b')])
    with pytest.raises(RuntimeError, match='link down'):
        robot.stop()
    assert healthy.commands == [(0.0, 0.0)]
