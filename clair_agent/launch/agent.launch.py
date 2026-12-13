# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Start only the Agent. The robot or simulation must already be running."""

from clair_agent.ros.launch_helpers import agent_actions, agent_arguments
from launch import LaunchDescription


def generate_launch_description():
    return LaunchDescription(agent_arguments() + agent_actions())
