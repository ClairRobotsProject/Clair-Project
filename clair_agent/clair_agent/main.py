# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Start here: the robots and Policies you can run, and how an Agent is put together.

An Agent is one Policy (the algorithm) running on one Robot (its Skills and Sensors).
This file is the only place that pairs them. Choose both by name when you launch:

    ros2 launch clair_agent agent.launch.py robot:=turtlebot3 policy:=dance
    scripts/run_mvp.sh policy:=dance

To add a Policy: write it in policies/, then add an entry to POLICIES below.
To add a robot:  write robots/<name>.py with a build() function, then add it to ROBOTS.
docs/extending.md walks through both, and through new Skills and Sensors.
"""

import os
import sys
from typing import Callable, Dict, Tuple

from ament_index_python.packages import get_package_share_directory
from rclpy.node import Node

from clair_agent.core import Agent, Policy, Robot
from clair_agent.policies import ScriptedDancePolicy
from clair_agent.robots import turtlebot3
from clair_agent.ros.node import run


def dance(node: Node) -> Policy:
    """The MVP's scripted dance. The ``dance_file`` parameter picks the choreography."""
    path = node.declare_parameter('dance_file', '').value or os.path.join(
        get_package_share_directory('clair_agent'), 'config', 'dance.yaml')
    policy = ScriptedDancePolicy.from_yaml(path)
    node.get_logger().info(
        f'dance: {len(policy)} steps, {policy.total_duration:.1f} s, from {path}')
    return policy


# Policy name -> function(node) that builds the Policy. It may read its own parameters.
POLICIES: Dict[str, Callable[[Node], Policy]] = {
    'dance': dance,
}

# Robot name -> function(node) that builds the Robot: its Skills and Sensors.
ROBOTS: Dict[str, Callable[[Node], Robot]] = {
    'turtlebot3': turtlebot3.build,
}


def build_agent(node: Node) -> Tuple[Agent, Robot]:
    """Build the Agent named by the ``robot`` and ``policy`` parameters."""
    robot_name = node.declare_parameter('robot', 'turtlebot3').value
    policy_name = node.declare_parameter('policy', 'dance').value
    robot = _pick(ROBOTS, 'robot', robot_name)(node)
    policy = _pick(POLICIES, 'policy', policy_name)(node)
    agent = Agent(policy=policy, skills=robot.skills, sensors=robot.sensors,
                  logger=node.get_logger())
    accepted = ', '.join(t.__name__ for t in agent.available_actions)
    node.get_logger().info(
        f'{robot.name} will run the {policy_name!r} policy; it may use: {accepted}')
    return agent, robot


def _pick(catalog: Dict[str, Callable], kind: str, name: str) -> Callable:
    if name not in catalog:
        raise ValueError(f'unknown {kind} {name!r}; choose one of {sorted(catalog)}')
    return catalog[name]


def main(args=None) -> int:
    """ROS entry point: ``ros2 run clair_agent agent``."""
    return run(build_agent, args)


if __name__ == '__main__':
    sys.exit(main())
