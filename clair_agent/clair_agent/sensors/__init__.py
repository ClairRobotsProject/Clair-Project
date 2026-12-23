# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Sensors: read the robot and return the latest Observation.

``topic_sensor.py`` does the ROS work once: subscribe to a topic and keep the newest
message. A Sensor for a ROS topic only converts a message into an Observation.
The clock is a Sensor too: ``clock.py`` is the base class, ``ros_clock.py`` reads
simulation or ROS time and ``wall_clock.py`` the computer's clock. StateEstimators
that need time (like the dance's) read the clock's Observation; nothing else uses it.

Import each Sensor from its own module, e.g.
``from clair_agent.sensors.odometry import OdometrySensor``, so Sensors that need no
ROS (like the wall clock) also work without it.

Add one: subclass ``TopicSensor`` (or ``core.Sensor``), implement ``_convert(msg)``
(or ``read()``), and put its Observation type in ``observations/``. Then give it to a
robot in ``robots/<name>.py``.
"""
