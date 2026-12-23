# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""main.py builds every robot and Policy it lists. Needs ROS: skipped without rclpy.

CI's "Build clair_agent on ROS 2 Humble" job runs it; the no-ROS job skips it.
"""

import os

import pytest

rclpy = pytest.importorskip('rclpy')

from rclpy.parameter import Parameter  # noqa: E402

from clair_agent import main  # noqa: E402
from clair_agent.core import Agent, Robot, State  # noqa: E402
from clair_agent.sensors.clock import ClockSensor  # noqa: E402

DANCE_YAML = os.path.join(os.path.dirname(__file__), '..', 'config', 'dance.yaml')


@pytest.fixture
def make_node():
    rclpy.init()
    nodes = []

    def make(**params):
        overrides = [Parameter('dance_file', value=DANCE_YAML)]
        overrides += [Parameter(name, value=value) for name, value in params.items()]
        node = rclpy.create_node('test_agent', parameter_overrides=overrides)
        nodes.append(node)
        return node

    yield make
    for node in nodes:
        node.destroy_node()
    rclpy.shutdown()


@pytest.mark.parametrize('robot_name', sorted(main.ROBOTS))
@pytest.mark.parametrize('policy_name', sorted(main.POLICIES))
def test_every_listed_robot_and_policy_builds(make_node, robot_name, policy_name):
    node = make_node(robot=robot_name, policy=policy_name)
    agent, robot, goal = main.build_agent(node)
    assert isinstance(agent, Agent) and isinstance(robot, Robot)
    assert isinstance(goal, State)
    assert robot.skills and agent.skills == robot.skills
    assert any(isinstance(s, ClockSensor) for s in robot.sensors)
    assert agent.available_actions


def test_unknown_names_are_rejected(make_node):
    node = make_node(robot='no_such_robot')
    with pytest.raises(ValueError, match='unknown robot'):
        main.build_agent(node)
