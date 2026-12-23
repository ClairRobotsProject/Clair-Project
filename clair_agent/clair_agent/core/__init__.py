# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""The framework: one abstract base class per concept, plus the Agent that runs them.

You subclass these; you should not need to edit them. Nothing here imports ROS.

    Policy       get_action(observation) -> Action, or None when finished
    Action       a request from the Policy (plain data)
    Skill        one thing the hardware can do: start(action), status(), stop()
    Driver       stop(); families add their own commands (e.g. set_velocity)
    Sensor       read() -> the latest Observation, or None (the clock is a Sensor too)
    Observation  what a Sensor reports (plain data)
    Robot        a name, its Skills and its Sensors
    Agent        the loop: observe -> Policy -> Skill, one step at a time; no clock
"""

from .action import Action
from .agent import Agent, RunReport
from .driver import Driver
from .observation import CompositeObservation, Observation
from .policy import Policy
from .robot import Robot
from .sensor import Sensor
from .skill import ExecutionResult, ExecutionStatus, Skill, SkillStatus

__all__ = [
    'Action', 'Agent', 'CompositeObservation', 'Driver', 'ExecutionResult',
    'ExecutionStatus', 'Observation', 'Policy', 'Robot', 'RunReport', 'Sensor', 'Skill',
    'SkillStatus',
]
