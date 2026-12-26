# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""The framework: one abstract base class per concept, plus the Agent that runs them.

You subclass these; you should not need to edit them. Nothing here imports ROS.

    State           what is true about the problem now (plain data); a goal is one too
    StateEstimator  estimate(observation) -> State
    Planner         get_policy(state, goal) -> Policy, or None; carries the StateEstimator
    Policy          get_action(state) -> Action, or None when a new plan is needed
    Action          a request from the Policy (plain data)
    Skill           one thing the hardware can do: start(action), status(), stop()
    Driver          stop(); families add their own commands (e.g. set_velocity)
    Sensor          read() -> the latest Observation, or None (the clock is a Sensor too)
    Observation     what a Sensor reports (plain data)
    Robot           a name, a map from Actions to Skills, and its Sensors
    RobotFactory    creates a Robot: what depends on the hardware
    PlannerFactory  creates a Planner and its goal: what depends on the problem
    Agent           a Robot and a Planner, and the loop that runs them; no clock
    RunError        why a run failed: code, message, cause and hint
"""

from .action import Action
from .agent import Agent, RunReport
from .driver import Driver
from .error import ErrorCode, RunError
from .observation import CompositeObservation, Observation
from .planner import Planner
from .planner_factory import PlannerFactory
from .policy import Policy
from .robot import Robot
from .robot_factory import RobotFactory
from .sensor import Sensor
from .skill import ExecutionResult, ExecutionStatus, Skill, SkillStatus
from .state import State
from .state_estimator import StateEstimator

__all__ = [
    'Action', 'Agent', 'CompositeObservation', 'Driver', 'ErrorCode', 'ExecutionResult',
    'ExecutionStatus', 'Observation', 'Planner', 'PlannerFactory', 'Policy', 'Robot',
    'RobotFactory', 'RunError', 'RunReport', 'Sensor', 'Skill', 'SkillStatus', 'State',
    'StateEstimator',
]
