# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Start here: the robots and Policies you can run, and how an Agent is put together.

An Agent is one algorithm (a StateEstimator and a Planner, which returns the Policy)
running on one Robot (its Skills and Sensors). This file is the only place that pairs
them, and it gives the run its goal. Choose both by name when you launch:

    ros2 launch clair_agent agent.launch.py robot:=turtlebot3 policy:=dance
    scripts/run_mvp.sh policy:=dance

To add an algorithm: write its State, StateEstimator, Planner and Policy, then add an
                     entry to POLICIES below.
To add a robot:      write robots/<name>.py with a build() function, then add it to ROBOTS.
docs/extending.md walks through both, and through new Skills and Sensors.
"""

import os
import sys
from typing import Callable, Dict, Tuple

from ament_index_python.packages import get_package_share_directory
from rclpy.node import Node

from clair_agent.core import Agent, Planner, Robot, State, StateEstimator
from clair_agent.planners import DancePlanner
from clair_agent.policies import load_choreography
from clair_agent.robots import turtlebot3
from clair_agent.ros.node import run
from clair_agent.state_estimators import DanceStateEstimator
from clair_agent.states import DanceState

# What an algorithm needs to run: where are we, how do we get there, and where to.
Algorithm = Tuple[StateEstimator, Planner, State]


def dance(node: Node) -> Algorithm:
    """The MVP's scripted dance. The ``dance_file`` parameter picks the choreography."""
    path = node.declare_parameter('dance_file', '').value or os.path.join(
        get_package_share_directory('clair_agent'), 'config', 'dance.yaml')
    steps = load_choreography(path)
    durations = [step.duration for step in steps]
    node.get_logger().info(
        f'dance: {len(steps)} steps, {sum(durations):.1f} s, from {path}')
    goal = DanceState(moves_done=len(steps))
    return DanceStateEstimator(durations), DancePlanner(steps), goal


# Name -> function(node) that builds the algorithm. It may read its own parameters.
POLICIES: Dict[str, Callable[[Node], Algorithm]] = {
    'dance': dance,
}

# Robot name -> function(node) that builds the Robot: its Skills and Sensors.
ROBOTS: Dict[str, Callable[[Node], Robot]] = {
    'turtlebot3': turtlebot3.build,
}


def build_agent(node: Node) -> Tuple[Agent, Robot, State]:
    """Build the Agent named by the ``robot`` and ``policy`` parameters, and its goal."""
    robot_name = node.declare_parameter('robot', 'turtlebot3').value
    policy_name = node.declare_parameter('policy', 'dance').value
    robot = _pick(ROBOTS, 'robot', robot_name)(node)
    estimator, planner, goal = _pick(POLICIES, 'policy', policy_name)(node)
    agent = Agent(estimator=estimator, planner=planner, skills=robot.skills,
                  sensors=robot.sensors, logger=node.get_logger())
    accepted = ', '.join(t.__name__ for t in agent.available_actions)
    node.get_logger().info(
        f'{robot.name} will run the {policy_name!r} policy; it may use: {accepted}')
    return agent, robot, goal


def _pick(catalog: Dict[str, Callable], kind: str, name: str) -> Callable:
    if name not in catalog:
        raise ValueError(f'unknown {kind} {name!r}; choose one of {sorted(catalog)}')
    return catalog[name]


def main(args=None) -> int:
    """ROS entry point: ``ros2 run clair_agent agent``."""
    return run(build_agent, args)


if __name__ == '__main__':
    sys.exit(main())
