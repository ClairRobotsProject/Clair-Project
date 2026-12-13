# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Policies: the algorithms. Add yours here. No ROS.

Add one: subclass ``core.Policy`` and implement ``get_action(observation)``, returning
an Action from ``actions/`` or None when done. It is asked at every step, so it decides
how long each Action lasts, using the clock Sensor's reading if it needs time.
Then add it to POLICIES in ``main.py``.
"""

from .dance import DanceStep, ScriptedDancePolicy, parse_choreography

__all__ = ['DanceStep', 'ScriptedDancePolicy', 'parse_choreography']
