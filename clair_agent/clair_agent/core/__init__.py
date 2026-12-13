# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""The framework: one abstract base class per concept, plus the Agent that runs them.

You subclass these; you should not need to edit them. Nothing here imports ROS.

    Policy       get_action(observation) -> Action, or None when finished
    Action       a request from the Policy (plain data)
    Skill        can_execute(action), execute(action, cancel) through its Drivers
    Driver       stop(); families add their own commands (e.g. set_velocity)
    Sensor       read() -> the latest Observation, or None
    Observation  what a Sensor reports (plain data)
    Robot        a name, its Skills and its Sensors
    Clock        now() and sleep(); simulation time on ROS, fake time in tests
    Agent        the loop: observe -> Policy -> Skill, then stop everything
"""

from .action import Action
from .agent import Agent, RunReport
from .clock import Clock, WallClock
from .driver import Driver
from .observation import CompositeObservation, Observation
from .policy import Policy
from .robot import Robot
from .sensor import Sensor
from .skill import ExecutionResult, ExecutionStatus, Skill

__all__ = [
    'Action', 'Agent', 'Clock', 'CompositeObservation', 'Driver',
    'ExecutionResult', 'ExecutionStatus', 'Observation', 'Policy',
    'Robot', 'RunReport', 'Sensor', 'Skill', 'WallClock',
]
