# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""clair_agent: run one algorithm on any robot through the same interface.

Start with ``main.py``: it lists the robots and planners you can run and builds the Agent.

Folders, in the order a request flows through them:

    core/              the framework: abstract base classes and the Agent loop (no ROS)
    states/            State types: what each problem needs to know; goals too (no ROS)
    state_estimators/  work out the State from the Observations (no ROS)
    planners/          find a Policy that leads from a State to the goal; one factory per
                       problem (no ROS)
    policies/          which Action to do in each State (no ROS)
    actions/           Action types: what a Policy can ask for (plain data, no ROS)
    skills/            carry out Actions through Drivers (no ROS)
    drivers/           talk to the hardware; a family per kind of robot, one class per robot
    sensors/           read the robot and return Observations (the clock is one too)
    observations/      Observation types: what the Sensors report (plain data, no ROS)
    robots/            one factory per robot: its Driver, Skills, Sensors and which Skill
                       carries out each Action
    ros/               ROS 2 plumbing shared by every robot: the node and launch helpers

docs/extending.md shows how to add an algorithm, Skill, Sensor or robot.
"""
