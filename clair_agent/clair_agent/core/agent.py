# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Agent: coordinates sensing, state estimation, planning, and skill execution."""

import logging
import threading
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Type

from .action import Action
from .observation import CompositeObservation
from .planner import Planner
from .policy import Policy
from .robot import Robot
from .skill import ExecutionStatus, Skill, SkillStatus
from .state import State


@dataclass
class RunReport:
    status: ExecutionStatus
    message: str = ''
    actions: List[Action] = field(default_factory=list)  # each new Action, in order
    steps: int = 0                                        # times the State was estimated

    @property
    def ok(self) -> bool:
        return self.status is ExecutionStatus.SUCCEEDED


class Agent:
    """One Robot (its Skills and Sensors) and one Planner (with its StateEstimator).

    Runs the control cycle, one step at a time:
    observe -> StateEstimator -> Planner, only when needed -> Policy -> Skill.

    At every step the Agent reads every Sensor and asks the StateEstimator for the State.
    The run ends when the State satisfies the goal. Otherwise the Agent asks the Policy
    for the State's Action and starts the Skill that the Robot maps it to. While the
    Policy keeps returning the same Action, the Skill keeps running and is not started
    again.

    The Planner is asked for a Policy at the first step, and again whenever the Policy
    does not know the State. The robot is stopped while a new plan is made.

    The parts never call each other, and the Agent never reads a clock and never times
    anything: a problem that depends on time has it in its State.

    When the Policy moves to an Action of a different Skill, the previous Skill is
    stopped. When a run ends, however it ends, every Skill is stopped.
    """

    def __init__(self, robot: Robot, planner: Planner):
        self.robot = robot
        self.planner = planner
        self.log = logging.getLogger('clair_agent')  # the ROS node puts its own logger here
        self._cancel = threading.Event()

    @property
    def available_actions(self) -> List[Type[Action]]:
        """The Action types the Policy may return: the ones in the Robot's map."""
        return list(self.robot.skill_map)

    def observe(self) -> CompositeObservation:
        return CompositeObservation(observations={s.name: s.read() for s in self.robot.sensors})

    def cancel(self) -> None:
        """Ask the running behavior to stop. Safe to call from another thread."""
        self._cancel.set()

    def reset(self) -> None:
        self._cancel.clear()
        self.planner.estimator.reset()

    def run(self, goal: State, pace: Callable[[], None]) -> RunReport:
        """Step until ``goal`` is reached, there is no way to it, an Action fails, or
        ``cancel()`` is called.

        ``pace`` is called after every step and sets how often the Agent steps;
        the ROS node passes one that sleeps 1/20 s. Tests pass one that moves a fake
        clock forward.
        """
        report = RunReport(ExecutionStatus.SUCCEEDED)
        policy: Optional[Policy] = None
        active: Optional[Skill] = None
        current: Optional[Action] = None
        try:
            while not self._cancel.is_set():
                state = self.planner.estimator.estimate(self.observe())
                report.steps += 1
                if state.satisfies(goal):
                    report.message = f'goal reached after {len(report.actions)} actions'
                    break
                action = None if policy is None else policy.get_action(state)
                if action is None:  # the first step, or a State the Policy does not know
                    if active is not None:
                        self._stop(active)
                        active = current = None
                    self.log.info(f'planning from {state} to {goal}')
                    policy = self.planner.get_policy(state, goal)
                    action = None if policy is None else policy.get_action(state)
                if action is None:
                    report.status = ExecutionStatus.FAILED
                    report.message = f'the planner found no way from {state} to {goal}'
                    self.log.error(report.message)
                    break
                skill = self.robot.skill_for(action)
                if skill is None:
                    accepted = ', '.join(t.__name__ for t in self.available_actions)
                    report.status = ExecutionStatus.FAILED
                    report.message = (
                        f'{self.robot.name} has no skill for {action.name}; it can do: {accepted}')
                    self.log.error(report.message)
                    break
                is_new = action is not current and action != current
                if is_new:
                    report.actions.append(action)
                    self.log.info(
                        f'[{len(report.actions)}] policy -> {action} -> skill {skill.name!r}')
                    current = action
                if active is not None and skill is not active:
                    self._stop(active)
                active = skill
                try:
                    if is_new:
                        skill.start(action)
                    elif skill.status() is SkillStatus.RUNNING:
                        skill.update()
                    if skill.status() is SkillStatus.FAILED:
                        raise RuntimeError(f'could not carry out {action}')
                except Exception as exc:
                    report.status = ExecutionStatus.FAILED
                    report.message = f'{skill.name} failed: {exc}'
                    self.log.error(report.message)
                    break
                pace()
            if self._cancel.is_set() and report.status is not ExecutionStatus.FAILED:
                report.status = ExecutionStatus.CANCELLED
                report.message = f'cancelled after {len(report.actions)} actions'
        finally:
            self.stop()
        return report

    def _stop(self, skill: Skill) -> None:
        try:
            skill.stop()
        except Exception as exc:  # stopping must reach every skill
            self.log.error(f'failed to stop skill {skill.name!r}: {exc}')

    def stop(self) -> None:
        for skill in self.robot.skills:
            self._stop(skill)
