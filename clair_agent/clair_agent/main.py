# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Start here: the robots and planners you can run, and how an Agent is put together.

An Agent is one Robot (its Skills and Sensors) and one Planner (which returns the Policy).
Each comes from its own factory, and this file is the only place that pairs them. Choose
both by name when you launch:

    ros2 launch clair_agent agent.launch.py robot:=turtlebot3 planner:=dance
    scripts/run_mvp.sh planner:=dance

To add an algorithm: write its State, StateEstimator, Planner and Policy and a
                     PlannerFactory, then add it to PLANNERS below.
To add a robot:      write robots/<name>.py with a RobotFactory, then add it to ROBOTS.
docs/extending.md walks through both, and through new Skills and Sensors.
"""

import os
import sys
from typing import Callable, Dict, Tuple

from ament_index_python.packages import get_package_share_directory
from rclpy.node import Node

from clair_agent.core import Agent, PlannerFactory, RobotFactory, State
from clair_agent.planners import DancePlannerFactory
from clair_agent.policies import load_choreography
from clair_agent.robots.turtlebot3 import TurtleBot3Factory
from clair_agent.ros.node import run


def dance(node: Node) -> PlannerFactory:
    """The MVP's scripted dance. The ``dance_file`` parameter picks the choreography."""
    path = node.declare_parameter('dance_file', '').value or os.path.join(
        get_package_share_directory('clair_agent'), 'config', 'dance.yaml')
    steps = load_choreography(path)
    node.get_logger().info(
        f'dance: {len(steps)} steps, {sum(s.duration for s in steps):.1f} s, from {path}')
    return DancePlannerFactory(steps)


# Planner name -> function(node) that returns its factory. It may read its own parameters.
PLANNERS: Dict[str, Callable[[Node], PlannerFactory]] = {
    'dance': dance,
}

# Robot name -> the robot's factory, which takes the node.
ROBOTS: Dict[str, Callable[[Node], RobotFactory]] = {
    'turtlebot3': TurtleBot3Factory,
}


def build_agent(node: Node) -> Tuple[Agent, State]:
    """Build the Agent named by the ``robot`` and ``planner`` parameters, and its goal."""
    robot_name = node.declare_parameter('robot', 'turtlebot3').value
    planner_name = node.declare_parameter('planner', 'dance').value
    robot_factory = _pick(ROBOTS, 'robot', robot_name)(node)
    planner_factory = _pick(PLANNERS, 'planner', planner_name)(node)
    agent = Agent(robot_factory.create_robot(), planner_factory.create_planner())
    agent.log = node.get_logger()
    accepted = ', '.join(t.__name__ for t in agent.available_actions)
    node.get_logger().info(
        f'{agent.robot.name} will run the {planner_name!r} planner; it may use: {accepted}')
    return agent, planner_factory.create_goal()


def _pick(catalog: Dict[str, Callable], kind: str, name: str) -> Callable:
    if name not in catalog:
        raise ValueError(f'unknown {kind} {name!r}; choose one of {sorted(catalog)}')
    return catalog[name]


def main(args=None) -> int:
    """ROS entry point: ``ros2 run clair_agent agent``."""
    return run(build_agent, args)


if __name__ == '__main__':
    sys.exit(main())
