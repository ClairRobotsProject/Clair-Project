# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Robot: a name, a map from Actions to Skills, and its Sensors. No ROS needed."""

import pytest

from clair_agent.actions import ArcAction, DriveAction, RotateAction, StopAction
from clair_agent.core import Robot, Sensor
from clair_agent.observations import OdometryObservation
from clair_agent.skills import DriveStraightSkill, TurnInPlaceSkill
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


def test_the_map_says_which_skill_carries_out_an_action():
    class SlowDrive(DriveAction):
        pass

    drive, turn = DriveStraightSkill(FakeDriver()), TurnInPlaceSkill(FakeDriver())
    robot = Robot('bot', {DriveAction: drive, RotateAction: turn})
    assert robot.skill_for(DriveAction(linear=0.1)) is drive
    assert robot.skill_for(RotateAction(angular=1.0)) is turn
    assert robot.skill_for(SlowDrive(linear=0.1)) is drive  # its parent type is in the map
    assert robot.skill_for(ArcAction()) is None


def test_skills_and_drivers_come_from_the_map_each_listed_once():
    driver = FakeDriver()
    drive, turn = DriveStraightSkill(driver), TurnInPlaceSkill(driver)
    robot = Robot('two skills, one driver',
                  {DriveAction: drive, StopAction: drive, RotateAction: turn})
    assert robot.skills == [drive, turn]
    assert robot.drivers == [driver]


def test_not_ready_names_offline_drivers_and_silent_sensors():
    odom = FakeSensor('odom')
    robot = Robot('bot', {DriveAction: DriveStraightSkill(OfflineDriver())}, sensors=[odom])
    assert robot.not_ready() == ['driver OfflineDriver', "sensor 'odom'"]

    robot.skill_map = {DriveAction: DriveStraightSkill(FakeDriver())}
    odom.reading = OdometryObservation(x=1.0)
    assert robot.not_ready() == []


def test_a_clock_that_has_not_started_keeps_the_robot_waiting():
    class Stopped(FakeClock):
        def now(self):
            return None

    robot = Robot('bot', {DriveAction: DriveStraightSkill(FakeDriver())}, sensors=[Stopped()])
    assert robot.not_ready() == ["sensor 'clock'"]


def test_stop_reaches_every_driver_even_if_one_fails():
    class BrokenDriver(FakeDriver):
        def set_velocity(self, linear, angular):
            raise RuntimeError('link down')

    broken, healthy = BrokenDriver(), FakeDriver()
    robot = Robot('bot', {DriveAction: DriveStraightSkill(broken),
                          RotateAction: TurnInPlaceSkill(healthy)})
    with pytest.raises(RuntimeError, match='link down'):
        robot.stop()
    assert healthy.commands == [(0.0, 0.0)]
